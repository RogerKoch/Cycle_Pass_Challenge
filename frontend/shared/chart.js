"use strict";

// Kleine Charts als Inline-SVG (ohne Bibliothek). Farben ueber CSS-Klassen in forms.css.

const chartNum = (value, decimals) => Number(value).toFixed(decimals).replace(".", ",");
const chartTime = (iso) => new Date(`${iso}T12:00:00`).getTime();
const chartDay = (time) => new Date(time).toLocaleDateString("de-CH", { day: "numeric", month: "numeric" });
const chartDate = (iso) => new Date(chartTime(iso))
  .toLocaleDateString("de-CH", { weekday: "short", day: "numeric", month: "short", year: "2-digit" });
const DAY_MS = 864e5;

// Runde Achsenwerte (Schritt 1, 2, 2,5 oder 5 mal Zehnerpotenz), die [lo, hi] umschliessen
function chartTicks(lo, hi, count = 4) {
  if (lo === hi) { lo -= 1; hi += 1; }
  const raw = (hi - lo) / count;
  const power = 10 ** Math.floor(Math.log10(raw));
  const factor = [1, 2, 2.5, 5, 10].find((f) => f * power >= raw);
  const step = factor * power;
  const decimals = Math.max(0, -Math.floor(Math.log10(step)) + (factor === 2.5 ? 1 : 0));
  const ticks = [];
  for (let i = Math.floor(lo / step + 1e-9); i <= Math.ceil(hi / step - 1e-9); i++) ticks.push(i * step);
  return { ticks, decimals };
}

// Zeitachse: ab ~10 Wochen Monatsnamen, darunter Montage; nur so viele, wie ohne Ueberlappung passen
function chartDateTicks(t0, t1, width) {
  if (t1 <= t0) return [{ time: t0, text: chartDay(t0) }];
  const months = t1 - t0 > 70 * DAY_MS;
  const all = [];
  const d = new Date(t0);
  if (months) {
    d.setDate(1);
    for (d.setMonth(d.getMonth() + 1); d.getTime() <= t1; d.setMonth(d.getMonth() + 1)) {
      const name = d.toLocaleDateString("de-CH", { month: "short" }).replace(".", "");
      all.push({ time: d.getTime(), text: d.getMonth() === 0 ? `${name} ${String(d.getFullYear()).slice(2)}` : name });
    }
  } else {
    for (d.setDate(d.getDate() + ((8 - d.getDay()) % 7)); d.getTime() <= t1; d.setDate(d.getDate() + 7)) {
      all.push({ time: d.getTime(), text: chartDay(d.getTime()) });
    }
  }
  const every = Math.max(1, Math.ceil(all.length / Math.floor(width / 46)));
  return all.filter((_, i) => i % every === 0);
}

// Gemeinsames Geruest: merkt sich den Zeichenauftrag, zeichnet bei Groessenaenderung neu, liefert Masse und Helfer
function chartBase(container, redraw, empty) {
  // Breite = Containerbreite, damit Schrift in echten Pixeln skaliert; bei Groessenaenderung (auch Reiter einblenden) neu zeichnen
  container._redraw = redraw;
  if (!container._observer) {
    container._observer = new ResizeObserver(() => {
      if (container.clientWidth && container.clientWidth !== container._width) container._redraw();
    });
    container._observer.observe(container);
    // Tipp ausserhalb blendet die Werte wieder aus (am Handy gibt es kein "Maus weg")
    document.addEventListener("pointerdown", (event) => {
      if (!container.contains(event.target)) container._hide?.();
    });
  }
  container._width = container.clientWidth;
  container._hide = null;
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
  const W = Math.max(260, Math.min(container.clientWidth || 560, 760)), H = Math.round(Math.max(180, Math.min(W * 0.42, 240)));
  return { node, W, H, left: 40, right: 12, top: 22, bottom: 24 };
}

