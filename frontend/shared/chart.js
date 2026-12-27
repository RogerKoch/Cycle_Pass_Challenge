"use strict";

// Kleine Charts als Inline-SVG (ohne Bibliothek). Farben ueber CSS-Klassen in forms.css.

// Gemeinsames Geruest: merkt sich den Zeichenauftrag, zeichnet bei Groessenaenderung neu, liefert Masse und Helfer
function chartBase(container, redraw, empty) {
  // Breite = Containerbreite, damit Schrift in echten Pixeln skaliert; bei Groessenaenderung (auch Reiter einblenden) neu zeichnen
  container._redraw = redraw;
  if (!container._observer) {
    container._observer = new ResizeObserver(() => {
      if (container.clientWidth && container.clientWidth !== container._width) container._redraw();
    });
    container._observer.observe(container);
  }
  container._width = container.clientWidth;
  container.replaceChildren();
  if (empty) {
    const hint = document.createElement("p");
    hint.className = "hint";
    hint.textContent = "Noch keine Daten.";
    container.append(hint);
    return null;
  }

  const NS = "http://www.w3.org/2000/svg";
  const node = (tag, attrs = {}, text) => {
    const n = document.createElementNS(NS, tag);
    for (const [key, value] of Object.entries(attrs)) n.setAttribute(key, value);
    if (text !== undefined) n.textContent = text;
    return n;
  };
  const W = Math.max(260, Math.min(container.clientWidth || 560, 760)), H = Math.round(Math.max(130, Math.min(W * 0.3, 190)));
  return { node, W, H, left: 44, right: 16, top: 14, bottom: 26 };
}

const chartNum = (value, decimals) => Number(value).toFixed(decimals).replace(".", ",");
const chartDay = (iso) => new Date(`${iso}T12:00:00`).toLocaleDateString("de-CH", { day: "numeric", month: "numeric" });
// Achsenenden: ueber fast ein Jahr waere "22.12. – 21.12." ohne Jahr nicht lesbar
const chartEnd = (iso, from, to) => (Date.parse(to) - Date.parse(from) > 300 * 864e5 ? `${chartDay(iso)}${iso.slice(2, 4)}` : chartDay(iso));

// points: [{ date: "YYYY-MM-DD", value }], aeltester Punkt zuerst. Optionen: { target, targetLabel, unit, decimals,
// label, second (zweite Reihe auf derselben Achse), pointsOnly (ohne Linie), dots (false: Punkte unsichtbar) }
function lineChart(container, points, options = {}) {
  const { target = null, targetLabel = null, unit = "", decimals = 1, label = "", second = null,
          pointsOnly = false, dots = true } = options;
  const base = chartBase(container, () => lineChart(container, points, options), !points.length);
  if (!base) return;
  const { node, W, H, left, right, top, bottom } = base;
  const num = (v) => chartNum(v, decimals);

  const values = points.map((p) => p.value).concat(target === null ? [] : [target], (second || []).map((p) => p.value));
  let lo = Math.min(...values);
  let hi = Math.max(...values);
  if (lo === hi) { lo -= 1; hi += 1; }
  const margin = (hi - lo) * 0.1;
  lo -= margin;
  hi += margin;
  const time = (p) => new Date(`${p.date}T12:00:00`).getTime();
  const t0 = time(points[0]);
  const t1 = time(points[points.length - 1]);
  const x = (p) => (t1 === t0 ? (left + W - right) / 2 : left + ((time(p) - t0) / (t1 - t0)) * (W - left - right));
  const y = (v) => top + ((hi - v) / (hi - lo)) * (H - top - bottom);
  const path = (series) => series.map((p) => `${x(p)},${y(p.value)}`).join(" ");

  const last = points[points.length - 1];
  const svg = node("svg", {
    viewBox: `0 0 ${W} ${H}`, role: "img",
    "aria-label": `${label}: ${points.length} Messungen, zuletzt ${num(last.value)} ${unit} am ${chartDay(last.date)}`,
  });
  for (const tick of [lo + margin, (lo + hi) / 2, hi - margin]) {
    svg.append(node("line", { class: "grid", x1: left, x2: W - right, y1: y(tick), y2: y(tick) }),
      node("text", { x: left - 6, y: y(tick) + 4, "text-anchor": "end" }, num(tick)));
  }
  if (target !== null) {
    svg.append(node("line", { class: "target", x1: left, x2: W - right, y1: y(target), y2: y(target) }),
      node("text", { x: W - right, y: y(target) - 4, "text-anchor": "end" }, targetLabel ?? `Ziel ${num(target)}`));
  }
  if (!pointsOnly) {
    if (second) {
      svg.append(node("polyline", { class: "line2", points: path(second) }));
    } else if (points.length > 1) {
      svg.append(node("polygon", { class: "area", points: `${x(points[0])},${H - bottom} ${path(points)} ${x(last)},${H - bottom}` }));
    }
    svg.append(node("polyline", { class: "line", points: path(points) }));
  }
  points.forEach((p) => {
    const dot = node("circle", { class: "dot", cx: x(p), cy: y(p.value), r: dots ? 3.5 : 6, opacity: dots ? 1 : 0 });
    dot.append(node("title", {}, `${chartDay(p.date)}: ${num(p.value)} ${unit}`));
    svg.append(dot);
  });
  svg.append(node("text", { x: x(points[0]), y: H - 6, "text-anchor": t1 === t0 ? "middle" : "start" }, chartEnd(points[0].date, points[0].date, last.date)));
  if (t1 !== t0) svg.append(node("text", { x: x(last), y: H - 6, "text-anchor": "end" }, chartEnd(last.date, points[0].date, last.date)));
  container.append(svg);
}

