"use strict";

// Velo-Seite: Kacheln, Monatskalender und Verlaeufe aus /api/velo/*

const STATES = {
  indoor: "drinnen", outdoor: "draussen", done: "erledigt", skipped: "ausgelassen", planned: "geplant",
};

let overviewData = null;
// Form-Zonen wie bei intervals.icu, von oben nach unten
const ZONES = [
  { from: 20, to: Infinity, cls: "z-transition", name: "Übergang" },
  { from: 5, to: 20, cls: "z-fresh", name: "Frisch" },
  { from: -10, to: 5, cls: "z-grey", name: "Grauzone" },
  { from: -30, to: -10, cls: "z-optimal", name: "Optimal" },
  { from: -Infinity, to: -30, cls: "z-risk", name: "Hohes Risiko" },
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
  const delta = values.fitness_delta === null ? "" : `${signed(values.fitness_delta)} in 4 Wo.`;
  tiles.append(
    tile("Fitness", num(values.fitness), delta),
    tile("Ermüdung", num(values.fatigue), "7 Tage"),
    tile("Form", signed(values.form), values.form_warning ? "stark ermüdet" : values.form < 0 ? "im Aufbau" : "erholt",
      values.form_warning),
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

function renderWeeks() {
  const points = visible("weeks", overviewData.weeks, 7);
  // die laufende Woche ist noch unvollstaendig und wird so benannt
  title("weeks-title", "Stunden pro Woche", points,
    (w) => `${num(w.hours, 1)} h${addDays(w.date, 6) >= localToday() ? " diese Woche" : ""}`);
  if (!points.length) return;
  const times = points.map((w) => chartTime(w.date));
  vChart($("weeks-chart"), {
    label: `Stunden pro Woche, letzte Woche ${num(points.at(-1).hours, 1)} h`,
    times,
    domain: [times[0], times.at(-1) + 7 * DAY_MS],
    barDays: 7,
    lastRunning: addDays(points.at(-1).date, 6) >= localToday(),
    panels: [{ height: [160, 200], series: [
      { kind: "bars", values: points.map((w) => w.hours) },
      { kind: "steps", values: points.map((w) => w.target_hours), cls: "soll" },
    ] }],
    tip: (i) => [`Woche ab ${chartDay(times[i])}`, `gefahren ${num(points[i].hours, 1)} h`,
      ...(points[i].target_hours === null ? [] : [`Soll ${num(points[i].target_hours, 1)} h`])],
  });
}

// Verlauf mit einer Reihe
function renderSingle(name, element, heading, unit, digits, options = {}) {
  const points = visible(name, element);
  const format = (p) => `${num(p.value, digits)} ${unit}`;
  title(`${name}-title`, heading, points, format);
  if (!points.length) return;
  vChart($(`${name}-chart`), {
    label: `${heading}: zuletzt ${format(points.at(-1))}`,
    times: points.map((p) => chartTime(p.date)),
    domain: domain(),
    panels: [{ height: [160, 200], refs: options.refs, series: [
      { kind: options.kind || "line", values: points.map((p) => p.value), cls: "line", dots: true },
    ] }],
    tip: (i) => [chartDate(points[i].date), format(points[i])],
  });
}

function renderCharts() {
  if (!overviewData) return;
  const { power, decoupling, ftp } = overviewData;
  renderFitness();
  renderWeeks();
  renderSingle("power", power, `Leistung bei ${power.reference_hr} bpm`, "W", 0);
  renderSingle("decoupling", decoupling, "Entkopplung lange Fahrten", "%", 1,
    { kind: "dots", refs: [{ value: decoupling.limit_pct, text: `Grenze ${decoupling.limit_pct} %` }] });
  renderSingle("ftp", ftp, "FTP pro kg", "W/kg", 2);
}

function renderOverview(data) {
  overviewData = data;
  renderTiles(data.tiles);
  period.setData(data.fitness.points.map((p) => ({ date: p.date, value: p.fitness })), data.program_start);
  renderCharts();
}

const period = rangeControl(renderCharts);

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
      ["Entkopplung", ride.decoupling, (v) => `${num(v, 1)} %`],
    ].filter(([, value]) => value !== null);
    const list = el("dl", undefined, "ride-values");
    for (const [label, value, format] of values) {
      const item = el("div");
      item.append(el("dt", label), el("dd", format(value)));
      list.append(item);
    }
    box.append(list);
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
