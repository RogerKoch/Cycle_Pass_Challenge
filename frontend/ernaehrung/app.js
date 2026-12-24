"use strict";

const $ = (id) => document.getElementById(id);

// Log-Schluessel in zeitlicher Reihenfolge; training = Altwert (vor dem Tagesablauf: Snack 2 / Sport)
const MEAL_NAMES = {
  fruehstueck: "Frühstück",
  snack: "Zwischenmahlzeit Vormittag",
  mittag: "Mittag",
  snack_nachmittag: "Zwischenmahlzeit Nachmittag",
  pre: "Pre-Training",
  intra: "Während dem Training",
  post: "Post-Training",
  abend: "Abend",
  training: "Sport (alt)",
};
// Ohne Tagesablauf (Formelmodus): die fuenf klassischen Mahlzeiten
const FORMULA_MEALS = ["fruehstueck", "snack", "mittag", "training", "abend"];
const FORMULA_NAMES = { snack: "Snack 1", training: "Snack 2" };
const PHASE_NAMES = {
  phase0_wiedereinstieg: "Wiedereinstieg",
  base: "Base",
  build1: "Build 1",
  build2: "Build 2",
  peak_taper: "Peak/Taper",
  passsaison: "Passsaison",
};
const ZXING_URL = "../shared/vendor/zxing-browser.min.js"; // erst beim Scannen geladen (~440 KB)

const state = {
  date: localIso(new Date()),
  day: null,
  view: "tag", // tag | woche | monat
  overview: [], // /api/plan/days (Woche bzw. Monat): [{date, target, eaten}]
  phase: null, // Phase des Tages fuer die Kopfzeile
  target: null, // {kcal, protein_g, carbs_g, fat_g} fuer den gewaehlten Tag
  plan: null, // /api/plan/<datum> (Mahlzeiten, Fueling, Hinweise) oder null
  meal: "fruehstueck",
  planned: false, // Dialoge legen geplante statt gegessene Eintraege an
  amount: null, // {food, entry?}
  scanControls: null,
  openMeals: {}, // "datum:mahlzeit" -> vom Nutzer auf- bzw. zugeklappt
};
let scanRun = 0; // zaehlt Starts/Stopps der Kamera: veraltete Starts brechen ab
let scanQueue = Promise.resolve();

async function api(method, path, body) {
  const options = { method, headers: {} };
  if (body !== undefined) {
    options.headers["Content-Type"] = "application/json";
    options.body = JSON.stringify(body);
  }
  // relativ zur App-Wurzel aufloesen (Seite liegt unter <praefix>/ernaehrung/)
  const response = await fetch(`..${path}`, options);
  const data = await response.json().catch(() => ({}));
  return { ok: response.ok, status: response.status, data };
}

function localIso(date) {
  const pad = (n) => String(n).padStart(2, "0");
  return `${date.getFullYear()}-${pad(date.getMonth() + 1)}-${pad(date.getDate())}`;
}

function shiftDate(iso, days) {
  const date = new Date(`${iso}T12:00:00`);
  date.setDate(date.getDate() + days);
  return localIso(date);
}

function el(tag, attrs = {}, ...children) {
  const node = document.createElement(tag);
  for (const [key, value] of Object.entries(attrs)) {
    if (key === "onclick") node.addEventListener("click", value);
    else if (key === "oninput") node.addEventListener("input", value);
    else if (key === "class") node.className = value;
    else node.setAttribute(key, value);
  }
  for (const child of children) if (child !== null && child !== undefined) node.append(child);
  return node;
}

const round = (value) => Math.round(Number(value));
const today = () => localIso(new Date());
const isToday = () => state.date === today();

function openDialog(id) {
  const dialog = $(id);
  if (!dialog.open) dialog.showModal();
}

function closeDialog(id) {
  const dialog = $(id);
  if (dialog.open) dialog.close();
  resetZoom();
}

// iOS Safari zoomt beim Fokus eines Feldes und bleibt nach dem Schliessen des Dialogs gezoomt:
// Fokus loesen und Zoom kurz per Viewport-Meta zuruecksetzen
function resetZoom() {
  if (document.activeElement) document.activeElement.blur();
  const meta = document.querySelector('meta[name="viewport"]');
  if (!meta) return;
  const original = meta.content;
  meta.content = `${original}, maximum-scale=1`;
  setTimeout(() => { meta.content = original; }, 300);
}

// ---------------------------------------------------------------- Tag laden/rendern

// Tag (Tagebuch + Soll) und je nach Ansicht die Uebersicht; jede Aenderung laedt ueber diese Funktion neu
async function loadDay() {
  const range = overviewRange();
  const [log, plan, overview, calendar] = await Promise.all([
    api("GET", `/api/food-log/${state.date}`),
    api("GET", `/api/plan/${state.date}`),
    api("GET", `/api/plan/days?from=${range[0]}&to=${range[1]}`),
    api("GET", `/api/calendar/day/${state.date}`),
  ]);
  if (!log.ok) {
    $("summary-msg").textContent = log.data.error || "Tag konnte nicht geladen werden";
    return;
  }
  state.day = log.data;
  state.overview = overview.ok ? overview.data.days : [];
  state.phase = calendar.ok && calendar.data.started ? calendar.data.phase : null;
  applyTarget(plan);
  render();
  if (state.view === "woche") loadReview();
  else $("review-card").hidden = true;
}

// Wochenreview: Ø Ist gegen Soll je Slot der 7 Tage vor dem ausgewaehlten Tag (nie ueber gestern hinaus), mit Hinweisen
async function loadReview() {
  const end = shiftDate(state.date < today() ? state.date : today(), -1);
  const { ok, data } = await api("GET", `/api/nutrition/review?to=${end}`);
  const card = $("review-card");
  card.hidden = false;
  if (!ok) {
    card.replaceChildren(el("h2", {}, "Wochenreview"), el("p", { class: "hint" }, data.error));
    return;
  }
  const short = { day: "numeric", month: "short" };
  const period = `${fmtDate(data.from, short)}–${fmtDate(data.to, short)}`;
  if (!data.days_logged) {
    card.replaceChildren(el("h2", {}, "Wochenreview"), el("p", { class: "hint" }, `Keine erfassten Tage vom ${period}.`));
    return;
  }
  const findings = data.findings.map((f) => el("li", { class: `finding ${f.severity}` },
    el("b", {}, `${f.severity === "warn" ? "⚠ " : "ℹ "}${f.title}`), el("span", {}, f.detail)));
  const slots = data.slots.map((s) => el("div", { class: "slot" },
    el("div", { class: "slot-head" }, el("span", {}, s.label), el("span", {}, `${round(s.eaten.kcal)} / ${round(s.plan.kcal)} kcal`)),
    bar(s.eaten.kcal, s.plan.kcal),
    el("span", { class: "sub" }, [`${s.days_with_entry} von ${data.days_logged} Tagen erfasst`,
      s.pct_kcal === null ? null : `${s.pct_kcal} %`].filter(Boolean).join(" · "))));
  const d = data.daily;
  card.replaceChildren(...[
    el("p", { class: "kicker" }, [`${period} · ${data.days_logged} erfasste Tage`,
      data.days_estimated ? `${data.days_estimated} ${data.days_estimated === 1 ? "Tag" : "Tage"} mit Schätzung` : null]
      .filter(Boolean).join(" · ")),
    el("h2", {}, "Wochenreview"),
    el("p", { class: "average" }, el("b", {}, String(round(d.kcal.eaten))), ` / ${round(d.kcal.plan)} kcal pro Tag (${d.kcal.pct} %)`),
    ...[["Protein", "protein_g"], ["KH", "carbs_g"], ["Fett", "fat_g"]]
      .map(([label, key]) => macroRow(label, d[key].eaten, d[key].plan, "g")),
    findings.length ? el("ul", { class: "findings" }, ...findings) : el("p", { class: "hint" }, "Keine Auffälligkeiten."),
    el("h3", {}, "Je Mahlzeit"),
    ...slots,
    ...data.notes.map((note) => el("p", { class: "hint" }, note)),
  ]);
}