// Balken mit Soll-Linie. bars: [{ date, value, target (oder null) }]; der letzte Balken gilt als laufend.
function barChart(container, bars, options = {}) {
  const { unit = "", decimals = 1, label = "" } = options;
  const base = chartBase(container, () => barChart(container, bars, options), !bars.length);
  if (!base) return;
  const { node, W, H, left, right, top, bottom } = base;
  const num = (v) => chartNum(v, decimals);

  const hi = Math.max(1, ...bars.map((b) => Math.max(b.value, b.target ?? 0))) * 1.1;
  const slot = (W - left - right) / bars.length;
  const x = (i) => left + i * slot;
  const y = (v) => top + ((hi - v) / hi) * (H - top - bottom);
  const last = bars[bars.length - 1];
  const svg = node("svg", {
    viewBox: `0 0 ${W} ${H}`, role: "img",
    "aria-label": `${label}: ${bars.length} Wochen, laufende Woche ${num(last.value)} ${unit}`
      + (last.target === null ? "" : ` von ${num(last.target)} ${unit}`),
  });
  for (const tick of [0, hi / 2.2, hi / 1.1]) {
    svg.append(node("line", { class: "grid", x1: left, x2: W - right, y1: y(tick), y2: y(tick) }),
      node("text", { x: left - 6, y: y(tick) + 4, "text-anchor": "end" }, num(tick)));
  }
  const gap = Math.min(6, slot * 0.2);
  bars.forEach((b, i) => {
    const bar = node("rect", { class: b === last ? "week-col current" : "week-col", x: x(i) + gap / 2, width: slot - gap,
                               y: y(b.value), height: H - bottom - y(b.value) });
    bar.append(node("title", {}, `ab ${chartDay(b.date)}: ${num(b.value)} ${unit}`
      + (b.target === null ? "" : `, Soll ${num(b.target)} ${unit}`)));
    svg.append(bar);
    // Soll als Stufe ueber die Breite der Woche
    if (b.target !== null) {
      svg.append(node("line", { class: "soll", x1: x(i), x2: x(i) + slot, y1: y(b.target), y2: y(b.target) }));
    }
  });
  svg.append(node("text", { x: left, y: H - 6 }, chartEnd(bars[0].date, bars[0].date, last.date)));
  if (bars.length > 1) {
    svg.append(node("text", { x: W - right, y: H - 6, "text-anchor": "end" }, chartEnd(last.date, bars[0].date, last.date)));
  }
  container.append(svg);
}
