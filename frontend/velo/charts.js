"use strict";

// Charts der Velo-Seite: Felder mit gemeinsamer Zeitachse (Linien, Balken, Punkte), Werte per Maus, Finger
// und Pfeiltasten. Nutzt die Helfer aus shared/chart.js (chartTicks, chartTime, chartNum, chartDay, chartDate, DAY_MS).

const V_LEFT = 44;  // Platz fuer die Y-Werte samt Abstand zum Chart
const V_GAP = 10;
const V_LABEL = 64; // Mindestabstand der X-Beschriftungen

function vNode(tag, attrs = {}, text) {
  const node = document.createElementNS("http://www.w3.org/2000/svg", tag);
  for (const [key, value] of Object.entries(attrs)) node.setAttribute(key, value);
  if (text !== undefined) node.textContent = text;
  return node;
}

// Beschriftungen der Zeitachse: bis ~10 Wochen Montage, sonst Monate
function vDateTicks(t0, t1) {
  const months = t1 - t0 > 70 * DAY_MS;
  const ticks = [];
  const d = new Date(t0);
  d.setHours(12, 0, 0, 0);
  if (months) d.setDate(1);
  else d.setDate(d.getDate() + ((8 - d.getDay()) % 7));
  while (d.getTime() <= t1) {
    if (d.getTime() >= t0) {
      const name = d.toLocaleDateString("de-CH", { month: "short" }).replace(".", "");
      const text = months ? (d.getMonth() === 0 ? `${name} ${String(d.getFullYear()).slice(2)}` : name) : chartDay(d.getTime());
      ticks.push({ time: d.getTime(), text });
    }
    if (months) d.setMonth(d.getMonth() + 1);
    else d.setDate(d.getDate() + 7);
  }
  return ticks;
}

// spec: { label, times: [ms], domain: [t0, t1], barDays?, lastRunning?, xTicks?: [{ time, text }], panels: [{ height: [schmal, breit], title?, decimals?,
//   series: [{ kind: "line" | "area" | "bars" | "stack" | "steps" | "dots" | "trend" (Linie ohne Werte zum Antippen) | "band" (values = oben, low = unten) | "range" (wie band, je Punkt ein Streifen), values: [Zahl | null], cls,
//   gap?: true (nur "steps": Abstand zwischen den Wochen), parts?: [{ values, cls }] (nur "stack": values = Summe) }],
//   clamp?: true (Werte ausserhalb von domain an den Rand), refs?: [{ value, text, cls }], zones?: [{ from, to, cls, name }],
//   marks?: [{ time, text }] (senkrechte Linien mit Text), ticks?: [Zahl], domain?: [lo, hi] }],
//   tip?: (i) => [Text | { name, value, cls? }] (Objekt = Tabellenzeile), onSelect?: (i | null) => void, onRange?: (i0, i1) => void (Bereich mit der Maus gezogen) }
// Trendgerade (kleinste Quadrate) zwischen erstem und letztem Wert, sonst null: zu wenige Werte zeigen nur Zufall
const TREND_MIN_POINTS = 5;
const TREND_MIN_DAYS = 28;
function vTrend(times, values) {
  const points = times.map((t, i) => [t / DAY_MS, values[i]]).filter(([, v]) => v !== null);
  if (points.length < TREND_MIN_POINTS) return null;
  const first = points[0][0], last = points[points.length - 1][0];
  if (Math.round(last - first) < TREND_MIN_DAYS) return null;
  const mean = (k) => points.reduce((sum, p) => sum + p[k], 0) / points.length;
  const mt = mean(0), mv = mean(1);
  const slope = points.reduce((sum, [t, v]) => sum + (t - mt) * (v - mv), 0) / points.reduce((sum, [t]) => sum + (t - mt) ** 2, 0);
  return times.map((time) => {
    const t = time / DAY_MS;
    return t < first || t > last ? null : mv + slope * (t - mt);
  });
}