function applyTarget(plan) {
  if (!plan.ok) {
    state.target = null;
    state.plan = null;
    $("summary-msg").textContent = `Soll nicht verfügbar: ${plan.data.error}`;
    return;
  }
  const data = plan.data;
  $("summary-msg").textContent = data.event
    ? `🏁 ${data.event.name} · ${data.event.label}: ${data.timing_hints[0] || ""}`
    : "";
  state.target = { kcal: data.nutrition.target_kcal, ...data.macros };
  state.plan = data;
}

// ---------------------------------------------------------------- Ansichten (Tag/Woche/Monat)

const VIEWS = ["tag", "woche", "monat"];

function viewFromHash() {
  const hash = location.hash.slice(1);
  if (VIEWS.includes(hash)) return hash;
  return window.matchMedia("(min-width: 900px)").matches ? "monat" : "tag";
}

function mondayOf(iso) {
  const date = new Date(`${iso}T12:00:00`);
  return shiftDate(iso, -((date.getDay() + 6) % 7));
}

// Tag und Woche laden die Woche (Wochenleiste), Monat das ganze Raster
function overviewRange() {
  if (state.view === "monat") {
    const first = `${state.date.slice(0, 7)}-01`;
    const next = new Date(`${first}T12:00:00`);
    next.setMonth(next.getMonth() + 1);
    const last = shiftDate(localIso(next), -1);
    return [mondayOf(first), shiftDate(mondayOf(last), 6)];
  }
  const monday = mondayOf(state.date);
  return [monday, shiftDate(monday, 6)];
}

function isoWeek(iso) {
  const date = new Date(`${iso}T12:00:00`);
  date.setDate(date.getDate() + 3 - ((date.getDay() + 6) % 7)); // Donnerstag der Woche
  const firstThursday = new Date(date.getFullYear(), 0, 4);
  return 1 + Math.round(((date - firstThursday) / 86400000 - 3 + ((firstThursday.getDay() + 6) % 7)) / 7);
}

function fmtDate(iso, options) {
  return new Date(`${iso}T12:00:00`).toLocaleDateString("de-CH", options);
}

function viewLabel() {
  if (state.view === "monat") return fmtDate(state.date, { month: "long", year: "numeric" });
  if (state.view === "woche") {
    const monday = mondayOf(state.date);
    const range = `${fmtDate(monday, { day: "numeric", month: "short" })}–${fmtDate(shiftDate(monday, 6), { day: "numeric", month: "short" })}`;
    return `KW ${isoWeek(state.date)} · ${range}`;
  }
  const phase = state.phase
    ? `${PHASE_NAMES[state.phase.phase_id] || state.phase.phase_id} · Woche ${state.phase.week_in_phase}` : null;
  const date = fmtDate(state.date, { day: "numeric", month: "short" }); // Wochentag zeigt die Wochenleiste
  return [isToday() ? (phase ? null : `Heute, ${date}`) : date, phase].filter(Boolean).join(" · ");
}

// Wochenleiste: Haken = Tag im Soll
function renderStrip() {
  const monday = mondayOf(state.date);
  const sunday = shiftDate(monday, 6);
  const days = state.overview.filter((d) => d.date >= monday && d.date <= sunday)
    .map((d) => ({ date: d.date, status: dayState(d).cls === "ok" ? "done" : "" }));
  $("strip").replaceChildren(weekStrip(days,
    { selected: state.date, today: today(), onSelect: selectDay, statusNames: { done: "im Soll" } }));
}

function applyView() {
  $("month").hidden = state.view !== "monat";
  $("week").hidden = state.view !== "woche";
  $("cal-layout").classList.toggle("has-side", state.view !== "tag");
  for (const link of document.querySelectorAll("[data-view]")) {
    link.setAttribute("aria-current", link.dataset.view === state.view ? "page" : "false");
  }
}

// Pfeile der Kopfzeile: Tag +-1, Woche +-7, Monat +-1 Monat
function shiftView(direction) {
  if (state.view === "tag") state.date = shiftDate(state.date, direction);
  else if (state.view === "woche") state.date = shiftDate(state.date, 7 * direction);
  else {
    const date = new Date(`${state.date}T12:00:00`);
    date.setDate(1);
    date.setMonth(date.getMonth() + direction);
    const first = localIso(date);
    state.date = first.slice(0, 7) === today().slice(0, 7) ? today() : first;
  }
  return loadDay();
}

// Zustand eines Tages: vergangene Tage nach Ist/Soll, heute und Zukunft "offen"
function dayState(d) {
  if (!d.target) return { cls: "", diff: null };
  if (d.date >= today()) return { cls: "future", diff: null };
  if (!d.eaten) return { cls: "empty", diff: null };
  const ratio = d.eaten.kcal / d.target.kcal;
  const diff = d.eaten.kcal - d.target.kcal;
  return { cls: ratio < 0.9 ? "under" : ratio > 1.05 ? "over" : "ok", diff };
}

const signed = (value) => `${value > 0 ? "+" : value < 0 ? "−" : "±"}${Math.abs(round(value))}`;

function renderMonth() {
  const month = state.date.slice(0, 7);
  const head = ["Mo", "Di", "Mi", "Do", "Fr", "Sa", "So"].map((name) => el("div", { class: "dh" }, name));
  const cells = state.overview.map((d) => {
    const ds = dayState(d);
    const classes = ["cell", ds.cls, d.date.startsWith(month) ? "" : "out", d.date === today() ? "today" : "",
      d.date === state.date ? "sel" : "", d.planned ? "has-plan" : ""].join(" ");
    const text = d.target
      ? (d.eaten ? `${round(d.eaten.kcal)} / ${round(d.target.kcal)} kcal` : `Soll ${round(d.target.kcal)} kcal`)
      : "";
    const planText = d.planned ? `geplant ${round(d.planned.kcal)} kcal` : "";
    const title = [fmtDate(d.date, { weekday: "long", day: "numeric", month: "long" }), text, planText].filter(Boolean).join(" · ");
    return el("button", { class: classes, type: "button", title, "aria-label": title, onclick: () => selectDay(d.date) },
      el("span", { class: "num" }, String(Number(d.date.slice(8)))),
      d.eaten ? el("span", { class: "line" }, String(round(d.eaten.kcal))) : null,
      d.target ? el("span", { class: "line" }, d.eaten ? `/${round(d.target.kcal)}` : String(round(d.target.kcal))) : null,
      d.planned && !d.eaten ? el("span", { class: "line plan" }, `≈${round(d.planned.kcal)}`) : null);
  });
  $("month-grid").replaceChildren(...head, ...cells);
}

function statTile(value, label) {
  return el("div", {}, el("b", {}, value), el("span", {}, label));
}

