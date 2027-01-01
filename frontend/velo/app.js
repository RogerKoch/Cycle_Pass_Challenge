"use strict";

// Velo-Seite: Kacheln, Monatskalender und Verlaeufe aus /api/velo/*

const STATES = {
  indoor: "drinnen", outdoor: "draussen", done: "erledigt", skipped: "ausgelassen", planned: "geplant",
};

let overviewData = null;
let zoneSource = "hr";
let curveUnit = "w";
let curveData = null; // zuletzt geladene Leistungskurve, null waehrend des Ladens
let zoneChosen = false; // bis zum ersten Antippen: ohne Puls im Zeitraum die Leistung zeigen
// am Handy drei Gruppen, mit mehr Platz alle sieben Zonen
const wide = matchMedia("(min-width: 700px)");
const ZONE_GROUPS = [
  { name: "locker (Z1–2)", zones: [0, 1], cls: "p2" },
  { name: "mittel (Z3–4)", zones: [2, 3], cls: "p3" },
  { name: "hart (ab Z5)", zones: [4, 5, 6], cls: "p5" },
];
const ZONE_NONE = { name: "ohne Zonen", cls: "p0" };
const ZONE_SINGLE = [0, 1, 2, 3, 4, 5, 6].map((i) => ({ name: `Z${i + 1}`, zones: [i], cls: `p${i + 1}` }));
const DURATIONS = { 5: "5s", 15: "15s", 60: "1m", 300: "5m", 1200: "20m", 3600: "1h", 7200: "2h" };
// Form-Zonen wie bei intervals.icu, von oben nach unten
const ZONES = [
  { from: 20, to: Infinity, cls: "z-transition", name: "Übergang" },
  { from: 5, to: 20, cls: "z-fresh", name: "Frisch" },
  { from: -10, to: 5, cls: "z-grey", name: "Ausgeglichen" },
  { from: -30, to: -10, cls: "z-optimal", name: "Aufbau" },
  { from: -Infinity, to: -30, cls: "z-risk", name: "Sehr müde" },
];
let shownMonth = localToday().slice(0, 7);
let selectedDay = null;

const num = (value, digits = 0) => fmt(value, digits).replace(".", ",");
const signed = (value) => {
  const rounded = Math.round(value) || 0; // nie "−0"
  return `${rounded > 0 ? "+" : ""}${rounded}`.replace("-", "−");
};
const dayLabel = (iso) => new Date(`${iso}T12:00:00`).toLocaleDateString("de-CH", { day: "numeric", month: "numeric" });

function tile(label, value, note, warn) {
  const box = el("div", undefined, "tile");
  box.append(el("dt", label), el("dd", value, warn ? "big warn" : "big"), el("dd", note, "note"));
  return box;
}

function renderTiles({ values, reason }) {
  const tiles = $("tiles");
  tiles.replaceChildren();
  setMsg("tiles-hint", reason);
  if (!values) return;
  const zone = ZONES.find((z) => values.form >= z.from); // gleiche Namen wie im Chart
  const delta = values.fitness_delta === null ? "" : `${signed(values.fitness_delta)} in 4 Wo.`;
  tiles.append(
    tile("Fitness", num(values.fitness), delta),
    tile("Ermüdung", num(values.fatigue), "7 Tage"),
    tile("Form", signed(values.form), `${zone.name}${values.form_warning ? " (Faustregel)" : ""}`, values.form_warning),
  );
  if (values.date !== localToday()) setMsg("tiles-hint", `Stand ${dayLabel(values.date)}`);
}

const NO_DATA = "Keine Werte im Zeitraum.";

// Chart oder, ohne Daten, der Grund dafuer; liefert die Punkte im Ausschnitt
function visible(name, { points, reason }, days = 1) {
  const [from, to] = period.selected();
  const list = points.filter((p) => addDays(p.date, days - 1) >= from && p.date <= to);
  $(`${name}-chart`).hidden = !list.length;
  setMsg(`${name}-hint`, list.length ? "" : points.length ? NO_DATA : reason);
  return list;
}

