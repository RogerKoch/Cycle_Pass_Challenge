"use strict";

const SEVERITY_LABEL = { alert: "Dringend", warn: "Achtung", info: "Hinweis" };
const TABS = ["woechentlich", "ftp", "benchmark"];
const TABLE_ROWS = 10;
const METRICS = {
  weight_kg: { label: "Gewicht", unit: "kg" },
  bodyfat_pct: { label: "Körperfett", unit: "%" },
  muscle_kg: { label: "Muskelmasse", unit: "kg" },
};

// Fragebogen: Stufe 0-3 je Frage; Beschriftung je Stufe erscheint unter den Chips
const SIGNAL_QUESTIONS = [
  ["sleep", "Schlaf schlecht", ["erholt geschlafen", "etwas unruhig", "deutlich zu kurz / oft wach", "kaum geschlafen"]],
  ["legs", "Beine platt", ["frisch", "leicht müde", "schwer, Watt fehlen", "leer, kein Antritt"]],
  ["hunger", "Dauerhunger", ["normal", "öfter Appetit", "ständig hungrig trotz Plan", "Heisshunger, kaum zu stoppen"]],
  ["back", "Rücken nach langen Fahrten",
    ["keine Beschwerden", "leichtes Ziehen", "Schmerz, der nachwirkt", "stark, Alltag beeinträchtigt"]],
  ["effort", "Anstrengung höher bei gleicher Leistung",
    ["normal", "etwas höher", "Z2 fühlt sich wie Tempo an", "gleiche Watt kaum haltbar"]],
];

const state = { checkins: [], summary: null, targetWeight: null, showAll: false };

const shortDate = (iso, options = { day: "numeric", month: "short" }) =>
  new Date(`${iso}T12:00:00`).toLocaleDateString("de-CH", options);

// Erfasst seit Montag dieser Woche?
function thisWeek(iso) {
  const today = new Date(`${localToday()}T12:00:00`);
  today.setDate(today.getDate() - ((today.getDay() + 6) % 7));
  return Boolean(iso) && new Date(`${iso}T12:00:00`) >= today;
}

// Erfassungskarte: diese Woche erledigt = zugeklappt mit Haken
function markDone(id, done) {
  const card = $(id);
  card.querySelector(".check-mark").hidden = !done;
  card.open = !done;
}

// ---------------------------------------------------------------- Reiter

function showTab() {
  const hash = location.hash.slice(1);
  const tab = TABS.includes(hash) ? hash : "woechentlich";
  for (const name of TABS) $(name).hidden = name !== tab;
  for (const link of document.querySelectorAll("[data-tab]")) {
    link.setAttribute("aria-current", link.dataset.tab === tab ? "page" : "false");
  }
  // Anker innerhalb eines Reiters (z.B. #review) erst nach dem Einblenden anspringen
  if (hash && !TABS.includes(hash)) document.getElementById(hash)?.scrollIntoView();
}

// ---------------------------------------------------------------- Check-ins

function renderChart() {
  const key = $("chart-metric").querySelector("input:checked").value;
  const { label, unit } = METRICS[key];
  // Nur-Gewicht-Check-ins tragen abgeleitete KF-/Muskelwerte: dort nicht als Messpunkt zeichnen
  const points = [...state.checkins].reverse()
    .filter((c) => key === "weight_kg" || !c.weight_only)
    .map((c) => ({ date: c.checkin_date, value: c[key] }));
  lineChart($("checkin-chart"), points, {
    unit, label, target: key === "weight_kg" ? state.targetWeight : null,
  });
}

// Gewichtskarte: aktuell gross, Weg vom ersten Check-in zum Ziel, Trend
function renderHero() {
  const latest = state.checkins[0];
  const card = $("weight-hero");
  card.hidden = !latest;
  $("kicker").textContent = latest ? `Letzter Check-in ${shortDate(latest.checkin_date)}` : "Noch kein Check-in";
  if (!latest) return;
  const start = state.checkins[state.checkins.length - 1].weight_kg;
  const target = state.targetWeight;
  const trend = state.summary?.trend_kg_per_week;
  const nodes = [el("p", "Gewicht", "label"), el("p", `${fmt(latest.weight_kg, 1)} kg`, "big")];
  if (target !== null && start > target) {
    const share = Math.min(1, Math.max(0, (start - latest.weight_kg) / (start - target)));
    const track = el("div", undefined, "progress");
    const fill = el("span");
    fill.style.width = `${share * 100}%`;
    track.append(fill);
    const ends = el("div", undefined, "ends");
    ends.append(el("span", `Start ${fmt(start, 1)}`), el("span", `Ziel ${fmt(target, 1)} kg`));
    nodes.push(track, ends);
  }
  nodes.push(el("p", trend === null || trend === undefined ? "Trend: noch zu wenig Werte"
    : `Trend (2 Wochen): ${trend > 0 ? "+" : ""}${fmt(trend, 2)} kg/Woche (${fmt(state.summary.trend_pct_per_week, 2)} %)`, "label"));
  card.replaceChildren(...nodes);
}