// Kennzahlen der abgeschlossenen Tage und ein Balken je Tag (Ist gegen Soll, geplant heller)
function renderWeek() {
  const closed = state.overview.filter((d) => d.date < today() && d.eaten && d.target);
  const average = (pick) => (closed.length ? String(round(closed.reduce((sum, d) => sum + pick(d), 0) / closed.length)) : "–");
  $("week-stats").replaceChildren(
    statTile(average((d) => d.eaten.kcal), "Ø gegessen"),
    statTile(average((d) => d.target.kcal), "Ø Soll"),
    statTile(closed.length ? `${closed.filter((d) => dayState(d).cls === "ok").length}/${closed.length}` : "–", "im Soll"));
  const rows = state.overview.map((d) => {
    const ds = dayState(d);
    const goal = d.target ? d.target.kcal : 0;
    const fill = (kcal, cls) => {
      const node = el("span", { class: cls });
      node.style.width = `${goal ? Math.min(100, (kcal / goal) * 100) : 0}%`;
      return node;
    };
    const eaten = d.eaten ? d.eaten.kcal : 0;
    const planned = d.planned ? d.planned.kcal : 0;
    const value = !d.target ? "kein Soll"
      : eaten ? `${round(eaten)} / ${round(goal)}`
        : planned ? `≈${round(planned)} / ${round(goal)}` : `${round(goal)}`;
    const title = [fmtDate(d.date, { weekday: "long", day: "numeric", month: "long" }),
      d.eaten ? `Ist ${round(eaten)} kcal` : null, d.target ? `Soll ${round(goal)} kcal` : null,
      planned ? `geplant ${round(planned)} kcal (${round(d.planned.carbs_g)} g KH)` : null,
      ds.diff === null ? null : `${signed(ds.diff)} kcal`].filter(Boolean).join(" · ");
    const classes = ["day-row", ds.cls, d.date === state.date ? "current" : "", d.date === today() ? "today" : ""].join(" ");
    return el("button", { type: "button", class: classes, title, "aria-label": title, onclick: () => selectDay(d.date) },
      el("span", { class: "day" }, `${fmtDate(d.date, { weekday: "short" }).replace(".", "")} ${Number(d.date.slice(8))}`),
      el("span", { class: "track" }, planned ? fill(eaten + planned, "plan") : null, fill(eaten, "eaten")),
      el("span", { class: "value" }, value));
  });
  $("week-bars").replaceChildren(...rows);
}

async function selectDay(iso) {
  state.date = iso;
  await loadDay();
}

function render() {
  $("date-label").textContent = viewLabel();
  applyView();
  renderStrip();
  if (state.view === "monat") renderMonth();
  if (state.view === "woche") renderWeek();
  renderTotals();
  const isDayView = state.view === "tag";
  $("summary-title").hidden = isDayView;
  $("summary-title").textContent = fmtDate(state.date, { weekday: "long", day: "numeric", month: "long" });
  $("open-day").hidden = isDayView;
  $("meals").hidden = !isDayView;
  $("comment-card").hidden = !isDayView;
  renderPlan();
  renderMeals();
  if (isDayView) mountDayComment($("comment-card"), { base: "../", date: state.date });
}

// Sichtbare Log-Mahlzeiten: Slots des Tagesablaufs in Uhrzeit-Reihenfolge, dazu Schluessel mit Eintraegen
// (z. B. entfallener Snack, Altwert "training"); ohne Tagesablauf die klassischen fuenf
function visibleMeals() {
  if (!(state.plan && state.plan.timeline)) {
    return FORMULA_MEALS.map((key) => [key, FORMULA_NAMES[key] || MEAL_NAMES[key]]);
  }
  const keys = state.plan.timeline.map((slot) => slot.slot);
  const extra = Object.keys(MEAL_NAMES).filter((key) => !keys.includes(key) && state.day.meals[key].length);
  const labels = Object.fromEntries(state.plan.timeline.map((slot) => [slot.slot, slot.label]));
  return [...keys, ...extra].map((key) => [key, labels[key] || MEAL_NAMES[key]]);
}

const mealName = (key) => (visibleMeals().find(([k]) => k === key) || [key, MEAL_NAMES[key]])[1];

// Tagesablauf: Uhrzeit, Slot, Menge und Beispiele; heute wird der naechste Slot hervorgehoben
function renderTimeline(plan) {
  const nowTime = new Date().toTimeString().slice(0, 5);
  const next = isToday() ? plan.timeline.find((slot) => slot.time >= nowTime) : null;
  const rows = plan.timeline.map((slot) => el("tr", { class: `${slot.kind}${slot === next ? " next" : ""}` },
    el("td", { class: "time" }, slot.time),
    el("td", {}, slot.label, el("span", { class: "sub detail" }, slot.hint),
      slot.options.length ? el("span", { class: "sub options detail" }, slot.options.join(" · ")) : null),
    el("td", { class: "num" }, slot.kcal ? `${round(slot.kcal)} kcal` : "Wasser",
      slot.kcal ? el("span", { class: "sub" }, `${round(slot.protein_g)} g P · ${round(slot.carbs_g)} g KH · ${round(slot.fat_g)} g F`) : null)));
  const table = el("table", { class: "plan-meals timeline collapsed" }, el("tbody", {}, ...rows));
  const toggle = el("button", { type: "button", class: "secondary" }, "Details anzeigen");
  toggle.addEventListener("click", () => {
    const collapsed = table.classList.toggle("collapsed");
    toggle.textContent = collapsed ? "Details anzeigen" : "Details ausblenden";
  });
  return el("div", {}, toggle, table);
}

// Trainingsblock des Tages (vor Mittag-/Abendessen); Standard aus dem Profil, nur heute und kuenftig mit Training
function renderBlockSwitch(plan) {
  if (!plan.fueling || state.date < today()) return null;
  const options = [["midday", "Vor Mittagessen"], ["evening", "Vor Abendessen"]];
  const buttons = options.map(([block, label]) => el("button", {
    type: "button", class: block === plan.training_block ? "primary" : "secondary",
    onclick: () => setTrainingBlock(block),
  }, label));
  const changed = plan.training_block !== plan.training_block_default;
  return el("div", { class: "plan-line" }, el("span", {}, "Training:"), ...buttons,
    changed ? el("button", { type: "button", class: "secondary", onclick: () => setTrainingBlock(null) }, "Profil-Standard") : null);
}

async function setTrainingBlock(block) {
  const { ok, data } = await api("PUT", `/api/plan/${state.date}/training-block`, { block });
  if (!ok) {
    $("summary-msg").textContent = data.error;
    return;
  }
  await loadDay();
}

// Verteilung des Tagessolls auf Mahlzeiten, Fueling waehrend der Fahrt und Timing-Hinweise
function renderPlan() {
  const plan = state.plan;
  $("plan-card").hidden = !plan || state.view !== "tag";
  if (!plan) return;
  const m = plan.macros;
  const meals = plan.meals.map((meal) => el("tr", {},
    el("td", {}, meal.label, el("span", { class: "sub" }, meal.hint)),
    el("td", { class: "num" }, `${round(meal.kcal)} kcal`, el("span", { class: "sub" }, `${round(meal.protein_g)} g P · ${round(meal.carbs_g)} g KH · ${round(meal.fat_g)} g F`))));
  const fueling = plan.fueling && plan.fueling.carbs_g_per_hour_max > 0
    ? `Während der Fahrt: ${round(plan.fueling.carbs_g_per_hour_min)}–${round(plan.fueling.carbs_g_per_hour_max)} g KH/h `
      + `(gesamt ${round(plan.fueling.carbs_g_total_min)}–${round(plan.fueling.carbs_g_total_max)} g). ${plan.fueling.note}`
    : plan.fueling ? `Während der Fahrt: ${plan.fueling.note}` : null;
  // replaceChildren schreibt null als Text "null": nur echte Knoten uebergeben
  $("plan-body").replaceChildren(...[
    el("h2", {}, `Soll: ${round(plan.nutrition.target_kcal)} kcal`),
    el("p", { class: "hint" }, `Protein ${round(m.protein_g)} g · KH ${round(m.carbs_g)} g · Fett ${round(m.fat_g)} g`),
    renderBlockSwitch(plan),
    plan.timeline
      ? renderTimeline(plan)
      : el("table", { class: "plan-meals" }, el("tbody", {}, ...meals)),
    plan.fiber_g ? el("p", { class: "hint" }, `Ballaststoffe: ca. ${round(plan.fiber_g)} g`) : null,
    fueling && !plan.timeline ? el("p", { class: "hint" }, fueling) : null,
    ...plan.timing_hints.map((hint) => el("p", { class: "hint" }, hint)),
  ].filter((node) => node !== null));
}

