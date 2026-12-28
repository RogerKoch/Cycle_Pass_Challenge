"use strict";

// Velo-Seite: Kacheln, Monatskalender und Verlaeufe aus /api/velo/*

const STATES = {
  indoor: "drinnen", outdoor: "draussen", done: "erledigt", skipped: "ausgelassen", planned: "geplant",
};

let range = "program";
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

// Chart oder, ohne Daten, der Grund dafuer
function renderChart(name, { points, reason }, draw, hint = "") {
  const box = $(`${name}-chart`);
  box.hidden = !points.length;
  if (points.length) draw(box, points);
  setMsg(`${name}-hint`, reason || hint);
}

function renderOverview(data) {
  renderTiles(data.tiles);
  renderChart("weeks", data.weeks, (box, points) => barChart(box,
    points.map((w) => ({ date: w.date, value: w.hours, target: w.target_hours })), { unit: "h", label: "Stunden pro Woche" }),
    "Balken Ist, gestrichelt Soll aus dem Plan");
  renderChart("fitness", data.fitness, (box, points) => lineChart(box,
    points.map((p) => ({ date: p.date, value: p.fitness })),
    { second: points.map((p) => ({ date: p.date, value: p.form })), decimals: 0, label: "Fitness", secondLabel: "Form" }),
    "Blau Fitness, braun Form");
  const power = data.power;
  $("power-title").textContent = `Leistung bei ${power.reference_hr} bpm`
    + (power.points.length ? ` · ${num(power.points.at(-1).value)} W` : "");
  renderChart("power", power, (box, points) => lineChart(box, points,
    { unit: "W", decimals: 0, label: "Leistung" }),
    "Mehr Watt beim gleichen Puls = fitter");
  const limit = data.decoupling.limit_pct;
  const latest = ({ points }, digits, unit) => (points.length ? ` · ${num(points.at(-1).value, digits)} ${unit}` : "");
  $("decoupling-title").textContent = `Entkopplung lange Fahrten${latest(data.decoupling, 1, "%")}`;
  $("ftp-title").textContent = `FTP pro kg${latest(data.ftp, 2, "W/kg")}`;
  renderChart("decoupling", data.decoupling, (box, points) => lineChart(box, points,
    { unit: "%", label: "Entkopplung", pointsOnly: true, target: limit, targetLabel: `${limit} %` }),
    `Unter der Linie (${limit} %) ist gut`);
  renderChart("ftp", data.ftp, (box, points) => lineChart(box, points, { unit: "W/kg", decimals: 2, label: "FTP pro kg" }));
}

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
  const requested = range;
  const { ok, data } = await api("GET", `/api/velo/overview?range=${requested}`);
  if (requested !== range) return; // inzwischen umgeschaltet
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

for (const button of document.querySelectorAll(".range button")) {
  button.addEventListener("click", () => {
    range = button.dataset.range;
    for (const other of document.querySelectorAll(".range button")) {
      other.setAttribute("aria-pressed", String(other === button));
    }
    loadOverview();
  });
}
$("prev-month").addEventListener("click", () => shiftMonth(-1));
$("next-month").addEventListener("click", () => shiftMonth(1));
$("load-history").addEventListener("click", loadHistory);

loadMonth();
// ohne Key gibt es nichts abzugleichen; offline zeigt die Seite den gespeicherten Stand
loadOverview().then((data) => (data?.intervals.configured ? syncIfStale() : null)).catch(() => {});