function renderCheckinList() {
  const shown = state.showAll ? state.checkins : state.checkins.slice(0, TABLE_ROWS);
  const items = shown.map((c) => {
    const star = c.weight_only ? "*" : "";
    const source = c.source === "intervals" ? "Garmin" : c.weight_only ? "nur Gewicht" : "manuell";
    const name = el("span", shortDate(c.checkin_date, { day: "numeric", month: "short", year: "numeric" }), "name");
    name.append(el("span", `KF ${fmt(c.bodyfat_pct, 1)}${star} % · Muskel ${fmt(c.muscle_kg, 1)}${star} kg · FFM ${fmt(c.ffm_kg, 1)} kg · ${source}`, "sub"));
    const item = el("li");
    item.append(name, el("span", `${fmt(c.weight_kg, 1)} kg`, "weight"));
    return item;
  });
  $("checkin-list").replaceChildren(...items);
  $("checkin-more").hidden = state.checkins.length <= TABLE_ROWS;
  $("checkin-more").textContent = state.showAll ? "Weniger anzeigen" : `Alle anzeigen (${state.checkins.length})`;
}

async function loadCheckins() {
  const { data } = await api("GET", "/api/checkins");
  state.checkins = data || [];
  renderCheckinList();
  renderChart();
  renderHero();
  markDone("checkin", thisWeek(state.checkins[0]?.checkin_date));
}

async function saveCheckin(event) {
  event.preventDefault();
  const { ok, data } = await api("POST", "/api/checkins", formToObject(event.target));
  setMsg("checkin-msg", ok ? "" : data.error);
  if (ok) {
    event.target.reset();
    await Promise.all([loadCheckins(), loadReview()]);
  }
}

// ---------------------------------------------------------------- Fragebogen

async function loadSignals() {
  const { data } = await api("GET", "/api/signals");
  const rows = (data || []).slice(0, 8).map((s) => [
    shortDate(s.date, { day: "numeric", month: "numeric" }), s.sleep, s.legs, s.hunger, s.back, s.effort, s.resting_hr ?? "–",
  ]);
  const table = makeTable(["Datum", "Schlaf", "Beine", "Hunger", "Rücken", "Anstr.", "Ruhe-HF"], rows);
  table.id = "signals-table";
  for (const row of [...table.rows].slice(1)) {
    for (const cell of [...row.cells].slice(1, 6)) cell.className = `level-${cell.textContent}`;
  }
  $("signals-table").replaceWith(table);
  markDone("fragebogen", thisWeek(data?.[0]?.date));
}

function renderSignalQuestions() {
  const questions = SIGNAL_QUESTIONS.map(([name, label, texts]) => {
    const group = el("fieldset", undefined, "chips");
    const description = el("p", texts[0], "hint");
    group.append(el("legend", label));
    texts.forEach((text, level) => {
      const radio = el("input");
      radio.type = "radio";
      radio.name = name;
      radio.value = level;
      radio.checked = level === 0;
      radio.addEventListener("change", () => { description.textContent = `${level}: ${text}`; });
      const chip = el("label", undefined, `chip level-${level}`);
      chip.title = text;
      chip.append(radio, ` ${level}`);
      group.append(chip);
    });
    description.textContent = `0: ${texts[0]}`;
    group.append(description);
    return group;
  });
  $("signals-questions").replaceChildren(...questions);
}

async function saveSignals(event) {
  event.preventDefault();
  const body = {};
  for (const [key, value] of new FormData(event.target)) if (value !== "") body[key] = Number(value);
  const { ok, data } = await api("POST", "/api/signals", body);
  setMsg("signals-msg", ok ? "" : data.error);
  if (ok) {
    event.target.reset();
    renderSignalQuestions();
    await Promise.all([loadSignals(), loadReview()]);
  }
}