function renderTotals() {
  const totals = state.day.totals;
  const target = state.target;
  const rows = [["Protein", "protein_g"], ["KH", "carbs_g"], ["Fett", "fat_g"]]
    .map(([name, key]) => macroRow(name, totals[key], target ? target[key] : null, "g"));
  const head = target
    ? [el("p", { class: "hint" }, `${round(totals.kcal)} von ${round(target.kcal)} kcal gegessen`),
      el("div", { class: "ring-row" }, kcalRing(totals.kcal, target.kcal), el("div", {}, ...rows))]
    : [el("div", {}, el("span", { class: "kcal-big" }, String(round(totals.kcal))), " kcal"), ...rows];
  $("totals").replaceChildren(...head, ...[diffLine(totals, target), plannedLine(target)].filter(Boolean));
}

const macroText = (m) => `${round(m.protein_g)} g P · ${round(m.carbs_g)} g KH · ${round(m.fat_g)} g F`;

// Geplante (noch nicht gegessene) Eintraege des Tages
function plannedLine(target) {
  const planned = state.day.planned_totals;
  if (!planned || !planned.kcal) return null;
  const text = `Geplant: ${round(planned.kcal)} kcal${target ? ` (Soll ${round(target.kcal)})` : ""} · ${macroText(planned)}`;
  const consume = state.date <= today()
    ? el("button", { type: "button", onclick: () => consumePlanned() }, "Alle geplanten übernehmen")
    : null;
  return el("div", { class: "plan-line" }, el("span", {}, text), consume);
}

// Abgeschlossene Tage: Abweichung zum Soll
function diffLine(totals, target) {
  if (!target || state.date >= today()) return null;
  if (!totals.kcal) return el("p", { class: "diff empty" }, "Nichts erfasst");
  const ds = dayState({ date: state.date, target, eaten: totals });
  const text = ds.cls === "ok" ? `im Soll (${signed(ds.diff)} kcal)` : `${signed(ds.diff)} kcal ${ds.diff < 0 ? "unter" : "über"} Soll`;
  return el("p", { class: `diff ${ds.cls}` }, text);
}

function bar(value, target) {
  const pct = target > 0 ? Math.min(100, (value / target) * 100) : 0;
  const node = el("div", { class: value > target * 1.05 ? "bar over" : "bar" }, el("span"));
  node.firstChild.style.width = `${pct}%`;
  return node;
}

function macroRow(name, value, target, unit) {
  return el("div", { class: "macro" },
    el("span", {}, name),
    target ? bar(value, target) : el("span"),
    el("span", { class: "num" }, target ? `${round(value)} / ${round(target)} ${unit}` : `${round(value)} ${unit}`));
}

function entryAmount(entry) {
  if (entry.grams === null) return "";
  if (entry.portion_g) {
    const count = entry.grams / entry.portion_g;
    if (Math.abs(count * 2 - Math.round(count * 2)) < 0.01) return `${count} × ${entry.portion_label}`;
  }
  return `${round(entry.grams)} g`;
}

// Richtwerte je Log-Mahlzeit aus dem Tagesplan; im Formelmodus Snack 1 -> "snack", Snack 2 -> "training"
const PLAN_SLOT_TO_MEAL = { snack_1: "snack", snack_2: "training" };

function mealTargets() {
  const targets = {};
  const slots = state.plan ? (state.plan.timeline || state.plan.meals) : [];
  for (const slot of slots) {
    targets[PLAN_SLOT_TO_MEAL[slot.slot] || slot.slot] = {
      kcal: slot.kcal, protein_g: slot.protein_g, carbs_g: slot.carbs_g, fat_g: slot.fat_g,
    };
  }
  return targets;
}

// Ein Ziel der Mahlzeit: ist / soll mit kleinem Balken (orange ab 110 %)
function goalCell(label, value, goal) {
  const pct = goal > 0 ? Math.min(100, (value / goal) * 100) : 0;
  const fill = el("span");
  fill.style.width = `${pct}%`;
  return el("div", {},
    el("span", { class: "label" }, label),
    el("span", { class: "value" }, el("b", {}, String(round(value))), goal === null ? "" : ` / ${round(goal)}`),
    goal === null ? null : el("div", { class: goal > 0 && value > goal * 1.1 ? "bar over" : "bar" }, fill));
}

const sumOf = (entries, field) => entries.reduce((sum, e) => sum + (e[field] || 0), 0);
const eatenOf = (meal) => state.day.meals[meal].filter((e) => e.status === "eaten");
const mealDone = (meal, goal) => Boolean(goal && goal.kcal > 0 && sumOf(eatenOf(meal), "kcal") >= goal.kcal * 0.8);

// Heute: die naechste noch offene Mahlzeit des Tagesablaufs
function currentMeal(targets) {
  if (!isToday() || !(state.plan && state.plan.timeline)) return null;
  const nowTime = new Date().toTimeString().slice(0, 5);
  const slot = state.plan.timeline.find((s) => s.slot !== "intra" && s.kcal > 0 && s.time >= nowTime
    && !mealDone(s.slot, targets[s.slot]));
  return slot ? slot.slot : null;
}

// Offen: heute die naechste und verpasste Mahlzeiten, an vergangenen Tagen alle ohne Haken.
// Erfasste und spaetere sind zugeklappt; was der Nutzer selbst auf-/zuklappt, bleibt so.
function mealOpen(meal, { done, current, time }) {
  const chosen = state.openMeals[`${state.date}:${meal}`];
  if (chosen !== undefined) return chosen;
  if (done || state.date > today()) return false;
  return meal === current || !(isToday() && time && time > new Date().toTimeString().slice(0, 5));
}