// Veraenderung der W/kg zwischen zwei Tagen in ganzen Hundertsteln, aufgeteilt in Watt- und Gewichtseffekt.
// Der Gewichtsanteil ist der Rest, damit auch die gerundeten Zahlen aufgehen.
function wkgChange(before, after) {
  const hundredths = (value) => Math.round(value * 100) || 0; // nie -0
  const total = hundredths(after.value - before.value);
  // gleiches Gewicht: sonst bliebe durch die Rundung manchmal ein Rest von 0,01
  const watts = before.weight === after.weight ? total : hundredths((after.ftp - before.ftp) * (1 / before.weight + 1 / after.weight) / 2);
  return { total, watts, weight: total - watts };
}

// Zahlen ueber einem Chart: gross der Wert, darunter wofuer er steht
function renderFacts(id, facts) {
  $(id).hidden = !facts.length;
  $(id).replaceChildren(...facts.map(([value, label]) => {
    const item = el("span", label);
    item.prepend(el("b", value));
    return item;
  }));
}

const fuelRange = (target) => `${target.low}–${target.high} g/h`;

// Zeile im Tooltip: Text, oder Farbpunkt + Name links und Wert rechts
function vTipLine(line) {
  const span = document.createElement("span");
  if (typeof line === "string") {
    span.textContent = line;
    return span;
  }
  span.className = "trow";
  const swatch = document.createElement("i");
  if (line.cls) swatch.className = line.cls;
  span.append(swatch, `${line.name} `, Object.assign(document.createElement("b"), { textContent: line.value }));
  return span;
}

function vChart(container, spec) {
  container._spec = spec;
  if (!container._observer) {
    container._observer = new ResizeObserver(() => {
      if (container.clientWidth && container.clientWidth !== container._width) vDraw(container);
    });
    container._observer.observe(container);
    // Tipp ausserhalb blendet die Werte wieder aus (am Handy gibt es kein "Maus weg")
    // Capture: erst loeschen die anderen Charts ihre Auswahl, dann setzt der getroffene die neue
    document.addEventListener("pointerdown", (event) => {
      if (!container.contains(event.target)) container._select?.(null);
    }, true);
  }
  vDraw(container);
}