// ---------------------------------------------------------------- Review

async function loadReview() {
  const { ok, data } = await api("GET", "/api/review");
  if (!ok) {
    setMsg("review-msg", data.error);
    return;
  }
  setMsg("review-msg", "");
  const s = data.summary;
  state.summary = s;
  state.targetWeight = s.target_weight_kg ?? null;
  const running = s.sport === "running";
  document.querySelector('[data-tab="ftp"]').hidden = running;
  renderChart();
  renderHero();
  const num = (v, d = 0, unit = "") => (v === null || v === undefined ? "–" : `${fmt(v, d)}${unit}`);
  const tile = (value, label) => {
    const node = el("div");
    node.append(el("b", value), el("span", label));
    return node;
  };
  $("review-tiles").replaceChildren(
    ...(running ? [] : [tile(num(s.ftp_watts, 0, " W"), `FTP · ${num(s.watts_per_kg, 2)} W/kg`)]),
    tile(num(s.deficit_kcal), "Defizit heute (kcal)"),
    tile(num(s.energy_availability_avg, 1), "Ø EA 7 Tage (kcal/kg FFM)"));
  $("ftp-hero").hidden = !s.ftp_watts;
  $("ftp-hero").replaceChildren(el("p", "Aktuelle FTP", "label"), el("p", num(s.ftp_watts, 0, " W"), "big"),
    el("p", num(s.watts_per_kg, 2, " W/kg"), "label"));

  const findings = data.findings.map((f) => {
    const box = el("div", undefined, `finding ${f.severity}`);
    box.append(el("strong", `${SEVERITY_LABEL[f.severity]}: ${f.title}`), el("p", f.detail), el("p", `Quelle: ${f.source}`, "source"));
    const actions = el("div", undefined, "finding-actions");
    if (f.action) {
      box.append(el("p", `Vorschlag: ${f.action.label}`, "proposal"));
      const accept = el("button", "Übernehmen", "primary");
      accept.addEventListener("click", () => decide(f.key, "accepted"));
      actions.append(accept);
    }
    const dismiss = el("button", f.action ? "Verwerfen" : "Erledigt");
    dismiss.addEventListener("click", () => decide(f.key, "dismissed"));
    actions.append(dismiss);
    box.append(actions);
    return box;
  });
  $("review-findings").replaceChildren(...(findings.length ? findings : [el("p", "Keine offenen Befunde.", "hint")]));

  const rows = data.adjustments.map((a) => {
    const row = el("div", undefined, "adjustment");
    const period = a.end_date ? `${a.start_date} bis ${a.end_date}` : `ab ${a.start_date}`;
    row.append(el("span", `${a.active ? "● aktiv" : "○ beendet"} · ${a.label} (${period})`));
    const undo = el("button", "Rückgängig");
    undo.addEventListener("click", () => undoAdjustment(a.id));
    row.append(undo);
    return row;
  });
  $("adjustments").hidden = !rows.length;
  $("review-adjustments").replaceChildren(...rows);
  // Sprung vom Banner (#review): erst jetzt steht der Inhalt darueber
  if (!state.jumped && location.hash === "#review") $("review").scrollIntoView();
  state.jumped = true;
}

async function decide(key, decision) {
  const { ok, data } = await api("POST", "/api/review/decisions", { key, decision });
  setMsg("review-msg", ok ? "" : data.error);
  await loadReview();
}

async function undoAdjustment(id) {
  const { ok, data } = await api("DELETE", `/api/adjustments/${id}`);
  setMsg("review-msg", ok ? "" : data.error);
  await loadReview();
}

// ---------------------------------------------------------------- Start

$("checkin-form").addEventListener("submit", saveCheckin);
$("signals-form").addEventListener("submit", saveSignals);
$("chart-metric").addEventListener("change", renderChart);
$("checkin-more").addEventListener("click", () => {
  state.showAll = !state.showAll;
  renderCheckinList();
});
window.addEventListener("hashchange", showTab);

const testOptions = { history: true, onSaved: loadReview };
function loadAll() {
  loadCheckins();
  renderSignalQuestions();
  loadSignals();
  loadReview();
  mountFtp($("ftp-box"), testOptions);
  mountBenchmark($("benchmark-box"), testOptions);
}

showTab();
loadAll();