function renderMeals() {
  const future = state.date > today();
  const past = state.date < today();
  const targets = mealTargets();
  const current = currentMeal(targets);
  const times = Object.fromEntries(((state.plan && state.plan.timeline) || []).map((s) => [s.slot, s.time]));
  const sections = visibleMeals().map(([meal, name]) => {
    const entries = state.day.meals[meal];
    const eaten = eatenOf(meal);
    const planned = entries.filter((e) => e.status === "planned");
    const goal = targets[meal];
    const goals = [["kcal", "kcal"], ["KH g", "carbs_g"], ["Eiweiss g", "protein_g"], ["Fett g", "fat_g"]]
      .map(([label, field]) => goalCell(label, sumOf(eaten, field), goal ? goal[field] : null));
    const items = entries.map((entry) => {
      const details = [entry.status === "planned" ? "geplant" : null, entryAmount(entry)].filter(Boolean).join(" · ");
      return el("li", { class: entry.status === "planned" ? "planned-entry" : "", onclick: () => openEntry(entry) },
        el("span", { class: "name" }, entry.label, details ? el("span", { class: "sub" }, details) : null),
        el("span", { class: "kcal" }, `${round(entry.kcal)} kcal`));
    });
    const buttons = [];
    if (!future) buttons.push(el("button", { class: "primary", onclick: () => openSearch(meal) }, "+ Hinzufügen"));
    if (!past) buttons.push(el("button", { class: future ? "primary" : "", onclick: () => openSearch(meal, true) }, future ? "+ Planen" : "Planen"));
    if (canEstimate(meal, goal)) buttons.push(el("button", { onclick: () => openEstimate(meal) }, "≈ Schätzen"));
    buttons.push(el("button", { onclick: () => openTemplates(meal) }, "Vorlagen"));
    const done = mealDone(meal, goal);
    const summary = el("summary", { class: "meal-head" },
      times[meal] ? el("span", { class: "meal-time" }, times[meal]) : null,
      el("h2", {}, name.replace("Zwischenmahlzeit", "Snack")), // Kopf soll einzeilig bleiben
      el("span", { class: "meal-kcal" }, planned.length && !eaten.length
        ? `${round(sumOf(planned, "kcal"))} geplant`
        : `${round(sumOf(eaten, "kcal"))}${goal ? ` / ${round(goal.kcal)}` : ""} kcal`),
      meal === current ? el("span", { class: "now" }, "JETZT") : null,
      done ? el("span", { class: "meal-done", role: "img", "aria-label": "erfasst" }, "✓") : null);
    const card = el("details", { class: meal === current ? "card meal current" : "card meal" }, summary,
      goal || eaten.length ? el("div", { class: "goals" }, ...goals) : null,
      planned.length ? el("p", { class: "hint" }, `Geplant: ${round(sumOf(planned, "kcal"))} kcal · ${macroText({
        protein_g: sumOf(planned, "protein_g"), carbs_g: sumOf(planned, "carbs_g"), fat_g: sumOf(planned, "fat_g") })}`) : null,
      items.length ? el("ul", { class: "list" }, ...items) : null,
      planned.length && !future
        ? el("button", { type: "button", class: "highlight take", onclick: () => consumePlanned(meal) }, "Geplantes übernehmen") : null,
      el("div", { class: "meal-actions" }, ...buttons));
    card.open = mealOpen(meal, { done, current, time: times[meal] });
    // Klick kommt vor dem Umschalten
    summary.addEventListener("click", () => { state.openMeals[`${state.date}:${meal}`] = !card.open; });
    return card;
  });
  $("meals").replaceChildren(...sections);
}

async function consumePlanned(meal = null) {
  const body = { date: state.date, ...(meal ? { meal } : {}) };
  const { ok, data } = await api("POST", "/api/food-log/consume", body);
  if (!ok) {
    $("summary-msg").textContent = data.error;
    return;
  }
  await loadDay();
}

// ---------------------------------------------------------------- Schaetzen (Platzhalter)

// Faktoren auf das Mahlzeit-Soll wie in backend/engine/meal_estimate.py (hier nur fuer die kcal-Vorschau)
const ESTIMATE_LEVELS = [["leicht", "Leicht", 0.7], ["normal", "Normal", 1], ["ueppig", "Üppig", 1.5], ["festessen", "Festessen", 2]];
const ESTIMATE_MEALS = ["fruehstueck", "mittag", "abend"];

const canEstimate = (meal, goal) => Boolean(state.plan && state.plan.timeline && goal && ESTIMATE_MEALS.includes(meal));

function openEstimate(meal) {
  state.openMeals[`${state.date}:${meal}`] = true;
  state.meal = meal;
  $("estimate-title").textContent = `${mealName(meal)} schätzen`;
  $("estimate-day").checked = false;
  $("estimate-msg").textContent = "";
  renderEstimateLevels();
  openDialog("estimate-dialog");
}

// kcal, die die Stufe erzeugt: eine Mahlzeit, oder alle Mahlzeiten ohne erfasste Eintraege
function estimateBase() {
  // wie im Backend: im Mittag/Abendessen eingerechnete Slots (Snack, Post) zaehlen zur Wirtsmahlzeit
  const real = (meal) => state.day.meals[meal].some((e) => !e.estimate_level);
  const slots = state.plan.timeline.filter((s) => s.kind === "meal");
  const logged = (s) => real(s.slot)
    || (s.slot === "mittag" && !slots.some((o) => o.slot === "snack") && real("snack"))
    || (s.label.includes("Post") && real("post"));
  if (!$("estimate-day").checked) return mealTargets()[state.meal].kcal;
  return sumOf(slots.filter((s) => !logged(s)), "kcal");
}

function renderEstimateLevels() {
  const base = estimateBase();
  $("estimate-levels").replaceChildren(...ESTIMATE_LEVELS.map(([level, label, factor]) => el("button", {
    type: "button", class: "estimate-level", onclick: () => submitEstimate(level),
  }, el("span", {}, `${label} (${round(factor * 100)} %)`), el("span", {}, `${round(base * factor)} kcal`))));
}

async function submitEstimate(level) {
  const body = { date: state.date, level, ...($("estimate-day").checked ? {} : { meal: state.meal }) };
  const buttons = [...$("estimate-levels").children];
  buttons.forEach((button) => { button.disabled = true; }); // Doppeltipp darf nicht doppelt buchen
  const { ok, data } = await api("POST", "/api/food-log/estimate", body);
  buttons.forEach((button) => { button.disabled = false; });
  if (!ok || !data.entries.length) {
    $("estimate-msg").textContent = ok ? "Alle Mahlzeiten sind bereits erfasst oder geplant." : data.error;
    return;
  }
  closeDialog("estimate-dialog");
  await loadDay();
}

// ---------------------------------------------------------------- Suche

let searchTimer = null;
let searchSeq = 0;
let mineOnly = false; // "Meine": nur eigene Lebensmittel (editier-/loeschbar)

function openSearch(meal, planned = false) {
  state.openMeals[`${state.date}:${meal}`] = true;
  state.meal = meal;
  state.planned = planned;
  const goal = mealTargets()[meal];
  const open = goal && goal.kcal ? goal.kcal - sumOf(eatenOf(meal), "kcal") : 0;
  $("search-kicker").textContent = [mealName(meal), open > 0 ? `${round(open)} kcal offen` : null].filter(Boolean).join(" · ");
  $("search-title").textContent = planned ? "Planen" : "Hinzufügen";
  $("search-input").value = "";
  $("ean-form").reset();
  mineOnly = false;
  $("open-mine").classList.remove("primary");
  openDialog("search-dialog");
  startScan();
  runSearch("");
}

// "1 Tipp = wie letztes Mal"
async function addAsLastTime(food) {
  const { ok, data } = await api("POST", "/api/food-log", {
    date: state.date, meal: state.meal, food_id: food.id, grams: food.last_grams, status: state.planned ? "planned" : "eaten",
  });
  if (!ok) {
    $("search-hint").textContent = data.error;
    return;
  }
  closeDialog("search-dialog");
  await loadDay();
}