function addDays(iso, days) {
  const d = new Date(chartTime(iso) + days * DAY_MS);
  return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`;
}

const domain = () => period.selected().map(chartTime);

// Titel mit dem letzten Wert im Ausschnitt
function title(id, text, points, format) {
  $(id).textContent = text + (points.length ? ` · ${format(points.at(-1))}` : "");
}

function renderReadout(point) {
  const box = $("fitness-readout");
  box.replaceChildren();
  if (!point) return;
  const zone = ZONES.find((z) => point.form >= z.from);
  const value = (label, text, cls) => {
    const item = el("div", undefined, "value");
    const name = el("span", label, "name");
    if (cls) name.prepend(el("i", undefined, cls));
    item.append(name, el("b", text));
    return item;
  };
  const state = el("span", zone.name, "state");
  state.prepend(el("i", undefined, `dot ${zone.cls}`));
  box.append(el("span", chartDate(point.date), "date"), value("Fitness", num(point.fitness), "s1"),
    value("Ermüdung", num(point.fatigue), "s2"), value("Form", signed(point.form)), state);
}

function renderFitness() {
  const points = visible("fitness", overviewData.fitness);
  $("fitness-readout").hidden = !points.length;
  if (!points.length) return;
  const column = (key) => points.map((p) => p[key]);
  const forms = column("form");
  vChart($("fitness-chart"), {
    label: `Fitness, Ermüdung und Form, zuletzt Fitness ${num(points.at(-1).fitness)}, Form ${signed(points.at(-1).form)}`,
    times: points.map((p) => chartTime(p.date)),
    domain: domain(),
    panels: [
      { height: [150, 220], title: "Load pro Tag", series: [
        { kind: "area", values: column("fitness"), cls: "line" },
        { kind: "line", values: column("fatigue"), cls: "line2" },
      ] },
      { height: [120, 140], title: "Form", zones: ZONES, ticks: [-30, -10, 5, 20],
        domain: [Math.min(-35, ...forms), Math.max(25, ...forms)], series: [{ kind: "zoned", values: forms }] },
    ],
    onSelect: (i) => renderReadout(points[i ?? points.length - 1]),
  });
}

// Stunden je Woche, gestapelt nach Zonen; der Rest hat keine Zonendaten
function renderWeeks() {
  const points = visible("weeks", overviewData.weeks, 7);
  // die laufende Woche ist noch unvollstaendig und wird so benannt
  title("weeks-title", "Stunden und Zonen", points,
    (w) => `${num(w.hours, 1)} h${addDays(w.date, 6) >= localToday() ? " diese Woche" : ""}`);
  const zones = new Map(overviewData.zones.points.map((w) => [w.date, w]));
  const weeks = points.map((w) => zones.get(w.date) || { hr: [], power: [] });
  const has = (source) => weeks.some((w) => w[source].some((h) => h > 0));
  if (!zoneChosen) zoneSource = !has("hr") && has("power") ? "power" : "hr";
  for (const button of document.querySelectorAll("#zone-source button")) {
    button.setAttribute("aria-pressed", String(button.dataset.source === zoneSource));
  }
  const sum = (list) => list.reduce((a, b) => a + b, 0);
  const hours = weeks.map((w) => w[zoneSource]);
  const zoned = hours.map(sum);
  const groups = wide.matches ? ZONE_SINGLE : ZONE_GROUPS;
  const parts = groups.map((g) => ({ ...g, values: hours.map((h) => sum(g.zones.map((z) => h[z] || 0))) }));
  // unter einer Minute ist Rundung, kein fehlender Wert
  const rest = points.map((w, i) => (w.hours - zoned[i] > 1 / 60 ? w.hours - zoned[i] : 0));
  if (sum(rest)) parts.push({ ...ZONE_NONE, values: rest });
  $("weeks-legend").replaceChildren(...[...parts, { name: "Soll aus dem Plan", cls: "soll" }].map((g) => {
    const item = el("span", g.name);
    item.prepend(el("i", undefined, g.cls === "soll" ? "soll" : `vbar ${g.cls}`));
    return item;
  }));
  if (!points.length) return;
  const total = sum(zoned);
  const easy = `${num((sum(hours.map((h) => sum(h.slice(0, 2)))) / total) * 100)} % der Zeit in Zonen locker (Z1–2)`;
  setMsg("weeks-hint", total ? easy : overviewData.zones.reason
    || (zoneSource === "hr" ? "Keine Puls-Zonen im Zeitraum." : "Keine Leistungs-Zonen im Zeitraum."));
  const times = points.map((w) => chartTime(w.date));
  const clock = (h) => duration(h * 60);
  vChart($("weeks-chart"), {
    label: `Stunden pro Woche nach Zonen, letzte Woche ${num(points.at(-1).hours, 1)} h${total ? `, ${easy}` : ""}`,
    times,
    domain: [times[0], times.at(-1) + 7 * DAY_MS],
    barDays: 7,
    lastRunning: addDays(points.at(-1).date, 6) >= localToday(),
    panels: [{ height: [170, 220], title: "Stunden pro Woche", series: [
      { kind: "stack", values: points.map((_, i) => zoned[i] + rest[i]), parts },
      { kind: "steps", values: points.map((w) => w.target_hours), cls: "soll" },
    ] }],
    tip: (i) => [`Woche ab ${chartDay(times[i])}`,
      ...(points[i].target_hours === null ? [] : [`Soll ${clock(points[i].target_hours)}`]),
      ...parts.filter((p) => p.values[i] > 0).map((p) => ({ name: p.name, cls: p.cls, value: clock(p.values[i]) })),
      { name: "gefahren", value: clock(points[i].hours) }],
  });
}

const WKG_DOTS = 40; // mehr Punkte verdecken die Linie

function renderWkg() {
  const points = visible("wkg", overviewData.wkg);
  const format = (p) => `${num(p.value, 2)} W/kg`;
  title("wkg-title", "W/kg im Verlauf", points, format);
  if (!points.length) {
    renderFacts("wkg-facts", []);
    return;
  }
  const first = points[0], last = points.at(-1);
  const change = wkgChange(first, last);
  const text = (hundredths) => `${hundredths > 0 ? "+" : hundredths < 0 ? "−" : ""}${num(Math.abs(hundredths) / 100, 2)}`;
  const cause = (diff, more, less, same) => (diff > 0 ? more : diff < 0 ? less : same);
  renderFacts("wkg-facts", [
    [text(change.total), first.date > period.selected()[0] ? `seit ${dayLabel(first.date)}` : "im Zeitraum"],
    [text(change.watts), cause(last.ftp - first.ftp, "durch mehr Watt", "durch weniger Watt", "gleiche FTP")],
    [text(change.weight), cause(last.weight - first.weight, "durch mehr Gewicht", "durch weniger Gewicht", "gleiches Gewicht")],
  ]);
  const ftpText = (p) => `${num(p.ftp)} W vom ${dayLabel(p.ftp_date)}`;
  setMsg("wkg-hint", `Letzte FTP: ${ftpText(last)}`);
  const measured = points.filter((p) => p.measured).length <= WKG_DOTS;
  vChart($("wkg-chart"), {
    label: `W/kg im Verlauf: von ${format(first)} auf ${format(last)}`,
    times: points.map((p) => chartTime(p.date)),
    domain: domain(),
    panels: [{ height: [160, 200],
      marks: points.filter((p) => p.ftp_date === p.date).map((p) => ({ time: chartTime(p.date), text: `${num(p.ftp)} W` })),
      series: [
        { kind: "line", values: points.map((p) => p.value), cls: "line" },
        ...(measured ? [{ kind: "dots", values: points.map((p) => (p.measured ? p.value : null)) }] : []),
      ] }],
    tip: (i) => [chartDate(points[i].date), format(points[i]), `FTP ${ftpText(points[i])}`,
      `Gewicht ${num(points[i].weight, 1)} kg (Mittel 14 Tage)`],
  });
}

const PLACES = [{ key: "indoor", name: "drinnen", cls: "line" }, { key: "outdoor", name: "draussen", cls: "line2" }];

// Punkte getrennt nach drinnen und draussen: die Werte sind nicht vergleichbar
function renderPlaces(name, element, heading, unit, digits, { refs, trend } = {}) {
  const points = visible(name, element);
  const rows = (p) => PLACES.filter(({ key }) => p[key] !== null).map((place) => ({ ...place, text: `${num(p[place.key], digits)}\u00a0${unit}` }));
  const format = (p) => rows(p).map((row) => `${row.text} ${row.name}`).join(", ");
  title(`${name}-title`, heading, points, format);
  $(`${name}-legend`).hidden = !points.length;
  if (!points.length) return;
  const times = points.map((p) => chartTime(p.date));
  const values = (key) => points.map((p) => p[key]);
  const lines = trend ? PLACES.map(({ key, cls }) => ({ kind: "trend", values: vTrend(times, values(key)), cls })).filter((l) => l.values) : [];
  vChart($(`${name}-chart`), {
    label: `${heading}: zuletzt ${format(points.at(-1))}`,
    times,
    domain: domain(),
    panels: [{ height: [160, 200], refs, series: [
      ...lines, ...PLACES.map(({ key }) => ({ kind: "dots", values: values(key), dot: key })),
    ] }],
    tip: (i) => [chartDate(points[i].date), ...rows(points[i]).map((row) => `${row.name} ${row.text}`)],
  });
}

// "29.–30.12.", ueber den Monatswechsel "31.10.–1.11."
function pairLabel({ from, to }) {
  return `${from.slice(0, 7) === to.slice(0, 7) ? `${Number(from.slice(8))}.` : dayLabel(from)}–\u2060${dayLabel(to)}`; // Wortverbinder: kein Umbruch im Datum
}

function renderBiggestDay() {
  const points = visible("biggest", overviewData.biggest_day, 7);
  const largest = (key) => points.map((w) => w[key]).filter(Boolean).reduce((a, b) => (a && a.hours >= b.hours ? a : b), null);
  const day = largest("day"), pair = largest("pair");
  $("biggest-chart").hidden = $("biggest-legend").hidden = !day;
  const running = points.length > 0 && addDays(points.at(-1).date, 6) >= localToday();
  title("biggest-title", "Grösster Tag", day ? points : [],
    (w) => `${num(w.day?.hours || 0, 1)} h${running ? " diese Woche" : ""}`);
  if (!day) {
    renderFacts("biggest-facts", []);
    if (points.length) setMsg("biggest-hint", "Keine Fahrten im Zeitraum.");
    return;
  }
  renderFacts("biggest-facts", [
    [`${num(day.hours, 1)} h`, `grösster Tag, ${dayLabel(day.date)}`],
    pair ? [`${num(pair.hours, 1)} h`, `zwei Tage in Folge, ${pairLabel(pair)}`] : ["–", "zwei Tage in Folge"],
  ]);
  const times = points.map((w) => chartTime(w.date));
  const clock = (h) => duration(h * 60);
  const weekday = (iso) => new Date(chartTime(iso)).toLocaleDateString("de-CH", { weekday: "short" });
  const place = (d) => [d.indoor && "drinnen", d.outdoor && "draussen"].filter(Boolean).join(" und ") || "laut Rückmeldung";
  vChart($("biggest-chart"), {
    label: `Grösster Tag je Woche in Stunden, im Zeitraum ${clock(day.hours)}${pair ? `, zwei Tage in Folge ${clock(pair.hours)}` : ""}`,
    times,
    domain: [times[0], times.at(-1) + 7 * DAY_MS],
    barDays: 7,
    lastRunning: running,
    panels: [{ height: [160, 200], series: [
      { kind: "bars", values: points.map((w) => w.day?.hours ?? null) },
      { kind: "steps", values: points.map((w) => w.pair?.hours ?? null), cls: "pair", gap: true },
    ] }],
    tip: (i) => {
      const { day: d, pair: p } = points[i];
      return [`Woche ab ${chartDay(times[i])}`,
        ...(d ? [`${weekday(d.date)} ${dayLabel(d.date)}: ${clock(d.hours)}`, place(d)] : ["keine Fahrt"]),
        ...(d?.elevation ? [`${num(d.elevation)} Hm`] : []),
        ...(p ? [`Zwei Tage ${pairLabel(p)}: ${clock(p.hours)}`] : [])];
    },
  });
}

// Tooltip-Tabelle: gegessen und Ziel, je total und pro Stunde
function fuelTable({ grams, per_hour: perHour, target }) {
  const table = el("table");
  for (const cells of [
    ["", "total", "pro Stunde"],
    ...(grams === null ? [] : [["Gegessen", `${num(grams)} g`, `${num(perHour)} g`]]),
    ["Ziel", `${num(target.grams_low)}–${num(target.grams_high)} g`, `${target.low}–${target.high} g`],
  ]) {
    const row = el("tr");
    row.append(...cells.map((text) => el("td", text)));
    table.append(row);
  }
  return table;
}

// Gegessene Kohlenhydrate je Fahrt in Prozent des Mindestziels dieses Tages: eine Ziellinie fuer alle
const FUEL_STEP = 50;  // Prozent je Gitterlinie
const FUEL_SLOTS = 12; // wenige Fahrten: Balken nicht breiter als 1/12
const FUEL_LABELS = 4;

function renderFueling() {
  const points = visible("fueling", overviewData.fueling);
  const logged = points.filter((p) => p.per_hour !== null);
  const reached = logged.filter((p) => p.reached).length;
  const missing = points.length - logged.length;
  const summary = `${reached} von ${logged.length} ${logged.length === 1 ? "Tag" : "Tagen"} im Ziel`;
  $("fueling-title").textContent = `Verpflegung${logged.length ? ` · ${summary}` : ""}`;
  $("fueling-legend").hidden = !points.length;
  $("fueling-missing").textContent = `${missing} nicht erfasst`;
  $("fueling-missing").parentElement.hidden = !missing;
  if (!points.length) return;
  const percent = (p) => (p.per_hour / p.target.low) * 100;
  const top = Math.max(3, Math.ceil(Math.max(...logged.map(percent), 0) / FUEL_STEP)) * FUEL_STEP;
  // gleich breite Plaetze statt Zeitachse: ein "Tag" der Achse je Fahrt
  const times = points.map((_, i) => i * DAY_MS);
  const slots = Math.max(FUEL_SLOTS, points.length);
  const every = Math.ceil(slots / FUEL_LABELS);
  vChart($("fueling-chart"), {
    label: `Kohlenhydrate je Fahrtag in Prozent des Mindestziels: ${summary}, ${missing} nicht erfasst`,
    times,
    domain: [0, slots * DAY_MS],
    barDays: 1,
    xTicks: points.flatMap((p, i) => (i % every ? [] : [{ time: times[i] + DAY_MS / 2, text: chartDay(chartTime(p.date)) }])),
    panels: [{ height: [160, 200], title: "% des Mindestziels", domain: [0, top],
      ticks: Array.from({ length: top / FUEL_STEP + 1 }, (_, i) => i * FUEL_STEP),
      refs: [{ value: 100, text: "Ziel" }],
      series: [
        { kind: "bars", values: points.map((p) => (p.reached ? percent(p) : null)) },
        // 0 g bleibt als schmaler Balken sichtbar
        { kind: "bars", values: points.map((p) => (p.reached === false ? Math.max(3, percent(p)) : null)), cls: "low" },
        { kind: "dots", values: points.map((p) => (p.per_hour === null ? 0 : null)), dot: "missing" },
      ] }],
    tip: (i) => {
      const p = points[i];
      const state = p.reached ? ["✓ Ziel erreicht", "ok"] : p.reached === false ? ["zu wenig", "low"] : ["nicht erfasst", ""];
      return [`${chartDate(p.date)} · ${duration(p.minutes)}`, el("b", ...state), fuelTable(p),
        ...(p.planned_only ? ["geplant, nicht übernommen"] : []),
        ...(p.rides > 1 ? [`${p.rides} Fahrten zusammen`] : p.rides ? [] : ["laut Rückmeldung"])];
    },
  });
}

// Leistungskurve: live von intervals.icu, je Zeitraum einmal; beim Ziehen am Schieber erst nach einer Pause
const curves = new Map();
let curveTimer = null;

function drawCurve(data) {
  curveData = data;
  const { points, reason, weight } = data;
  const locked = points.length > 0 && !weight.now;
  const unit = locked ? "w" : curveUnit;
  for (const button of document.querySelectorAll("#curve-unit button")) {
    button.disabled = locked && button.dataset.unit === "kg";
    button.setAttribute("aria-pressed", String(button.dataset.unit === unit));
  }
  $("curve-chart").hidden = !points.length;
  setMsg("curve-hint", points.length ? (locked ? "W/kg braucht ein Gewicht aus einem Check-in." : "") : reason);
  if (!points.length) return;
  const values = (key) => points.map((p) => {
    if (p[key] === null || unit === "w") return p[key];
    return weight[key] ? p[key] / weight[key] : null;
  });
  const now = values("now"), before = values("before");
  const text = (v) => (v === null ? "–" : unit === "w" ? `${num(v)} W` : `${num(v, 2)} W/kg`);
  vChart($("curve-chart"), {
    label: `Leistungskurve, ${points.map((p, i) => `${DURATIONS[p.secs]} ${text(now[i])}`).join(", ")}`,
    times: points.map((_, i) => i),
    domain: [-0.3, points.length - 0.7],
    xTicks: points.map((p, i) => ({ time: i, text: DURATIONS[p.secs] })),
    panels: [{ height: [170, 220], series: [
      { kind: "line", values: before, cls: "prev" },
      { kind: "line", values: now, cls: "line", dots: true },
    ] }],
    tip: (i) => [`Beste ${DURATIONS[points[i].secs]}`, `jetzt ${text(now[i])}`, `davor ${text(before[i])}`],
  });
}

// delay: beim Schieben des Zeitraums nicht fuer jeden Zwischenstand laden
function renderCurve(delay) {
  const [from, to] = period.selected();
  const key = `${from} ${to}`;
  clearTimeout(curveTimer);
  if (curves.has(key)) {
    drawCurve(curves.get(key));
    return;
  }
  curveData = null;
  $("curve-chart").hidden = true; // keine alten Werte unter neuem Zeitraum
  setMsg("curve-hint", "Lädt …");
  curveTimer = setTimeout(async () => {
    const failed = { points: [], reason: "Laden fehlgeschlagen." };
    const { ok, data } = await api("GET", `/api/velo/power-curve?from=${from}&to=${to}`).catch(() => ({ ok: false }));
    if (ok && data.points.length) curves.set(key, data);
    if (period.selected().join(" ") === key) drawCurve(ok ? data : failed); // sonst inzwischen verschoben
  }, delay);
}

function renderCharts(curveDelay) {
  if (!overviewData) return;
  const { power, decoupling } = overviewData;
  renderFitness();
  renderWeeks();
  renderCurve(curveDelay);
  renderBiggestDay();
  renderFueling();
  renderPlaces("power", power, `Leistung bei ${power.reference_hr} bpm`, "W", 0, { trend: true });
  renderPlaces("decoupling", decoupling, "Puls-Drift lange Fahrten", "%", 1,
    { refs: [{ value: decoupling.limit_pct, text: `Richtwert ${decoupling.limit_pct} %` }] });
  renderWkg();
}

function renderOverview(data) {
  overviewData = data;
  curves.clear(); // nach einem Abgleich koennen neue Bestwerte dazugekommen sein
  renderTiles(data.tiles);
  period.setData(data.fitness.points.map((p) => ({ date: p.date, value: p.fitness })), data.program_start);
  renderCharts(0);
}

const period = rangeControl(() => renderCharts(400));

function renderHistory({ configured, history_loaded_at: loadedAt }) {
  $("history").hidden = false;
  $("load-history").hidden = !configured;
  $("load-history").textContent = loadedAt ? "Historie erneut laden" : "Historie laden";
  setMsg("history-hint", !configured
    ? "intervals.icu ist nicht verbunden: ohne API-Key kommen keine Fahrten."
    : loadedAt
      ? `Geladen am ${new Date(loadedAt).toLocaleDateString("de-CH")}.`
      : "Holt einmalig bis zu 12 Monate Fahrten von intervals.icu. Kalender und kcal vergangener Tage bleiben unverändert.");
}

async function loadOverview() {
  const { ok, data } = await api("GET", "/api/velo/overview");
  setMsg("page-msg", ok ? "" : data.error || "Laden fehlgeschlagen.");
  if (!ok) return;
  renderOverview(data);
  renderHistory(data.intervals);
  return data;
}

async function loadMonth() {
  const requested = shownMonth;
  const first = new Date(`${requested}-01T12:00:00`);
  $("month-title").textContent = first.toLocaleDateString("de-CH", { month: "long", year: "numeric" });
  const { ok, data } = await api("GET", `/api/velo/month/${requested}`);
  if (requested !== shownMonth) return; // inzwischen weitergeblaettert
  const grid = $("calendar");
  grid.replaceChildren();
  if (!ok) return;
  for (const name of ["Mo", "Di", "Mi", "Do", "Fr", "Sa", "So"]) grid.append(el("span", name, "dh"));
  for (let i = 0; i < (first.getDay() + 6) % 7; i++) grid.append(el("span"));
  for (const day of data.days) {
    const cell = el("button", undefined, `cell day ${day.state || ""}`);
    cell.type = "button";
    if (day.date === localToday()) cell.classList.add("today");
    const load = day.load === null ? "" : num(day.load);
    const fallback = { done: "✓", skipped: "–", indoor: "✓", outdoor: "✓" }[day.state] || "";
    cell.append(el("span", String(Number(day.date.slice(8)))), el("b", load || fallback));
    const text = [dayLabel(day.date), STATES[day.state], load && `Load ${load}`].filter(Boolean).join(", ");
    cell.setAttribute("aria-label", text);
    cell.setAttribute("aria-pressed", String(day.date === selectedDay));
    cell.addEventListener("click", () => {
      selectedDay = day.date;
      for (const other of grid.querySelectorAll(".day")) other.setAttribute("aria-pressed", String(other === cell));
      renderDay(day);
    });
    grid.append(cell);
  }
  renderDay(data.days.find((d) => d.date === selectedDay));
}

function duration(minutes) {
  const total = Math.round(minutes);
  return `${Math.floor(total / 60)}:${String(total % 60).padStart(2, "0")} h`;
}

// Details des angetippten Tags unter dem Kalender
function renderDay(day) {
  const box = $("day-detail");
  box.replaceChildren();
  if (!day) return;
  const title = new Date(`${day.date}T12:00:00`).toLocaleDateString("de-CH", { weekday: "long", day: "numeric", month: "long" });
  box.append(el("h3", title));
  if (day.plan) box.append(el("p", `Plan: ${day.plan.title} · ${duration(day.plan.minutes)}`, "hint"));
  for (const ride of day.rides) {
    box.append(el("p", `${ride.name || "Fahrt"} · ${ride.indoor ? "drinnen" : "draussen"}`, "ride-name"));
    const values = [
      ["Dauer", ride.minutes, duration],
      ["Load", ride.load, num],
      ["Leistung Ø", ride.avg_watts, (v) => `${num(v)} W`],
      ["Gewichtet", ride.weighted_watts, (v) => `${num(v)} W`],
      ["Puls Ø", ride.avg_hr, (v) => `${num(v)} bpm`],
      ["Intensität", ride.intensity, (v) => `${num(v)} %`],
      ["Puls-Drift", ride.decoupling, (v) => `${num(v, 1)} %`],
    ].filter(([, value]) => value !== null);
    const list = el("dl", undefined, "ride-values");
    for (const [label, value, format] of values) {
      const item = el("div");
      item.append(el("dt", label), el("dd", format(value)));
      list.append(item);
    }
    box.append(list);
    const link = el("a", "Fahrt ansehen →", "ride-link");
    link.href = `fahrt.html?id=${encodeURIComponent(ride.id)}`;
    box.append(link);
  }
  if (!day.rides.length) {
    box.append(el("p", { skipped: "Keine Fahrt: ausgelassen.", done: "Als erledigt gemeldet, ohne Aufzeichnung.",
      planned: "Noch nicht gefahren." }[day.state] || "Keine Fahrt.", "hint"));
  }
}

function shiftMonth(step) {
  const [year, month] = shownMonth.split("-").map(Number);
  const next = new Date(year, month - 1 + step, 1, 12);
  shownMonth = `${next.getFullYear()}-${String(next.getMonth() + 1).padStart(2, "0")}`;
  loadMonth();
}

function historyMsg(text, failed = false) {
  $("history-msg").className = failed ? "msg" : "hint";
  setMsg("history-msg", text);
}

async function loadHistory() {
  const button = $("load-history");
  button.disabled = true;
  historyMsg("Lädt …");
  try {
    const { ok, data } = await api("POST", "/api/intervals/backfill");
    if (!ok || !data.loaded) {
      historyMsg(data.busy ? "Gerade läuft ein Abgleich, bitte gleich nochmals." : data.error || "Laden fehlgeschlagen.", true);
      return;
    }
    historyMsg(`${data.activities_added} Aktivitäten neu, ${data.wellness_days} Tage Fitness-Werte.`);
    await Promise.all([loadOverview(), loadMonth()]);
  } catch {
    historyMsg("Keine Verbindung. Bitte nochmals versuchen.", true);
  } finally {
    button.disabled = false;
  }
}

// wie die anderen Seiten: beim Oeffnen abgleichen (hoechstens alle 30 min), neue Fahrten dann nachzeichnen
async function syncIfStale() {
  const { ok, data } = await api("POST", "/api/intervals/sync?if_stale=1");
  if (ok && data.synced) await Promise.all([loadOverview(), loadMonth()]);
}

for (const button of document.querySelectorAll("#zone-source button")) {
  button.addEventListener("click", () => {
    zoneSource = button.dataset.source;
    zoneChosen = true;
    if (overviewData) renderWeeks();
  });
}
for (const button of document.querySelectorAll("#curve-unit button")) {
  button.addEventListener("click", () => {
    curveUnit = button.dataset.unit;
    for (const other of document.querySelectorAll("#curve-unit button")) other.setAttribute("aria-pressed", String(other === button));
    if (curveData) drawCurve(curveData);
  });
}
wide.addEventListener("change", () => { if (overviewData) renderWeeks(); });
for (const button of document.querySelectorAll("[data-info]")) {
  button.addEventListener("click", () => {
    const info = $(button.dataset.info);
    info.hidden = !info.hidden;
    button.setAttribute("aria-expanded", String(!info.hidden));
  });
}
$("prev-month").addEventListener("click", () => shiftMonth(-1));
$("next-month").addEventListener("click", () => shiftMonth(1));
$("load-history").addEventListener("click", loadHistory);

loadMonth();
// ohne Key gibt es nichts abzugleichen; offline zeigt die Seite den gespeicherten Stand
loadOverview().then((data) => (data?.intervals.configured ? syncIfStale() : null)).catch(() => {});