function vDraw(container) {
  const spec = container._spec;
  const hadFocus = container.contains(document.activeElement);
  container._width = container.clientWidth;
  const W = Math.max(280, container.clientWidth || 560);
  const narrow = W < 520;
  const zoned = spec.panels.some((p) => p.zones);
  const right = zoned && !narrow ? 92 : 10;
  const [t0, t1] = spec.domain;
  const plot = W - V_LEFT - right - V_GAP;
  const x = (t) => (t1 === t0 ? V_LEFT + plot / 2 : V_LEFT + V_GAP / 2 + ((t - t0) / (t1 - t0)) * plot);
  const barMs = (spec.barDays || 0) * DAY_MS;
  const at = (i) => x(spec.times[i] + barMs / 2);

  const svg = vNode("svg", { width: W, tabindex: 0, role: "img", "aria-label": spec.label });
  const panels = [];
  let top = 0;
  for (const panel of spec.panels) {
    top += panel.title ? (panels.length ? 38 : 26) : 8;
    const height = panel.height[narrow ? 0 : 1];
    const values = panel.series.flatMap((s) => (s.low ? s.values.concat(s.low) : s.values)).concat((panel.refs || []).map((r) => r.value))
      .filter((v) => v !== null);
    const bars = panel.series.some((s) => s.kind === "bars" || s.kind === "stack");
    let lo = panel.domain ? panel.domain[0] : bars ? 0 : Math.min(...values);
    let hi = panel.domain ? panel.domain[1] : Math.max(...values);
    let ticks = panel.ticks;
    let decimals = 0;
    if (!ticks) {
      const nice = chartTicks(lo, bars ? Math.max(1, hi) : hi, narrow ? 3 : 4);
      ticks = nice.ticks;
      decimals = nice.decimals;
      lo = ticks[0];
      hi = ticks[ticks.length - 1];
    }
    const from = top;
    const y = (v) => from + ((hi - (panel.clamp ? Math.min(hi, Math.max(lo, v)) : v)) / (hi - lo)) * height;
    if (panel.title) svg.append(vNode("text", { x: 0, y: from - 12 }, panel.title));
    for (const zone of panel.zones || []) {
      const upper = Math.min(hi, zone.to), lower = Math.max(lo, zone.from);
      if (upper <= lower) continue;
      svg.append(vNode("rect", { class: `band ${zone.cls}`, x: V_LEFT, width: W - V_LEFT - right,
        y: y(upper), height: y(lower) - y(upper) }));
      if (!narrow) svg.append(vNode("text", { x: W - right + 8, y: (y(upper) + y(lower)) / 2 + 4 }, zone.name));
    }
    // liegen die Linien zu eng, nur jede zweite beschriften
    const every = height / Math.max(1, ticks.length - 1) < 22 ? 2 : 1;
    if (ticks.every((t, i) => i % every || Number.isInteger(t))) decimals = 0;
    ticks.forEach((tick, i) => {
      svg.append(vNode("line", { class: "grid", x1: V_LEFT, x2: W - right, y1: y(tick), y2: y(tick) }));
      if (i % every === 0) {
        svg.append(vNode("text", { x: V_LEFT - V_GAP, y: y(tick) + 4, "text-anchor": "end" }, chartNum(tick, decimals)));
      }
    });
    for (const mark of panel.marks || []) {
      svg.append(vNode("line", { class: "mark", x1: x(mark.time), x2: x(mark.time), y1: from, y2: from + height }));
    }
    for (const series of panel.series) vSeries(svg, series, { spec, x, y, at, base: from + height, barMs, zones: panel.zones });
    if (panel.marks) vMarkLabels(svg, panel.marks, x, from);
    for (const ref of panel.refs || []) {
      svg.append(vNode("line", { class: `ref ${ref.cls || ""}`, x1: V_LEFT, x2: W - right, y1: y(ref.value), y2: y(ref.value) }),
        vNode("text", { class: "reflabel", x: W - right, y: y(ref.value) - 5, "text-anchor": "end" }, ref.text));
    }
    panels.push({ panel, y });
    top += height;
  }

  // X-Beschriftung steht exakt unter ihrem Datum; was am Rand nicht passt, faellt weg
  const ticks = spec.xTicks || vDateTicks(t0, t1);
  const every = spec.xTicks ? 1 : Math.max(1, Math.ceil(ticks.length / Math.max(1, Math.floor(plot / V_LABEL))));
  ticks.filter((_, i) => i % every === 0).forEach((tick) => {
    const px = x(tick.time);
    if (px < V_LEFT + 4 || px > W - right - 4) return;
    svg.append(vNode("line", { class: "tick", x1: px, x2: px, y1: top, y2: top + 5 }),
      vNode("text", { x: Math.min(px, W - 22), y: top + 22, "text-anchor": "middle" }, tick.text));
  });
  svg.setAttribute("height", top + 28);

  const cursor = vNode("line", { class: "cursor", y1: 0, y2: top, visibility: "hidden" });
  const focus = vNode("g");
  svg.append(cursor, focus);
  const tip = document.createElement("div");
  tip.className = "chart-tip";
  tip.setAttribute("role", "status");
  tip.hidden = true;

  let selected = null;
  const select = (i) => {
    const changed = i !== selected;
    selected = i;
    cursor.setAttribute("visibility", i === null ? "hidden" : "visible");
    focus.replaceChildren();
    tip.hidden = i === null || !spec.tip;
    if (changed) spec.onSelect?.(i);
    if (i === null) return;
    const px = at(i);
    cursor.setAttribute("x1", px);
    cursor.setAttribute("x2", px);
    for (const { panel, y } of panels) {
      for (const series of panel.series) {
        if (!["band", "range", "trend"].includes(series.kind) && series.values[i] !== null) focus.append(vNode("circle", { class: "focus", cx: px, cy: y(series.values[i]), r: 5 }));
      }
    }
    if (!spec.tip) return;
    tip.replaceChildren(...spec.tip(i).map(vTipLine));
    tip.style.left = `${Math.max(0, px > W / 2 ? px - tip.offsetWidth - 8 : px + 8)}px`;
  };
  container._select = select;

  const nearest = (event) => {
    const px = event.clientX - svg.getBoundingClientRect().left;
    let best = 0;
    for (let i = 1; i < spec.times.length; i++) if (Math.abs(at(i) - px) < Math.abs(at(best) - px)) best = i;
    return best;
  };
  const point = (event) => select(nearest(event));
  svg.addEventListener("pointerdown", point);
  svg.addEventListener("pointermove", point);
  if (spec.onRange) {
    // nur mit der Maus: am Handy braucht es die Geste zum Scrollen und fuer die Werte
    let start = null;
    const drag = vNode("rect", { class: "drag", y: 0, height: top, visibility: "hidden" });
    svg.insertBefore(drag, cursor);
    const stop = () => { start = null; drag.setAttribute("visibility", "hidden"); };
    svg.addEventListener("pointerdown", (event) => {
      if (event.pointerType !== "mouse" || event.button !== 0) return;
      start = nearest(event);
      svg.setPointerCapture(event.pointerId);
    });
    svg.addEventListener("pointermove", (event) => {
      if (start === null) return;
      const a = at(start), b = at(nearest(event));
      drag.setAttribute("x", Math.min(a, b));
      drag.setAttribute("width", Math.abs(b - a));
      drag.setAttribute("visibility", "visible");
    });
    svg.addEventListener("pointercancel", stop);
    svg.addEventListener("pointerup", (event) => {
      if (start === null) return;
      const a = Math.min(start, nearest(event)), b = Math.max(start, nearest(event));
      const wide = at(b) - at(a) > 8; // sonst war es ein Klick
      stop();
      if (wide) spec.onRange(a, b);
    });
  }
  svg.addEventListener("pointerleave", (event) => { if (event.pointerType === "mouse") select(null); });
  svg.addEventListener("blur", () => select(null));
  svg.addEventListener("keydown", (event) => {
    const last = spec.times.length - 1;
    if (event.key === "Escape") select(null);
    else if (event.key === "ArrowLeft") select(Math.max(0, (selected ?? last + 1) - 1));
    else if (event.key === "ArrowRight") select(Math.min(last, (selected ?? -1) + 1));
    else return;
    event.preventDefault();
  });

  container.replaceChildren(svg, tip);
  spec.onSelect?.(null);
  if (hadFocus) svg.focus();
}