async function runSearch(query) {
  const seq = ++searchSeq;
  const { ok, data } = await api("GET", `/api/foods?q=${encodeURIComponent(query)}&limit=30${mineOnly ? "&custom=1" : ""}`);
  if (seq !== searchSeq || !ok) return;
  const recent = !query && !mineOnly;
  $("search-hint").textContent = mineOnly ? "Meine Lebensmittel"
    : query ? "" : data.length ? "Zuletzt · + = wie letztes Mal" : "Tippe, um zu suchen";
  const items = data.map((food) => {
    const last = recent && food.last_grams;
    const sub = last
      ? `${round(food.last_grams)} g · ${round(food.kcal_100g * food.last_grams / 100)} kcal`
      : food.portion_label ? `1 ${food.portion_label} = ${round(food.portion_g)} g` : "";
    return el("li", { onclick: () => openAmount(food) },
      el("span", { class: "name" }, food.name, el("span", { class: "sub" }, sub)),
      last ? null : el("span", { class: "kcal" }, `${round(food.kcal_100g)} kcal/100 g`),
      ...(last ? [el("button", {
        type: "button", class: "add-last", "aria-label": `${food.name}, ${round(food.last_grams)} g hinzufügen`,
        onclick: (event) => { event.stopPropagation(); addAsLastTime(food); },
      }, "+")] : []),
      ...(!recent && food.source === "custom" ? [
        el("button", {
          class: "icon-btn", "aria-label": "Lebensmittel bearbeiten",
          onclick: (event) => { event.stopPropagation(); openCustom({ food }); },
        }, "✎"),
        el("button", {
          class: "icon-btn", "aria-label": "Lebensmittel löschen",
          onclick: (event) => { event.stopPropagation(); deleteFood(food); },
        }, "🗑"),
      ] : []));
  });
  if (query && !items.length) items.push(el("li", { class: "empty" }, "Nichts gefunden – „Neu“ anlegen?"));
  if (mineOnly && !items.length) items.push(el("li", { class: "empty" }, "Noch keine eigenen Lebensmittel"));
  $("search-results").replaceChildren(...items);
}

// ---------------------------------------------------------------- Menge

function openAmount(food, entry = null) {
  stopScan();
  state.amount = { food, entry };
  $("amount-title").textContent = food.name;
  $("amount-per100").textContent =
    `pro 100 g: ${round(food.kcal_100g)} kcal · P ${food.protein_100g} · KH ${food.carbs_100g} · F ${food.fat_100g}`;
  $("amount-save").textContent = entry ? "Speichern" : state.planned ? "Planen" : "Hinzufügen";
  $("amount-delete").hidden = !entry;
  $("amount-consume").hidden = !(entry && entry.status === "planned" && state.date <= today());
  $("amount-msg").textContent = "";
  $("portion-details").open = false;
  $("portion-name").value = food.portion_label || "";
  $("portion-grams").value = food.portion_g || "";
  const grams = entry ? entry.grams : food.portion_g || 100;
  setGrams(grams);
  renderPortionRow();
  openDialog("amount-dialog");
  $(food.portion_g ? "amount-count" : "amount-grams").focus();
}

function renderPortionRow() {
  const { food } = state.amount;
  $("portion-row").hidden = !food.portion_g;
  $("portion-label").textContent = food.portion_g ? `× ${food.portion_label} (${round(food.portion_g)} g)` : "";
}

function setGrams(grams) {
  const { food } = state.amount;
  $("amount-grams").value = round(grams * 10) / 10;
  if (food.portion_g) $("amount-count").value = round((grams / food.portion_g) * 100) / 100;
  updatePreview();
}

function updatePreview() {
  const { food } = state.amount;
  const factor = (Number($("amount-grams").value) || 0) / 100;
  $("amount-preview").textContent =
    `${round(food.kcal_100g * factor)} kcal · P ${round(food.protein_100g * factor)} g · ` +
    `KH ${round(food.carbs_100g * factor)} g · F ${round(food.fat_100g * factor)} g`;
}

async function saveAmount() {
  const { food, entry } = state.amount;
  const grams = Number($("amount-grams").value);
  const { ok, data } = entry
    ? await api("PATCH", `/api/food-log/${entry.id}`, { grams })
    : await api("POST", "/api/food-log", {
      date: state.date, meal: state.meal, food_id: food.id, grams, status: state.planned ? "planned" : "eaten",
    });
  if (!ok) {
    $("amount-msg").textContent = data.error;
    return;
  }
  closeDialog("amount-dialog");
  closeDialog("search-dialog");
  await loadDay();
}

async function deleteEntry(entry) {
  const { ok, data } = await api("DELETE", `/api/food-log/${entry.id}`);
  if (!ok) {
    $("amount-msg").textContent = data.error;
    return false;
  }
  await loadDay();
  return true;
}

async function savePortion() {
  const { food } = state.amount;
  const body = { portion_label: $("portion-name").value.trim() || null, portion_g: Number($("portion-grams").value) || null };
  const { ok, data } = await api("PATCH", `/api/foods/${food.id}`, body);
  if (!ok) {
    $("amount-msg").textContent = data.error;
    return;
  }
  Object.assign(food, data);
  $("portion-details").open = false;
  renderPortionRow();
  setGrams(Number($("amount-grams").value) || 0);
}

async function consumeEntry(entry) {
  const { ok, data } = await api("POST", `/api/food-log/${entry.id}/consume`);
  if (!ok) return data.error;
  await loadDay();
  return null;
}

async function openEntry(entry) {
  if (entry.food_id === null) {
    // Schnelleintraege haben keine Menge: nur uebernehmen (geplant) oder loeschen
    if (entry.status === "planned" && state.date <= today()
        && confirm(`„${entry.label}“ (${round(entry.kcal)} kcal) als gegessen übernehmen?`)) {
      await consumeEntry(entry);
    } else if (confirm(`„${entry.label}“ (${round(entry.kcal)} kcal) löschen?`)) {
      await deleteEntry(entry);
    }
    return;
  }
  state.meal = entry.meal;
  state.planned = entry.status === "planned";
  const { ok, data } = await api("GET", `/api/foods/${entry.food_id}`);
  if (!ok) {
    if (confirm(`„${entry.label}“ löschen?`)) await deleteEntry(entry);
    return;
  }
  openAmount(data, entry);
}

// ---------------------------------------------------------------- Schnelleintrag / eigenes Lebensmittel

function openQuick() {
  stopScan();
  $("quick-form").reset();
  $("quick-msg").textContent = "";
  openDialog("quick-dialog");
}

async function submitQuick(event) {
  event.preventDefault();
  const form = Object.fromEntries(new FormData(event.target));
  const body = { date: state.date, meal: state.meal, label: form.label, status: state.planned ? "planned" : "eaten" };
  for (const key of ["kcal", "protein_g", "carbs_g", "fat_g"]) body[key] = Number(form[key]);
  const { ok, data } = await api("POST", "/api/food-log", body);
  if (!ok) {
    $("quick-msg").textContent = data.error;
    return;
  }
  closeDialog("quick-dialog");
  closeDialog("search-dialog");
  await loadDay();
}

let editingFood = null; // gesetzt: Dialog bearbeitet dieses eigene Lebensmittel statt ein neues anzulegen

function openCustom(prefill = {}) {
  stopScan();
  const form = $("custom-form");
  form.reset();
  editingFood = prefill.food || null;
  $("custom-title").textContent = editingFood ? "Lebensmittel bearbeiten" : "Eigenes Lebensmittel";
  form.elements.name.value = editingFood ? editingFood.name : prefill.name || $("search-input").value;
  form.elements.barcode.value = prefill.barcode || "";
  if (editingFood) {
    for (const key of ["kcal_100g", "protein_100g", "carbs_100g", "fat_100g", "portion_label", "portion_g"]) {
      form.elements[key].value = editingFood[key] ?? "";
    }
  }
  $("custom-msg").textContent = prefill.message || "";
  openDialog("custom-dialog");
}

async function deleteFood(food) {
  if (!confirm(`„${food.name}“ löschen? Erfasste Einträge bleiben, das Lebensmittel verschwindet aus Vorlagen.`)) return;
  const { ok, data } = await api("DELETE", `/api/foods/${food.id}`);
  if (!ok) {
    $("search-hint").textContent = data.error;
    return;
  }
  await runSearch($("search-input").value.trim());
  await loadDay();
}