// Waagrechte Gitterlinien mit runden Werten und Einheit; liefert die Abbildung Wert -> y
function chartAxisY(svg, base, lo, hi, unit) {
  const { node, W, H, left, right, top, bottom } = base;
  const { ticks, decimals } = chartTicks(lo, hi);
  const min = ticks[0], max = ticks[ticks.length - 1];
  const y = (v) => top + ((max - v) / (max - min)) * (H - top - bottom);
  for (const tick of ticks) {
    svg.append(node("line", { class: tick === 0 && min < 0 ? "zero" : "grid", x1: left, x2: W - right, y1: y(tick), y2: y(tick) }),
      node("text", { x: left - 6, y: y(tick) + 4, "text-anchor": "end" }, chartNum(tick, decimals)));
  }
  if (unit) svg.append(node("text", { x: left - 6, y: 10, "text-anchor": "end" }, unit));
  return y;
}

function chartAxisX(svg, base, t0, t1, x) {
  const { node, W, H, left, right } = base;
  for (const tick of chartDateTicks(t0, t1, W - left - right)) {
    const at = x(tick.time);
    svg.append(node("line", { class: "tick", x1: at, x2: at, y1: H - 24, y2: H - 20 }),
      node("text", { x: Math.max(left + 12, Math.min(at, W - right - 12)), y: H - 6, "text-anchor": "middle" }, tick.text));
  }
}

// Werte unter Maus oder Finger: Hilfslinie, hervorgehobene Punkte und Kasten mit den Zahlen
// marks: [{ x, ys: [y], lines: [Text] }] je Datenpunkt
function chartHover(container, svg, base, marks) {
  const { node, W, H, top, bottom } = base;
  const cursor = node("line", { class: "cursor", y1: top, y2: H - bottom, visibility: "hidden" });
  const focus = node("g");
  svg.append(cursor, focus);
  const tip = document.createElement("div");
  tip.className = "chart-tip";
  tip.setAttribute("role", "status");
  tip.hidden = true;
  container._hide = () => {
    tip.hidden = true;
    cursor.setAttribute("visibility", "hidden");
    focus.replaceChildren();
  };
  const show = (event) => {
    const box = svg.getBoundingClientRect();
    const at = ((event.clientX - box.left) / box.width) * W;
    const mark = marks.reduce((best, m) => (Math.abs(m.x - at) < Math.abs(best.x - at) ? m : best));
    cursor.setAttribute("x1", mark.x);
    cursor.setAttribute("x2", mark.x);
    cursor.setAttribute("visibility", "visible");
    focus.replaceChildren(...mark.ys.map((cy) => node("circle", { class: "focus", cx: mark.x, cy, r: 5 })));
    tip.replaceChildren(...mark.lines.map((text) => Object.assign(document.createElement("span"), { textContent: text })));
    tip.hidden = false;
    // neben die Hilfslinie, auf der Seite mit mehr Platz
    const px = (mark.x / W) * box.width;
    tip.style.left = `${Math.max(0, px > box.width / 2 ? px - tip.offsetWidth - 8 : px + 8)}px`;
  };
  svg.addEventListener("pointerdown", show);
  svg.addEventListener("pointermove", show);
  svg.addEventListener("pointerleave", (event) => { if (event.pointerType === "mouse") container._hide(); });
  container.append(svg, tip);
}