// Texte der senkrechten Linien links daneben, am linken Rand rechts; reicht der Platz nicht, bleibt der neuere stehen
const V_MARK = 46;
function vMarkLabels(svg, marks, x, top) {
  let free = Infinity;
  for (const mark of [...marks].reverse()) {
    const px = x(mark.time);
    const left = px - V_MARK >= V_LEFT;
    if ((left ? px : px + V_MARK) > free) continue;
    svg.append(vNode("text", { class: "reflabel", x: left ? px - 5 : px + 5, y: top + 10, "text-anchor": left ? "end" : "start" }, mark.text));
    free = left ? px - V_MARK : px;
  }
}

function vSeries(svg, series, { spec, x, y, at, base, barMs, zones }) {
  const points = series.values.map((v, i) => (v === null ? null : { px: at(i), py: y(v), v, i })).filter(Boolean);
  if (!points.length) return;
  if (series.kind === "bars") {
    for (const p of points) {
      const left = x(spec.times[p.i]), width = x(spec.times[p.i] + barMs) - left;
      const gap = Math.min(4, width * 0.2);
      svg.append(vNode("rect", { class: `vbar ${spec.lastRunning && p.i === spec.times.length - 1 ? "current" : ""}`, x: left + gap / 2,
        width: Math.max(1, width - gap), y: p.py, height: base - p.py, rx: Math.min(4, width / 4) }));
    }
    return;
  }
  if (series.kind === "stack") {
    for (const p of points) {
      const left = x(spec.times[p.i]), width = x(spec.times[p.i] + barMs) - left;
      const gap = Math.min(4, width * 0.2);
      const height = base - p.py;
      const current = spec.lastRunning && p.i === spec.times.length - 1 ? "current" : "";
      let bottom = base;
      for (const part of series.parts) {
        const size = p.v ? (part.values[p.i] / p.v) * height : 0;
        if (size <= 0) continue;
        bottom -= size;
        // 1 px Luft trennt die Abschnitte
        svg.append(vNode("rect", { class: `seg ${part.cls} ${current}`, x: left + gap / 2, width: Math.max(1, width - gap),
          y: bottom, height: Math.max(0.5, size - 1) }));
      }
    }
    return;
  }
  if (series.kind === "range") {
    // so breit wie ein Tag, aber sichtbar und nie breiter als der Punkt
    const width = Math.min(8, Math.max(3, x(spec.times[0] + DAY_MS) - x(spec.times[0]) - 1));
    for (const p of points) {
      svg.append(vNode("rect", { class: "goal", x: p.px - width / 2, width, y: p.py, height: y(series.low[p.i]) - p.py, rx: 1.5 }));
    }
    return;
  }
  if (series.kind === "band") {
    // gleiche Vorgabe = eine Flaeche, sonst entstehen Streifen
    const same = (i, j) => series.values[i] === series.values[j] && series.low[i] === series.low[j];
    for (let i = 0, j = 0; i < spec.times.length - 1; i = j) {
      for (j = i + 1; j < spec.times.length - 1 && same(i, j); j++);
      if (series.values[i] === null) continue;
      svg.append(vNode("rect", { class: "target", x: x(spec.times[i]), width: x(spec.times[j]) - x(spec.times[i]),
        y: y(series.values[i]), height: Math.max(2, y(series.low[i]) - y(series.values[i])) }));
    }
    return;
  }
  if (series.kind === "steps") {
    for (const p of points) {
      const left = x(spec.times[p.i]), right = x(spec.times[p.i] + barMs);
      const gap = series.gap ? Math.min(4, (right - left) * 0.2) / 2 : 0; // so breit wie die Saeule
      svg.append(vNode("line", { class: series.cls, x1: left + gap, x2: right - gap, y1: p.py, y2: p.py }));
    }
    return;
  }
  if (series.kind === "zoned") {
    for (let i = 1; i < points.length; i++) {
      const mean = (points[i].v + points[i - 1].v) / 2;
      const zone = zones.find((z) => mean >= z.from) || zones[zones.length - 1];
      svg.append(vNode("line", { class: `zline ${zone.cls}`, x1: points[i - 1].px, y1: points[i - 1].py,
        x2: points[i].px, y2: points[i].py }));
    }
  } else if (series.kind !== "dots") {
    const path = points.map((p) => `${p.px},${p.py}`).join(" ");
    if (series.kind === "area") {
      svg.append(vNode("polygon", { class: `area ${series.cls}`, points: `${points[0].px},${base} ${path} ${points[points.length - 1].px},${base}` }));
    }
    svg.append(vNode("polyline", { class: series.cls, points: path }));
  }
  // einzelner Punkt hat keine Linie; wenige Punkte zeigen die Messungen
  if (series.kind === "dots" || points.length === 1 || (series.dots && points.length <= 40)) {
    for (const p of points) svg.append(vNode("circle", { class: `dot ${series.dot || ""}`, cx: p.px, cy: p.py, r: 4 }));
  }
}