async function submitCustom(event) {
  event.preventDefault();
  const form = Object.fromEntries(new FormData(event.target));
  const body = { name: form.name };
  for (const key of ["kcal_100g", "protein_100g", "carbs_100g", "fat_100g"]) body[key] = Number(form[key]);
  if (form.portion_label || form.portion_g) {
    body.portion_label = form.portion_label;
    body.portion_g = Number(form.portion_g) || null;
  }
  if (form.barcode) body.barcode = form.barcode;
  if (editingFood) {
    body.portion_label = form.portion_label || null;
    body.portion_g = Number(form.portion_g) || null;
  }
  const { ok, data } = editingFood
    ? await api("PATCH", `/api/foods/${editingFood.id}`, body)
    : await api("POST", "/api/foods", body);
  if (!ok) {
    $("custom-msg").textContent = data.error;
    return;
  }
  closeDialog("custom-dialog");
  if (editingFood) {
    editingFood = null;
    await runSearch($("search-input").value.trim());
    await loadDay();
    return;
  }
  openAmount(data);
}

// ---------------------------------------------------------------- Vorlagen

async function openTemplates(meal) {
  state.meal = meal;
  state.planned = state.date > today(); // Zukunft: immer geplant; heute: per Haken
  $("template-title").textContent = `Vorlagen – ${MEAL_NAMES[meal]}${state.planned ? " (planen)" : ""}`;
  $("template-planned-label").hidden = state.date !== today();
  $("template-planned").checked = false;
  $("template-form").reset();
  $("template-msg").textContent = "";
  $("template-form").hidden = !state.day.meals[meal].some((e) => e.food_id !== null);
  openDialog("template-dialog");
  await renderTemplates();
}

async function renderTemplates() {
  const { ok, data } = await api("GET", "/api/meal-templates");
  if (!ok) return;
  const items = data.map((template) =>
    el("li", { onclick: () => applyTemplate(template) },
      el("span", { class: "name" }, template.name,
        el("span", { class: "sub" }, template.items.map((i) => i.name).join(", "))),
      el("span", { class: "kcal" }, `${round(template.kcal)} kcal`),
      el("button", {
        class: "icon-btn", "aria-label": "Vorlage bearbeiten",
        onclick: (event) => { event.stopPropagation(); openTemplateEdit(template); },
      }, "✎"),
      el("button", {
        class: "icon-btn", "aria-label": "Vorlage löschen",
        onclick: (event) => { event.stopPropagation(); deleteTemplate(template); },
      }, "🗑")));
  if (!items.length) items.push(el("li", { class: "empty" }, "Noch keine Vorlagen"));
  $("template-list").replaceChildren(...items);
}

async function applyTemplate(template) {
  const { ok, data } = await api("POST", `/api/meal-templates/${template.id}/apply`, {
    date: state.date, meal: state.meal, status: state.planned || $("template-planned").checked ? "planned" : "eaten",
  });
  if (!ok) {
    $("template-msg").textContent = data.error;
    return;
  }
  closeDialog("template-dialog");
  await loadDay();
}

async function deleteTemplate(template) {
  if (!confirm(`Vorlage „${template.name}“ löschen?`)) return;
  await api("DELETE", `/api/meal-templates/${template.id}`);
  await renderTemplates();
}

let editingTemplate = null;

function openTemplateEdit(template) {
  editingTemplate = { id: template.id, items: template.items.map((i) => ({ ...i })) };
  $("template-edit-form").elements.name.value = template.name;
  $("template-edit-msg").textContent = "";
  renderTemplateEditItems();
  openDialog("template-edit-dialog");
}

function renderTemplateEditItems() {
  const rows = editingTemplate.items.map((item, index) =>
    el("li", {},
      el("span", { class: "name" }, item.name),
      el("input", {
        type: "number", min: "1", step: "any", inputmode: "decimal", value: item.grams, "aria-label": `Gramm ${item.name}`,
        style: "width:5.5rem", oninput: (event) => { item.grams = Number(event.target.value); },
      }),
      el("span", { class: "sub" }, "g"),
      el("button", {
        type: "button", class: "icon-btn", "aria-label": "Lebensmittel entfernen",
        onclick: () => { editingTemplate.items.splice(index, 1); renderTemplateEditItems(); },
      }, "🗑")));
  $("template-edit-items").replaceChildren(...rows);
}

async function submitTemplateEdit(event) {
  event.preventDefault();
  const body = {
    name: new FormData(event.target).get("name"),
    items: editingTemplate.items.map((i) => ({ food_id: i.food_id, grams: i.grams })),
  };
  const { ok, data } = await api("PUT", `/api/meal-templates/${editingTemplate.id}`, body);
  if (!ok) {
    $("template-edit-msg").textContent = data.error;
    return;
  }
  closeDialog("template-edit-dialog");
  await renderTemplates();
}

async function submitTemplate(event) {
  event.preventDefault();
  const name = new FormData(event.target).get("name");
  const { ok, data } = await api("POST", "/api/meal-templates", { name, meal: state.meal, from_date: state.date });
  if (!ok) {
    $("template-msg").textContent = data.error;
    return;
  }
  event.target.reset();
  await renderTemplates();
}

// ---------------------------------------------------------------- Barcode

function loadZxing() {
  if (window.ZXingBrowser) return Promise.resolve();
  return new Promise((resolve, reject) => {
    const script = el("script", { src: ZXING_URL });
    script.onload = resolve;
    script.onerror = () => reject(new Error("Scanner konnte nicht geladen werden"));
    document.head.append(script);
  });
}

// Kamera in der Hinzufuegen-Ansicht; Starts laufen nacheinander, damit nie zwei Streams offen sind
function startScan() {
  stopScan();
  const run = scanRun;
  scanQueue = scanQueue.then(() => runScan(run));
}

function showCamera(on) {
  $("cam").hidden = !on;
  $("open-scan").hidden = on;
}

async function runScan(run) {
  const stale = () => run !== scanRun || !$("search-dialog").open;
  if (stale()) return;
  $("scan-msg").textContent = "";
  if (!window.isSecureContext || !navigator.mediaDevices) {
    $("scan-msg").textContent = "Kamera nur über HTTPS verfügbar.";
    $("cam").hidden = true;
    $("open-scan").hidden = true;
    return;
  }
  showCamera(true);
  let controls = null;
  try {
    // Android/Chrome (Samsung): nativer Detector ist deutlich robuster als ZXing-JS.
    if ("BarcodeDetector" in window) {
      try {
        controls = await startNativeScan();
      } catch (error) { /* schwarzes Bild o.ae.: weiter mit ZXing */ }
    }
    if (!controls) controls = await startZxingScan();
  } catch (error) {
    if (stale()) return;
    showCamera(false);
    $("scan-msg").textContent = `Kamera nicht verfügbar (${error.message}).`;
    return;
  }
  if (stale()) {
    controls.stop();
    return;
  }
  state.scanControls = controls;
  const track = cameraTrack();
  $("cam-torch").hidden = !(track && track.getCapabilities && track.getCapabilities().torch);
}

async function startZxingScan() {
  await loadZxing();
  // Nur Produkt-Barcodes, gruendlich suchen. DecodeHintType exportiert das UMD-Bundle nicht:
  // 2 = POSSIBLE_FORMATS, 3 = TRY_HARDER.
  const { EAN_13, EAN_8, UPC_A, UPC_E } = ZXingBrowser.BarcodeFormat;
  const hints = new Map([[2, [EAN_13, EAN_8, UPC_A, UPC_E]], [3, true]]);
  // Standard waeren 500 ms Pause zwischen zwei Versuchen
  const reader = new ZXingBrowser.BrowserMultiFormatReader(hints, { delayBetweenScanAttempts: 100 });
  // Hohe Aufloesung: iPhones stellen erst ab ~20 cm scharf, bei 640x480 (Safari-Default)
  // sind die Striche aus dieser Distanz zu wenige Pixel breit.
  return reader.decodeFromConstraints(
    { video: { facingMode: "environment", width: { ideal: 1920 }, height: { ideal: 1080 } } },
    $("scan-video"),
    (result) => {
      if (result) onBarcode(result.getText());
    });
}