// points: [{ date: "YYYY-MM-DD", value }], aeltester Punkt zuerst. Optionen: { target, targetLabel, unit, decimals,
// label, second (zweite Reihe mit denselben Daten auf derselben Achse), secondLabel, pointsOnly (ohne Linie) }
function lineChart(container, points, options = {}) {
  const { target = null, targetLabel = null, unit = "", decimals = 1, label = "", second = null,
          secondLabel = "", pointsOnly = false } = options;
  const base = chartBase(container, () => lineChart(container, points, options), !points.length);
  if (!base) return;
  const { node, W, H, left, right } = base;
  const num = (v) => chartNum(v, decimals);
  const withUnit = (v) => (unit ? `${num(v)} ${unit}` : num(v));

  const last = points[points.length - 1];
  const svg = node("svg", {
    viewBox: `0 0 ${W} ${H}`, role: "img",
    "aria-label": `${label}: ${points.length} Messungen, zuletzt ${num(last.value)} ${unit} am ${chartDay(chartTime(last.date))}`,
  });
  const values = points.map((p) => p.value).concat(target === null ? [] : [target], (second || []).map((p) => p.value));
  const y = chartAxisY(svg, base, Math.min(...values), Math.max(...values), unit);
  const t0 = chartTime(points[0].date);
  const t1 = chartTime(last.date);
  const xTime = (t) => (t1 === t0 ? (left + W - right) / 2 : left + 4 + ((t - t0) / (t1 - t0)) * (W - left - right - 8));
  const x = (p) => xTime(chartTime(p.date));
  const path = (series) => series.map((p) => `${x(p)},${y(p.value)}`).join(" ");
  chartAxisX(svg, base, t0, t1, xTime);

  if (target !== null) {
    svg.append(node("line", { class: "target", x1: left, x2: W - right, y1: y(target), y2: y(target) }),
      node("text", { x: W - right, y: y(target) - 4, "text-anchor": "end" }, targetLabel ?? `Ziel ${num(target)}`));
  }
  if (!pointsOnly) {
    if (second) svg.append(node("polyline", { class: "line2", points: path(second) }));
    svg.append(node("polyline", { class: "line", points: path(points) }));
  }
  // viele Punkte verkleben zum Band: dann nur die Linie, den Wert zeigt das Antippen
  if (pointsOnly || points.length <= 40) {
    for (const p of points) svg.append(node("circle", { class: "dot", cx: x(p), cy: y(p.value), r: 3 }));
  }
  chartHover(container, svg, base, points.map((p, i) => ({
    x: x(p),
    ys: second ? [y(p.value), y(second[i].value)] : [y(p.value)],
    lines: [chartDate(p.date), ...(second
      ? [`${label} ${withUnit(p.value)}`, `${secondLabel} ${withUnit(second[i].value)}`]
      : [withUnit(p.value)])],
  })));
}

// Balken mit Soll-Linie. bars: [{ date (Wochenbeginn), value, target (oder null) }]; der letzte Balken gilt als laufend.
function barChart(container, bars, options = {}) {
  const { unit = "", decimals = 1, label = "" } = options;
  const base = chartBase(container, () => barChart(container, bars, options), !bars.length);
  if (!base) return;
  const { node, W, H, left, right, bottom } = base;
  const withUnit = (v) => `${chartNum(v, decimals)} ${unit}`;

  const last = bars[bars.length - 1];
  const svg = node("svg", {
    viewBox: `0 0 ${W} ${H}`, role: "img",
    "aria-label": `${label}: ${bars.length} Wochen, laufende Woche ${withUnit(last.value)}`
      + (last.target === null ? "" : ` von ${withUnit(last.target)}`),
  });
  const y = chartAxisY(svg, base, 0, Math.max(1, ...bars.map((b) => Math.max(b.value, b.target ?? 0))), unit);
  const slot = (W - left - right) / bars.length;
  const x = (i) => left + i * slot;
  const t0 = chartTime(bars[0].date);
  chartAxisX(svg, base, t0, chartTime(last.date), (t) => x((t - t0) / (7 * DAY_MS) + 0.5));
  const gap = Math.min(6, slot * 0.25);
  bars.forEach((b, i) => {
    svg.append(node("rect", { class: b === last ? "week-col current" : "week-col", x: x(i) + gap / 2, width: slot - gap,
                              y: y(b.value), height: H - bottom - y(b.value), rx: Math.min(3, slot / 4) }));
    // Soll als Stufe ueber die Breite der Woche
    if (b.target !== null) {
      svg.append(node("line", { class: "soll", x1: x(i), x2: x(i) + slot, y1: y(b.target), y2: y(b.target) }));
    }
  });
  chartHover(container, svg, base, bars.map((b, i) => ({
    x: x(i) + slot / 2,
    ys: [y(b.value)],
    lines: [`Woche ab ${chartDay(chartTime(b.date))}`, `Ist ${withUnit(b.value)}`,
      ...(b.target === null ? [] : [`Soll ${withUnit(b.target)}`])],
  })));
}