function onBarcode(ean) {
  if (!state.scanControls) return; // schon gestoppt
  stopScan();
  lookupBarcode(ean);
}

const cameraTrack = () => $("scan-video").srcObject?.getVideoTracks()[0] || null;

async function toggleTorch() {
  const track = cameraTrack();
  if (!track) return;
  const on = $("cam-torch").getAttribute("aria-pressed") !== "true";
  try {
    await track.applyConstraints({ advanced: [{ torch: on }] });
    $("cam-torch").setAttribute("aria-pressed", String(on));
  } catch (error) {
    $("scan-msg").textContent = `Licht nicht verfügbar (${error.message}).`;
  }
}

async function startNativeScan() {
  const detector = new BarcodeDetector({ formats: ["ean_13", "ean_8", "upc_a", "upc_e"] });
  const video = $("scan-video");
  const stream = await navigator.mediaDevices.getUserMedia({
    video: { facingMode: { ideal: "environment" }, width: { ideal: 1920 }, height: { ideal: 1080 } },
  });
  const stopStream = () => stream.getTracks().forEach((t) => t.stop());
  video.srcObject = stream;
  try {
    await video.play();
    // Samsung liefert ohne Zusatz oft festen Fokus; Dauerfokus erst nach dem Start nachziehen (davor
    // blieb das Bild auf manchen Geraeten schwarz), falls unterstuetzt.
    const track = stream.getVideoTracks()[0];
    const caps = track.getCapabilities ? track.getCapabilities() : {};
    if (caps.focusMode && caps.focusMode.includes("continuous")) {
      await track.applyConstraints({ advanced: [{ focusMode: "continuous" }] }).catch(() => {});
    }
    // Kamerabild muss laufen, sonst auf ZXing ausweichen
    const before = video.currentTime;
    await new Promise((resolve) => setTimeout(resolve, 1500));
    if (video.videoWidth === 0 || video.currentTime === before) throw new Error("Kein Kamerabild");
  } catch (error) {
    stopStream();
    video.srcObject = null;
    throw error;
  }
  let active = true;
  const tick = async () => {
    if (!active) return;
    try {
      const codes = await detector.detect(video);
      if (codes.length) onBarcode(codes[0].rawValue);
    } catch (error) {
      // Frame noch nicht bereit: naechster Versuch
    }
    if (active) setTimeout(tick, 100);
  };
  tick();
  return {
    stop() {
      active = false;
      stopStream();
      video.srcObject = null;
    },
  };
}

function stopScan() {
  scanRun += 1;
  if (state.scanControls) state.scanControls.stop();
  state.scanControls = null;
  $("cam-torch").setAttribute("aria-pressed", "false");
  $("cam-torch").hidden = true;
  showCamera(false);
}

async function lookupBarcode(ean) {
  $("scan-msg").textContent = "Suche…";
  const { ok, status, data } = await api("GET", `/api/foods/barcode/${encodeURIComponent(ean)}`);
  $("scan-msg").textContent = "";
  if (ok) {
    openAmount(data);
    return;
  }
  if (status === 404) {
    openCustom({
      name: data.name || "",
      barcode: ean,
      message: data.name ? "Nährwerte fehlen bei Open Food Facts – bitte von der Packung abtippen." : "Barcode unbekannt – bitte erfassen.",
    });
    return;
  }
  $("scan-msg").textContent = data.error || "Fehler bei der Suche";
}

// ---------------------------------------------------------------- Events

function bindEvents() {
  $("prev-day").addEventListener("click", () => shiftView(-1));
  $("next-day").addEventListener("click", () => shiftView(1));
  $("today-btn").addEventListener("click", () => selectDay(today()));
  $("open-day").addEventListener("click", () => {
    location.hash = "tag";
    document.querySelector("main").scrollTop = 0;
    window.scrollTo(0, 0);
  });
  window.addEventListener("hashchange", () => { state.view = viewFromHash(); loadDay(); });

  // Tippen braucht Platz: Kamera aus, sobald das Suchfeld aktiv ist
  $("search-input").addEventListener("focus", stopScan);
  $("search-input").addEventListener("input", (event) => {
    clearTimeout(searchTimer);
    searchTimer = setTimeout(() => runSearch(event.target.value.trim()), 200);
  });
  $("open-scan").addEventListener("click", startScan);
  $("cam-torch").addEventListener("click", toggleTorch);
  $("open-quick").addEventListener("click", openQuick);
  $("estimate-day").addEventListener("change", renderEstimateLevels);
  $("open-custom").addEventListener("click", () => openCustom());
  $("open-mine").addEventListener("click", () => {
    mineOnly = !mineOnly;
    $("open-mine").classList.toggle("primary", mineOnly);
    runSearch($("search-input").value.trim());
  });

  $("amount-count").addEventListener("input", (event) => {
    const { food } = state.amount;
    $("amount-grams").value = round((Number(event.target.value) || 0) * food.portion_g * 10) / 10;
    updatePreview();
  });
  $("amount-grams").addEventListener("input", () => setGramsFromInput());
  $("amount-save").addEventListener("click", saveAmount);
  $("amount-consume").addEventListener("click", async () => {
    const { entry } = state.amount;
    const grams = Number($("amount-grams").value);
    if (grams !== entry.grams) {
      const saved = await api("PATCH", `/api/food-log/${entry.id}`, { grams });
      if (!saved.ok) {
        $("amount-msg").textContent = saved.data.error;
        return;
      }
    }
    const error = await consumeEntry(entry);
    if (error) $("amount-msg").textContent = error;
    else closeDialog("amount-dialog");
  });
  $("amount-delete").addEventListener("click", async () => {
    if (await deleteEntry(state.amount.entry)) closeDialog("amount-dialog");
  });
  $("portion-save").addEventListener("click", savePortion);

  $("quick-form").addEventListener("submit", submitQuick);
  $("custom-form").addEventListener("submit", submitCustom);
  $("template-form").addEventListener("submit", submitTemplate);
  $("template-edit-form").addEventListener("submit", submitTemplateEdit);
  $("ean-form").addEventListener("submit", (event) => {
    event.preventDefault();
    stopScan();
    lookupBarcode(new FormData(event.target).get("ean"));
  });
  $("search-dialog").addEventListener("close", stopScan);
  // App im Hintergrund: Kamera freigeben
  document.addEventListener("visibilitychange", () => { if (document.hidden) stopScan(); });

  for (const button of document.querySelectorAll("[data-close]")) {
    button.addEventListener("click", () => { button.closest("dialog").close(); resetZoom(); });
  }
}

function setGramsFromInput() {
  const { food } = state.amount;
  const grams = Number($("amount-grams").value) || 0;
  if (food.portion_g) $("amount-count").value = round((grams / food.portion_g) * 100) / 100;
  updatePreview();
}

state.view = viewFromHash();
bindEvents();
loadDay().then(() => {
  // Einsprung von der Heute-Seite: ?add=<mahlzeit> oeffnet direkt die Suche
  const meal = new URLSearchParams(location.search).get("add");
  if (meal in MEAL_NAMES) openSearch(meal);
});
