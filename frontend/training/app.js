"use strict";

const $ = (id) => document.getElementById(id);

const PHASE_NAMES = {
  phase0_wiedereinstieg: "Wiedereinstieg",
  base: "Base",
  build1: "Build 1",
  build2: "Build 2",
  peak_taper: "Peak/Taper",
  passsaison: "Passsaison",
};
const STATUS_NAMES = { planned: "geplant", done: "erledigt", modified: "angepasst", skipped: "abgesagt" };
const STATUS_ICONS = { planned: "", done: "✓", modified: "✎", skipped: "✗" };
const EVENT_PHASE_NAMES = { taper: "Taper", load: "Carb-Loading", event: "Eventtag", recovery: "Recovery" };

const state = {
  date: localIso(new Date()),
  day: null,
  week: null,
  month: null, // /api/calendar/month, nur in der Monatsansicht
  view: "tag", // tag | woche | monat
  events: [], // kommende Events
  swapMode: false,
  swapFirst: null, // im Tauschmodus der zuerst angetippte Tag
  focus: 0, // Fokus-Modus: Index der Uebung
};

// Uebungsname -> {img | srcs, video}; die API ergaenzt die NEOLYMP-Bilder (nur auf dem Server), faellt die
// API aus, gibt es die Skizzen aus dem Repo, fehlt auch die Datei, gibt es einfach keine Skizzen
const ILLUSTRATIONS = fetch("../api/exercises/illustrations")
  .then((response) => (response.ok ? response : fetch("img/exercises/index.json")))
  .then((response) => (response.ok ? response.json() : {}))
  .catch(() => ({}));

async function api(method, path, body) {
  const options = { method, headers: {} };
  if (body !== undefined) {
    options.headers["Content-Type"] = "application/json";
    options.body = JSON.stringify(body);
  }
  // relativ zur App-Wurzel aufloesen (Seite liegt unter <praefix>/training/)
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
    else if (key === "class") node.className = value;
    else node.setAttribute(key, value);
  }
  for (const child of children) if (child !== null && child !== undefined && child !== false) node.append(child);
  return node;
}

const round = (value) => Math.round(Number(value));
const today = () => localIso(new Date());

function fmtMinutes(minutes) {
  const m = round(minutes);
  return m >= 60 ? `${Math.floor(m / 60)}:${String(m % 60).padStart(2, "0")} h` : `${m} min`;
}

function fmtDate(iso, options = { weekday: "short", day: "numeric", month: "short" }) {
  return new Date(`${iso}T12:00:00`).toLocaleDateString("de-CH", options);
}

function range(low, high, unit) {
  if (low === null || low === undefined) return "–";
  return low === high || high === null ? `${low}${unit}` : `${low}–${high}${unit}`;
}

function openDialog(id) {
  const dialog = $(id);
  if (!dialog.open) dialog.showModal();
}

// ---------------------------------------------------------------- Laden

async function load() {
  const [day, week, month] = await Promise.all([
    api("GET", `/api/calendar/day/${state.date}`),
    api("GET", `/api/calendar/week/${state.date}`),
    state.view === "monat" ? api("GET", `/api/calendar/month/${state.date.slice(0, 7)}`) : null,
  ]);
  if (!day.ok || !week.ok) {
    if (isMissingProfile(week)) return showProfileOnboarding(document.querySelector("main"), "../profil/");
    $("page-msg").textContent = day.data.error || week.data.error || "Laden fehlgeschlagen";
    return;
  }
  $("page-msg").textContent = "";
  state.illustrations = await ILLUSTRATIONS;
  const sets = await api("GET", `/api/exercises/sets/${state.date}`);
  state.sets = sets.ok ? sets.data : {};
  state.day = day.data;
  state.week = week.data;
  state.tests = week.data.next_tests;
  state.month = month && month.ok ? month.data : null;
  loadReviewBanner();
  const events = await api("GET", "/api/events");
  state.events = events.ok ? events.data : [];
  render();
}

function render() {
  renderHead();
  applyView();
  renderStrip();
  renderDay();
  renderBar();
  if ($("focus-dialog").open) renderFocus();
  renderWeek();
  renderMonth();
  renderEvents();
}

// ---------------------------------------------------------------- Ansichten (Tag/Woche/Monat)

const VIEWS = ["tag", "woche", "monat"];

function viewFromHash() {
  const hash = location.hash.slice(1);
  if (VIEWS.includes(hash)) return hash;
  return window.matchMedia("(min-width: 900px)").matches ? "monat" : "tag";
}

function isoWeek(iso) {
  const date = new Date(`${iso}T12:00:00`);
  date.setDate(date.getDate() + 3 - ((date.getDay() + 6) % 7)); // Donnerstag der Woche
  const firstThursday = new Date(date.getFullYear(), 0, 4);
  return 1 + Math.round(((date - firstThursday) / 86400000 - 3 + ((firstThursday.getDay() + 6) % 7)) / 7);
}

function viewLabel() {
  if (state.view === "monat") {
    return new Date(`${state.date}T12:00:00`).toLocaleDateString("de-CH", { month: "long", year: "numeric" });
  }
  if (state.view === "woche") {
    const days = state.week ? state.week.days : null;
    const range = days ? `${fmtDate(days[0].date, { day: "numeric", month: "short" })}–${fmtDate(days[6].date, { day: "numeric", month: "short" })}` : "";
    return `KW ${isoWeek(state.date)}${range ? ` · ${range}` : ""}`;
  }
  const { day } = state;
  const phase = day && day.started
    ? `${PHASE_NAMES[day.phase.phase_id] || day.phase.phase_id} · Woche ${day.phase.week_in_phase}` : null;
  const date = fmtDate(state.date, { day: "numeric", month: "short" }); // Wochentag zeigt die Wochenleiste
  return [state.date === today() ? (phase ? null : `Heute, ${date}`) : date, phase].filter(Boolean).join(" · ");
}

function renderHead() {
  $("date-label").replaceChildren(viewLabel(), ...(state.view === "tag" && state.day.started ? [" ", infoLink("phasen")] : []));
}

function renderStrip() {
  const days = state.week.days.map((d) => ({
    ...d, status: d.status === "planned" && d.started && hasImportedTraining(d) ? "done" : d.status,
  }));
  $("strip").replaceChildren(weekStrip(days, { selected: state.date, today: today(), onSelect: selectDay }));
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
  return load();
}

// Zustand eines Tages fuer Kalenderzelle und Wochenliste: gemacht / abweichend / geplant / nicht erfasst / abgesagt
function dayState(d) {
  if (!d.started || (!d.cycling && !d.strength && !hasImportedTraining(d) && d.status === "planned")) {
    return { cls: d.started ? "rest" : "", icon: "" };
  }
  if (d.status === "skipped") return { cls: "skipped", icon: STATUS_ICONS.skipped };
  if (d.status === "modified") return { cls: "modified", icon: STATUS_ICONS.modified };
  if (d.status === "done" || hasImportedTraining(d)) return { cls: "done", icon: STATUS_ICONS.done };
  return d.date < today() ? { cls: "open", icon: "…" } : { cls: "planned", icon: "" };
}

// Test-Termine (FTP-Retest-Slot, Kraft-Benchmark) eines Tages: [kurz, lang]
function testMarks(iso) {
  const tests = state.tests;
  const marks = [];
  if (tests && tests.ftp.date === iso) marks.push(["🧪 FTP", "🧪 FTP-Test"]);
  if (tests && tests.benchmark.date === iso) marks.push(["📋 BM", "📋 Kraft-Benchmark"]);
  return marks;
}

function cellText(d) {
  const parts = [];
  if (d.event) parts.push(`🏁 ${d.event.label}`);
  if (d.cycling) parts.push(`🚴 ${round(d.cycling.minutes)}'`);
  if (d.strength) parts.push(`💪 ${d.strength.session_id}`);
  for (const [short] of testMarks(d.date)) parts.push(short);
  return parts;
}

// "Nächste Tests" über der Wochenliste: Termin, Abstand in Tagen und letzter Test
function renderTests() {
  const tests = state.tests;
  const dayLabel = (iso) => fmtDate(iso, { weekday: "short", day: "numeric", month: "numeric" });
  const inDays = (iso) => {
    const n = Math.round((new Date(iso) - new Date(today())) / 86400000);
    return n === 0 ? "heute" : n === 1 ? "morgen" : n > 0 ? `in ${n} Tagen` : `seit ${-n} Tagen`;
  };
  const lines = [];
  if (tests) {
    const last = (v) => (v ? ` · letzter Test ${fmtDate(v, { day: "numeric", month: "numeric", year: "numeric" })}` : " · noch kein Test");
    lines.push(tests.ftp.date
      ? `🧪 Nächster FTP-Test: ${dayLabel(tests.ftp.date)} (${inDays(tests.ftp.date)})${last(tests.ftp.last_test)}`
      : "🧪 Kein FTP-Test in der Planung");
    if (tests.benchmark.date) {
      const overdue = tests.benchmark.due <= today();
      lines.push(`📋 Kraft-Benchmark ${overdue ? "fällig" : "ab " + dayLabel(tests.benchmark.due)}: ${dayLabel(tests.benchmark.date)} (${inDays(tests.benchmark.date)})${last(tests.benchmark.last_test)}`);
    }
  }
  $("tests-hint").replaceChildren(...lines.flatMap((text) => [text, el("br")]).slice(0, -1));
  $("tests-hint").hidden = !lines.length;
}

function renderMonth() {
  if (state.view !== "monat" || !state.month) return;
  const month = state.date.slice(0, 7);
  const head = ["Mo", "Di", "Mi", "Do", "Fr", "Sa", "So"].map((name) => el("div", { class: "dh" }, name));
  const cells = state.month.weeks.flatMap((week) => week.days).map((d) => {
    const ds = dayState(d);
    const classes = ["cell", ds.cls, d.date.startsWith(month) ? "" : "out", d.date === today() ? "today" : "",
      d.date === state.date ? "sel" : ""].join(" ");
    const parts = cellText(d);
    const title = [fmtDate(d.date, { weekday: "long", day: "numeric", month: "long" }), ...parts, ds.icon].filter(Boolean).join(" · ");
    return el("button", { class: classes, type: "button", title, "aria-label": title, onclick: () => selectDay(d.date) },
      el("span", { class: "num" }, String(Number(d.date.slice(8)))),
      // Symbole nebeneinander (umbrechen bei wenig Platz), Status-Haken eigene Zeile
      parts.length ? el("span", { class: "line parts" }, ...parts.map((text) => el("span", {}, text))) : null,
      ds.icon ? el("span", { class: "line" }, ds.icon) : null);
  });
  $("month-grid").replaceChildren(...head, ...cells);
}

async function selectDay(iso) {
  state.date = iso;
  await load();
}

async function loadReviewBanner() {
  const { ok, data } = await api("GET", "/api/review");
  const banner = $("review-banner");
  const count = ok ? data.findings.length : 0;
  banner.hidden = count === 0;
  if (!count) return;
  const urgent = data.findings.some((f) => f.severity === "alert");
  banner.className = urgent ? "card banner alert" : "card banner";
  banner.textContent = `${urgent ? "⚠ " : ""}${count} offene${count === 1 ? "r Hinweis" : " Hinweise"} im Check-in-Review →`;
}

// ---------------------------------------------------------------- Tag

function renderDay() {
  stopActiveTimer();
  const day = state.day;
  const cards = [phaseLine(day)].filter(Boolean);
  if (!day.started) {
    cards.push(el("section", { class: "card" }, el("p", { class: "hint" }, "Vor dem Programmstart ist nichts geplant.")));
    $("day").replaceChildren(...cards);
    return;
  }
  if (day.event) cards.push(eventCard(day.event));
  for (const warning of day.warnings) cards.push(el("p", { class: "warning" }, `⚠ ${warning.message}`));
  if (day.note) cards.push(el("p", { class: "hint" }, `Notiz: ${day.note}`));
  if (day.imported.length) cards.push(importedCard(day.imported));
  if (!day.cycling && !day.strength) {
    const running = day.sport === "running";
    cards.push(el("section", { class: "card" }, el("h2", {}, running ? "Kein Plan" : "Ruhetag"),
      el("p", { class: "card-sub" }, running ? "Lauf über „Angepasst“ erfassen oder per intervals.icu importieren." : "Nur Mobility.")));
  }
  if (day.cycling) cards.push(cyclingCard(day.cycling));
  if (day.strength) cards.push(strengthCard(day.strength));
  if (day.mobility.length) cards.push(mobilityCard(day.mobility));
  else if (day.cycling && day.strength) {
    cards.push(el("p", { class: "hint" }, "Mobility entfällt heute: Rad + Kraft, das Aufwärmen der Krafteinheit deckt sie ab."));
  }
  const comment = el("section", { class: "card day-comment" });
  mountDayComment(comment, { base: "../", date: state.date });
  cards.push(comment);
  $("day").replaceChildren(...cards);
}

function eventCard(event) {
  const phase = EVENT_PHASE_NAMES[event.phase] || event.phase;
  const upcoming = state.events.find((e) => e.name === event.name && e.event_date === event.event_date);
  return el("section", { class: "card banner" },
    el("h2", {}, `🏁 ${event.name} · ${event.label}`),
    el("p", { class: "card-sub" }, `${phase} · Priorität ${event.priority} · ${fmtDate(event.event_date)} `, infoLink("events")),
    upcoming ? el("button", { onclick: () => openEventPrep(upcoming) }, "Countdown anzeigen") : null);
}

// Besonderheiten des Tages; Phase und Woche stehen in der Kopfzeile
function phaseLine(day) {
  if (!day.started) return null;
  const badges = [
    day.phase.deload ? el("span", { class: "badge warn" }, "Erholungswoche") : null,
    hasImportedTraining(day)
      ? el("span", { class: "badge" }, "erledigt (Garmin)")
      : day.status !== "planned" ? el("span", { class: "badge muted" }, STATUS_NAMES[day.status]) : null,
  ].filter(Boolean);
  return badges.length ? el("div", { class: "phase-line" }, ...badges) : null;
}

// ⓘ-Link auf einen Abschnitt der Erklaer-Seite
const infoLink = (anchor) => el("a", { class: "info", href: `../hilfe/#${anchor}`, "aria-label": "Erklärung" }, "ⓘ");

const hasImportedTraining = (day) => day.imported.some((a) => a.is_ride || a.is_run || a.is_strength);

// Blendet die Aktivitaet nur in dieser App aus (intervals.icu/Garmin bleiben unveraendert)
async function removeImported(activity) {
  const label = activity.name || activity.type;
  if (!confirm(`„${label}“ aus der App entfernen? In intervals.icu/Garmin bleibt sie bestehen.`)) return;
  const { ok, data } = await api("DELETE", `/api/intervals/activities/${encodeURIComponent(activity.icu_id)}`);
  if (!ok) $("page-msg").textContent = data.error || "Entfernen fehlgeschlagen";
  else await load();
}

function importedCard(activities) {
  const items = activities.map((a) => {
    const facts = [
      a.minutes ? fmtMinutes(a.minutes) : null,
      a.kilojoules ? `${round(a.kilojoules)} kJ` : a.kcal ? `${round(a.kcal)} kcal` : null,
      a.weighted_watts ? `NP ${round(a.weighted_watts)} W` : a.avg_watts ? `Ø ${round(a.avg_watts)} W` : null,
      a.avg_hr ? `Ø ${round(a.avg_hr)} bpm` : null,
      a.training_load ? `Load ${round(a.training_load)}` : null,
    ].filter(Boolean).join(" · ");
    const remove = el("button", { type: "button", onclick: () => removeImported(a) }, "Entfernen");
    return el("li", {}, `${a.is_ride ? "🚴" : a.is_run ? "🏃" : a.is_strength ? "💪" : "•"} ${a.name || a.type}`,
      el("span", { class: "sub" }, facts), remove);
  });
  return el("section", { class: "card" },
    el("h2", {}, "⌚ Garmin-Ist"),
    el("p", { class: "card-sub" }, "Aus intervals.icu – zählt für Ernährung und Review vor der manuellen Rückmeldung."),
    el("ul", { class: "exercises" }, ...items));
}

function cyclingCard(cycling) {
  const rows = cycling.segments.map((s) => {
    const work = s.pct_ftp_high !== null && s.pct_ftp_high >= WORK_PCT;
    const watts = s.watts_low !== null;
    const sub = [watts ? range(s.pct_ftp_low, s.pct_ftp_high, " %") : null, s.cadence_rpm ? `${s.cadence_rpm} rpm` : null]
      .filter(Boolean).join(" · ");
    return el("li", { class: work ? "work" : "" },
      el("span", { class: "stripe" }),
      el("span", { class: "name" }, s.label, sub ? el("span", { class: "sub" }, sub) : null),
      el("span", { class: "minutes" }, fmtMinutes(s.minutes)),
      el("span", { class: "target" }, watts ? range(s.watts_low, s.watts_high, " W") : range(s.pct_ftp_low, s.pct_ftp_high, " % FTP")));
  });
  const facts = ["Rad", fmtMinutes(cycling.minutes), cycling.adjusted ? "angepasst" : null,
    cycling.indoor ? `indoor −25 % (Outdoor-Vorgabe ${fmtMinutes(cycling.outdoor_minutes)})` : null,
    cycling.ftp_watts ? `FTP ${cycling.ftp_watts} W` : null].filter(Boolean).join(" · ");
  return el("section", { class: "card" },
    el("p", { class: "card-kicker" }, `${facts} `, infoLink("zonentabelle")),
    el("h2", {}, cycling.title),
    cycling.message ? el("p", { class: "warning" }, cycling.message) : null,
    profileBars(cycling.segments),
    el("ul", { class: "intervals" }, ...rows),
    cycling.note ? el("p", { class: "hint" }, cycling.note) : null,
    cycling.zwift_hint ? el("p", { class: "hint" }, `Zwift: ${cycling.zwift_hint}`) : null,
    el("a", { class: "button-link", href: `../api/calendar/day/${state.date}/zwo`, download: "" }, "Zwift-Workout laden (.zwo)"),
    el("p", { class: "hint" }, "Wird automatisch über intervals.icu an Zwift geschickt ", infoLink("zwift")));
}

// "3" + "8–10 je Seite" -> "3 Sätze × 8–10 Wdh. je Seite"; Zeitangaben ("8 min") und Sonderformen bleiben unveraendert
// Pyramide (hold.reps als Liste) = ein Satz je Eintrag; der Text soll zu den Checkboxen passen
function displaySets(exercise) {
  return exercise.hold && Array.isArray(exercise.hold.reps) ? String(exercise.hold.reps.length) : exercise.sets;
}

function doseText(sets, reps) {
  const repText = reps.replace(/^(\d+(?:–\d+)?)(?=\s+(?:je|pro)\s|,|$)/, "$1 Wdh.");
  if (sets === "1" && /^\d+(?:–\d+)?\s*(s|min)\b/.test(reps)) return repText;
  return `${sets} ${sets === "1" ? "Satz" : "Sätze"} × ${repText}`;
}

const exerciseDone = (exercise) => ((state.sets || {})[exercise.name] || []).length >= requiredSets(exercise);

function strengthCard(strength) {
  const done = strength.exercises.filter(exerciseDone).length;
  const total = strength.exercises.length;
  const label = done === 0 ? "Start" : done < total ? "Weiter" : "Ansehen";
  return el("section", { class: "card", id: "strength-card" },
    el("p", { class: "card-kicker" }, `Kraft · Einheit ${strength.session_id} · ${strength.duration_minutes} min`),
    el("h2", {}, strength.title),
    el("p", { class: "card-sub" }, `${total} Übungen · ${done} erledigt`),
    strength.note ? el("p", { class: "warning" }, strength.note) : null,
    el("ul", { class: "exercise-names" }, ...strength.exercises.map((e, index) => el("li", {},
      el("button", { type: "button", class: exerciseDone(e) ? "done" : "", onclick: () => openFocus(index) },
        el("span", {}, `${exerciseDone(e) ? "✓ " : ""}${e.name}`),
        el("span", { class: "dose" }, doseText(displaySets(e), e.reps)))))),
    el("button", { type: "button", class: "primary wide", onclick: () => openFocus() }, label),
    el("p", { class: "card-sub" }, `Phase ${strength.phase.number}: ${strength.phase.title} · Tempo ${strength.phase.tempo} `,
      infoLink("kraftphasen")));
}

// ---------------------------------------------------------------- Fokus-Modus

// ohne Index: bei der ersten offenen Uebung
function openFocus(index) {
  const open = state.day.strength.exercises.findIndex((e) => !exerciseDone(e));
  state.focus = index ?? Math.max(open, 0);
  openDialog("focus-dialog");
  renderFocus();
}

function showExercise(index) {
  state.focus = index;
  renderFocus();
  $("focus-dialog").scrollTop = 0;
}

function renderFocus() {
  stopActiveTimer();
  const strength = state.day.strength;
  if (!strength) {
    $("focus-dialog").close();
    return;
  }
  const { exercises } = strength;
  state.focus = Math.min(state.focus, exercises.length - 1);
  const e = exercises[state.focus];
  const sketch = illustration(e.name, strength.session_id);
  // einzelne Skizze offen zeigen; Bloecke mit mehreren Teiluebungen wuerden den Timer weit nach unten schieben
  if (sketch && !sketch.querySelector("h4")) sketch.open = true;
  $("focus-kicker").textContent = `Kraft · Einheit ${strength.session_id}`;
  $("focus-title").textContent = `Übung ${state.focus + 1} / ${exercises.length}`;
  $("focus-body").replaceChildren(
    el("div", { id: "focus-progress", "aria-hidden": "true" }),
    el("section", { class: "card focus-card" },
      el("div", { class: "exercises" },
        el("h3", {}, e.name),
        el("p", { class: "card-sub" }, [doseText(displaySets(e), e.reps), e.rest ? `Pause ${e.rest}` : null, e.note]
          .filter(Boolean).join(" · ")),
        e.original ? el("p", { class: "card-sub" }, `Getauscht gegen: ${e.original}`) : null,
        sketch,
        timerButton(e, (set) => markSetDone(e, set)),
        setChecks(e),
        setCount(e) > requiredSets(e) ? el("p", { class: "hint" }, "Gestrichelt = optional") : null,
        swapControl(e))),
    el("div", { class: "actions-row" },
      state.focus > 0 ? el("button", { type: "button", onclick: () => showExercise(state.focus - 1) }, "Zurück") : null,
      state.focus < exercises.length - 1
        ? el("button", { type: "button", class: "primary", onclick: () => showExercise(state.focus + 1) }, "Nächste Übung")
        : el("button", { type: "button", class: "primary", onclick: () => $("focus-dialog").close() }, "Fertig")),
    el("ul", { class: "exercise-names", id: "focus-list" }));
  renderProgress();
}

// Fortschritt und Liste getrennt, damit ein laufender Timer beim Abhaken stehen bleibt
function renderProgress() {
  const { exercises } = state.day.strength;
  $("focus-progress").replaceChildren(...exercises.map((e, index) =>
    el("span", { class: [exerciseDone(e) ? "done" : "", index === state.focus ? "current" : ""].join(" ") })));
  $("focus-list").replaceChildren(...exercises.map((e, index) => el("li", {},
    el("button", { type: "button", class: [exerciseDone(e) ? "done" : "", index === state.focus ? "current" : ""].join(" "),
      onclick: () => showExercise(index) },
      el("span", {}, `${exerciseDone(e) ? "✓ " : ""}${e.name}`),
      el("span", { class: "dose" }, doseText(displaySets(e), e.reps))))));
}

function refreshStrength() {
  const card = $("strength-card");
  if (card) card.replaceWith(strengthCard(state.day.strength));
  if ($("focus-dialog").open) renderProgress();
}

// ---------------------------------------------------------------- Saetze abhaken

function setCount(exercise) {
  return upperBound(displaySets(exercise));
}

// "2–3" -> 2 Pflichtsaetze, Satz 3 optional
function requiredSets(exercise) {
  const first = String(displaySets(exercise)).match(/\d+/);
  return first ? Number(first[0]) : 1;
}

async function saveSet(exercise, index, done) {
  const { ok, data } = await api("PUT", "/api/exercises/sets",
    { date: state.date, exercise: exercise.name, set_index: index, done });
  if (ok) {
    state.sets = data;
    if (state.day.strength) refreshStrength();
  } else $("page-msg").textContent = data.error || "Speichern fehlgeschlagen";
  return ok;
}

// Checkbox je Satz; Haken werden pro Tag gespeichert
function setChecks(exercise) {
  const count = setCount(exercise);
  const done = (state.sets || {})[exercise.name] || [];
  const boxes = Array.from({ length: count }, (_, index) => {
    const input = el("input", { type: "checkbox", "data-set": String(index) });
    input.checked = done.includes(index);
    input.addEventListener("change", async () => {
      if (!(await saveSet(exercise, index, input.checked))) input.checked = !input.checked;
    });
    const optional = index >= requiredSets(exercise);
    return el("label", { class: optional ? "set-check optional" : "set-check" }, input, ` Satz ${index + 1}`,
      optional ? el("span", { class: "optional-text" }, " (optional)") : null);
  });
  return el("div", { class: "set-checks", "data-exercise": exercise.name }, ...boxes);
}

// Timer meldet einen fertigen Satz (index) bzw. null = naechster offener Satz bei reinem Countdown
async function markSetDone(exercise, index) {
  const done = (state.sets || {})[exercise.name] || [];
  const target = index ?? Array.from({ length: setCount(exercise) }, (_, i) => i).find((i) => !done.includes(i));
  if (target === undefined || !(await saveSet(exercise, target, true))) return;
  for (const box of document.querySelectorAll(".set-checks")) {
    if (box.dataset.exercise !== exercise.name) continue;
    const input = box.querySelector(`input[data-set="${target}"]`);
    if (input) input.checked = true;
  }
}

// ---------------------------------------------------------------- Timer

// "20–40 s" / "8 min" am Anfang der Reps -> Sekunden: Bereich = [min, Mitte, max], sonst [Wert].
// Steht die Zeit nicht vorn ("6–8 je Seite, 3–5 s halten"), ist sie nur Haltedauer pro Wiederholung -> kein Timer.
function parseDurations(reps) {
  const match = /^(\d+)(?:–(\d+))?\s*(s|min)\b/.exec(reps || "");
  if (!match) return null;
  const unit = match[3] === "min" ? 60 : 1;
  const low = Number(match[1]) * unit;
  const high = Number(match[2] || match[1]) * unit;
  return low === high ? [high] : [low, Math.round((low + high) / 2), high];
}

function formatClock(seconds) {
  return `${Math.floor(seconds / 60)}:${String(seconds % 60).padStart(2, "0")}`;
}

let stopActiveTimer = () => {};

let audioContext = null;

// Muss synchron im Klick-Handler laufen: iOS erlaubt Audio nur nach Nutzergeste.
// "ambient" mischt den Signalton unter laufende Musik (kein Audio-Focus); Nebeneffekt: Klingelschalter stumm = kein Ton.
function unlockAudio() {
  try {
    if (navigator.audioSession) navigator.audioSession.type = "ambient";
    const Context = window.AudioContext || window.webkitAudioContext;
    if (!audioContext && Context) audioContext = new Context();
    if (audioContext && audioContext.state !== "running") audioContext.resume().catch(() => {});
  } catch (error) {
    console.warn("Audio konnte nicht entsperrt werden", error);
  }
}

document.addEventListener("visibilitychange", () => {
  if (!document.hidden && audioContext && audioContext.state !== "running") audioContext.resume().catch(() => {});
});

function beep(frequency = 880, duration = 0.6) {
  try {
    if (!audioContext) throw new Error("kein AudioContext (Timer nie per Klick gestartet)");
    const now = audioContext.currentTime;
    const gain = audioContext.createGain();
    gain.connect(audioContext.destination);
    gain.gain.setValueAtTime(0.0001, now);
    gain.gain.exponentialRampToValueAtTime(0.8, now + 0.02);
    gain.gain.exponentialRampToValueAtTime(0.0001, now + duration);
    const oscillator = audioContext.createOscillator();
    oscillator.frequency.value = frequency;
    oscillator.connect(gain);
    oscillator.start(now);
    oscillator.stop(now + duration);
  } catch (error) {
    console.warn("Signalton nicht abspielbar", error);
  }
}

// Phasenwechsel im Halte-Zyklus: hoher Pip = halten, tiefer Pip = bewegen, Doppelpip = Seitenwechsel/Pause
const PHASE_TONES = { hold: [880, 0.25], move: [520, 0.15], switch: [660, 0.3], rest: [660, 0.3] };

function phaseBeep(kind) {
  const [frequency, duration] = PHASE_TONES[kind];
  beep(frequency, duration);
  if (navigator.vibrate) navigator.vibrate(kind === "hold" ? 150 : 60);
}

function finishBeep() {
  beep();
  if (navigator.vibrate) navigator.vibrate([300, 150, 300]);
}

// Obere Grenze aus "2–3" -> 3
function upperBound(text) {
  const numbers = String(text).match(/\d+/g);
  return numbers ? Number(numbers[numbers.length - 1]) : 1;
}

// Halte-Zyklus (z. B. McGill: 3 s Curl, 8 s halten) -> Phasenliste mit Anzeigetext
function holdPhases(exercise) {
  const { hold_s: holdSeconds, move_s: moveSeconds, reps, per_side: perSide } = exercise.hold;
  const setTotal = Array.isArray(reps) ? reps.length : upperBound(exercise.sets);
  const sides = perSide ? ["links", "rechts"] : [null];
  const phases = [];
  for (let set = 0; set < setTotal; set++) {
    const repCount = Array.isArray(reps) ? reps[set] : upperBound(reps);
    sides.forEach((side, sideIndex) => {
      if (sideIndex > 0) phases.push({ kind: "switch", seconds: 5, text: "Seite wechseln" });
      for (let rep = 1; rep <= repCount; rep++) {
        const prefix = `${side ? `${side} · ` : ""}Satz ${set + 1}/${setTotal} · Wdh ${rep}/${repCount}`;
        phases.push({ kind: "move", seconds: moveSeconds, text: `${prefix} · Bewegen` });
        const lastOfSet = rep === repCount && sideIndex === sides.length - 1;
        phases.push({ kind: "hold", seconds: holdSeconds, text: `${prefix} · Halten`, setDone: lastOfSet ? set : undefined });
      }
    });
    if (set < setTotal - 1) phases.push({ kind: "rest", seconds: 15, text: "Pause" });
  }
  return phases;
}

// Zeitaufteilung als Text, z. B. "5+3+1 Wdh. × (3 s Bewegen + 8 s Halten), 2× 15 s Pause"
function holdBreakdown(exercise) {
  const { hold_s: holdSeconds, move_s: moveSeconds, reps, per_side: perSide } = exercise.hold;
  const sets = Array.isArray(reps) ? reps.length : upperBound(exercise.sets);
  const repText = Array.isArray(reps) ? `${reps.join("+")} Wdh.` : `${sets} × ${upperBound(reps)} Wdh.`;
  return [
    `${repText}${perSide ? " je Seite" : ""} × (${moveSeconds} s Bewegen + ${holdSeconds} s Halten)`,
    perSide ? "5 s Seitenwechsel" : null,
    sets > 1 ? `${sets - 1}× 15 s Pause` : null,
  ].filter(Boolean).join(", ");
}

// Reiner Countdown fuer Zeitangaben ("20–40 s", "8 min") als einzige Phase
function countdownPhases(seconds) {
  return [{ kind: "countdown", seconds, text: "", setDone: null }];
}

// Timer: Halte-Zyklus (exercise.hold) oder Countdown(s) aus der Zeitangabe; bei Bereichen ("30–60 s") je ein Button pro Stufe
function timerButton(exercise, onSetDone) {
  if (exercise.hold) return singleTimer(exercise, onSetDone, holdPhases(exercise));
  const durations = parseDurations(exercise.reps);
  if (!durations) return null;
  const buttons = durations.map((seconds) => singleTimer(exercise, onSetDone, countdownPhases(seconds)));
  return buttons.length === 1 ? buttons[0] : el("div", { class: "timer-group" }, ...buttons);
}

// Timer-Button: Klick startet, nochmaliger Klick setzt zurueck
function singleTimer(exercise, onSetDone, phases) {
  const total = phases.reduce((sum, phase) => sum + phase.seconds, 0);
  const idleText = `⏱ ${formatClock(total)}`;
  const button = el("button", { type: "button", class: "timer" }, idleText);
  let handle = null;
  let wakeLock = null;
  const reset = () => {
    clearInterval(handle);
    handle = null;
    button.textContent = idleText;
    button.classList.remove("running");
    if (wakeLock) wakeLock.release().catch(() => {});
    wakeLock = null;
  };
  button.addEventListener("click", async () => {
    if (handle) return reset();
    unlockAudio();
    stopActiveTimer();
    stopActiveTimer = reset;
    // Endzeitstempel statt Tick-Zaehler: bleibt korrekt, wenn iOS den Timer bei gesperrtem Bildschirm drosselt
    const start = Date.now();
    const ends = phases.map((_, i) => start + phases.slice(0, i + 1).reduce((sum, p) => sum + p.seconds, 0) * 1000);
    let index = -1;
    button.classList.add("running");
    handle = setInterval(() => {
      const now = Date.now();
      const finished = now >= ends[ends.length - 1];
      const current = finished ? phases.length : ends.findIndex((end) => now < end);
      // abgeschlossene Phasen (auch mehrere bei gedrosseltem Timer): fertige Saetze melden
      for (let done = Math.max(index, 0); done < current; done++) {
        if (phases[done].setDone !== undefined && onSetDone) onSetDone(phases[done].setDone);
      }
      if (finished) {
        reset();
        finishBeep();
        return;
      }
      if (current !== index) {
        index = current;
        if (phases[index].kind !== "countdown" && index > 0) phaseBeep(phases[index].kind);
      }
      const remaining = Math.ceil((ends[index] - now) / 1000);
      const phase = phases[index];
      button.textContent = phase.text ? `⏱ ${phase.text} · ${remaining} s` : `⏱ ${formatClock(remaining)}`;
    }, 250);
    try {
      wakeLock = await navigator.wakeLock.request("screen");
    } catch {
      // Wake-Lock nicht unterstuetzt oder abgelehnt: Timer laeuft trotzdem
    }
  });
  if (!exercise.hold) return button;
  return el("div", { class: "timer-row" }, button, el("span", { class: "sub" }, `${idleText.slice(2)} = ${holdBreakdown(exercise)}`));
}

// Tausch gilt dauerhaft, bis er hier wieder geaendert wird (Material fehlt, Alternative waehlen)
function swapControl(exercise) {
  if (!exercise.alternatives || !exercise.alternatives.length) return null;
  const original = exercise.original || exercise.name;
  const choose = async (alternative) => {
    const { ok, data } = alternative === null
      ? await api("DELETE", "/api/exercises/swap", { original })
      : await api("PUT", "/api/exercises/swap", { original, alternative });
    if (!ok) $("page-msg").textContent = data.error || "Tauschen fehlgeschlagen";
    else await load();
  };
  const options = [original, ...exercise.alternatives].filter((name) => name !== exercise.name);
  return el("details", { class: "swap" },
    el("summary", {}, "Übung tauschen"),
    ...options.map((name) => el("button", { type: "button", onclick: () => choose(name === original ? null : name) },
      name === original ? `Zurück zu ${name}` : name)));
}

function mobilityCard(mobility) {
  return el("section", { class: "card" },
    el("details", {},
      el("summary", {}, "🧘 Mobility (5–10 min, zum Abschluss)"),
      el("ul", { class: "exercises" }, ...mobility.map((e) => el("li", {},
        el("span", { class: "dose" }, doseText(displaySets(e), e.reps)), e.name,
        e.note ? el("span", { class: "sub" }, e.note) : null,
        timerButton(e, (index) => markSetDone(e, index)),
        setChecks(e),
        illustration(e.name))))));
}

// sessionId: Bloecke wie "Aufwärmen/Mobility" bestehen je Krafteinheit aus anderen Teiluebungen
function illustration(name, sessionId) {
  const illustrations = state.illustrations || {};
  const entry = illustrations[name];
  if (!entry) return null;
  if (!entry.parts) {
    return el("details", { class: "illus" }, el("summary", {}, "Skizze & Video"), ...illustrationContent(name, entry));
  }
  const parts = (entry.parts[sessionId] || []).filter((part) => illustrations[part]);
  if (!parts.length) return null;
  return el("details", { class: "illus" },
    el("summary", {}, "Skizzen & Video"),
    ...parts.flatMap((part) => [el("h4", {}, part), ...illustrationContent(part, illustrations[part])]));
}

function illustrationContent(name, entry) {
  const video = `https://www.youtube.com/results?search_query=${encodeURIComponent(entry.video)}`;
  const sources = entry.srcs || (entry.img ? [`img/exercises/${entry.img}`] : []);
  return [
    ...sources.map((src) => el("img", { src, alt: name, loading: "lazy" })),
    el("a", { href: video, target: "_blank", rel: "noopener" }, "▶ Video-Suche auf YouTube"),
  ];
}

// Leiste unten: Hauptaktionen direkt, Rest unter "⋯"
function renderBar() {
  const day = state.day;
  const bar = $("day-bar");
  bar.hidden = !day.started;
  if (!day.started) return;
  const isPast = day.date < today();
  const isFuture = day.date > today();
  const main = [];
  const more = [];
  const adjust = ["Anpassen", openPlan];
  if (hasImportedTraining(day)) {
    if (!isPast && day.status === "planned") main.push(el("button", { type: "button", class: "grow", onclick: adjust[1] }, adjust[0]));
  } else if (day.status === "planned") {
    if (isFuture) {
      main.push(el("button", { type: "button", class: "primary grow", onclick: openPlan }, "Anpassen"));
    } else {
      main.push(el("button", { type: "button", class: "highlight grow", onclick: () => setStatus({ status: "done" }) }, "Tag erledigt"),
        el("button", { type: "button", onclick: openModified }, day.sport === "running" ? "Lauf erfassen" : "Angepasst"));
      if (!isPast) more.push(adjust);
    }
    more.push([isFuture ? "Absagen" : "Ausgefallen", () => openDialog("cancel-dialog")]);
  } else {
    main.push(el("button", { type: "button", class: "grow", onclick: () => setStatus({ status: "planned" }) },
      day.status === "skipped" ? "Absage aufheben" : "Rückmeldung zurücksetzen"));
  }
  for (const iso of day.reschedule_options) {
    more.push([`Auf ${fmtDate(iso, { weekday: "long" })} nachholen`, () => swap(day.date, iso)]);
  }
  if (more.length) {
    main.push(el("button", { type: "button", class: main.length ? "more" : "grow", "aria-label": "Weitere Aktionen",
      onclick: () => openMore(more) }, main.length ? "⋯" : "Weitere Aktionen"));
  }
  bar.hidden = !main.length;
  bar.replaceChildren(el("p", { class: "msg", id: "action-msg" }), el("div", { class: "bar-buttons" }, ...main));
}

function openMore(actions) {
  $("day-more-body").replaceChildren(...actions.map(([label, run]) => el("button", {
    type: "button", class: "wide", onclick: () => { $("day-more-dialog").close(); run(); },
  }, label)));
  openDialog("day-more-dialog");
}

// ---------------------------------------------------------------- Aktionen

async function setStatus(body) {
  const { ok, data } = await api("PATCH", `/api/calendar/day/${state.date}`, body);
  if (!ok) {
    $("action-msg").textContent = data.error;
    return false;
  }
  await load();
  return true;
}

function openPlan() {
  const day = state.day;
  const select = $("plan-slot");
  select.replaceChildren(
    el("option", { value: "" }, "kein Rad"),
    ...day.slot_options.map((o) => el("option", { value: o.slot }, `${o.title} (${fmtMinutes(o.minutes)})`)));
  select.value = day.cycling ? day.cycling.slot : "";
  const form = $("plan-form");
  form.elements.planned_minutes.value = day.cycling && day.cycling.adjustable ? round(day.cycling.minutes) : "";
  form.elements.strength_session.value = day.strength ? day.strength.session_id : "";
  updateMinutesField();
  $("plan-msg").textContent = "";
  openDialog("plan-dialog");
}

function updateMinutesField() {
  const option = state.day.slot_options.find((o) => o.slot === $("plan-slot").value);
  const adjustable = Boolean(option && option.adjustable);
  $("plan-minutes-label").hidden = !adjustable;
  if (!adjustable) $("plan-form").elements.planned_minutes.value = "";
}

async function submitPlan(event) {
  event.preventDefault();
  const form = new FormData(event.target);
  const slot = form.get("cycling_slot") || null;
  const minutes = form.get("planned_minutes");
  const option = state.day.slot_options.find((o) => o.slot === slot);
  const body = {
    cycling_slot: slot,
    strength_session: form.get("strength_session") || null,
    // Standarddauer der Einheit nicht als Override speichern
    planned_minutes: minutes && option && option.adjustable && Number(minutes) !== round(option.minutes) ? Number(minutes) : null,
  };
  const { ok, data } = await api("PUT", `/api/calendar/day/${state.date}/plan`, body);
  if (!ok) {
    $("plan-msg").textContent = data.error;
    return;
  }
  $("plan-dialog").close();
  await load();
}

function openModified() {
  const form = $("modified-form");
  const cycling = state.day.cycling;
  const running = state.day.sport === "running";
  $("modified-title").textContent = running ? "Training erfassen" : "Angepasst gefahren";
  $("modified-minutes-label").textContent = running ? "Minuten Lauf" : "Minuten Rad";
  form.elements.actual_minutes.value = cycling ? round(cycling.minutes) : 0;
  form.elements.actual_intensity.value = cycling ? cycling.intensity : "moderat_base";
  form.elements.actual_strength_done.checked = Boolean(state.day.strength);
  $("modified-msg").textContent = "";
  openDialog("modified-dialog");
}

async function submitModified(event) {
  event.preventDefault();
  const form = event.target;
  const { ok, data } = await api("PATCH", `/api/calendar/day/${state.date}`, {
    status: "modified",
    actual_minutes: Number(form.elements.actual_minutes.value),
    actual_intensity: form.elements.actual_intensity.value,
    actual_strength_done: form.elements.actual_strength_done.checked,
  });
  if (!ok) {
    $("modified-msg").textContent = data.error;
    return;
  }
  $("modified-dialog").close();
  await load();
}

async function submitCancel(event) {
  event.preventDefault();
  const note = new FormData(event.target).get("note").trim();
  const { ok, data } = await api("PATCH", `/api/calendar/day/${state.date}`, { status: "skipped", note: note || null });
  if (!ok) {
    $("cancel-msg").textContent = data.error;
    return;
  }
  event.target.reset();
  $("cancel-dialog").close();
  await load();
}

async function swap(dateA, dateB) {
  const { ok, data } = await api("POST", "/api/calendar/swap", { date_a: dateA, date_b: dateB });
  if (!ok) {
    $("week-msg").textContent = data.error;
    const actionMsg = $("action-msg");
    if (actionMsg) actionMsg.textContent = data.error;
    return;
  }
  $("week-msg").textContent = "";
  await load();
}

// ---------------------------------------------------------------- Woche

function renderWeek() {
  $("swap-toggle").textContent = state.swapMode ? "Abbrechen" : "Tauschen";
  $("swap-hint").hidden = !state.swapMode;
  const items = state.week.days.map((d) => {
    const parts = [];
    if (d.event) parts.push(`🏁 ${d.event.label}`);
    if (d.cycling) parts.push(`🚴 ${d.cycling.title} · ${fmtMinutes(d.cycling.minutes)}`);
    if (d.strength) parts.push(`💪 Kraft ${d.strength.session_id}`);
    for (const [, long] of testMarks(d.date)) if (!(d.cycling && /FTP|Ramp/i.test(d.cycling.title) && long.includes("FTP"))) parts.push(long);
    const ds = dayState(d);
    const classes = [
      d.date === today() ? "today" : "",
      ds.cls,
      d.date === state.date ? "current" : "",
      d.date === state.swapFirst ? "selected" : "",
    ].join(" ");
    return el("li", { class: classes, onclick: () => onWeekDay(d.date) },
      el("span", { class: "day-tag" }, fmtDate(d.date, { weekday: "short", day: "numeric" })),
      el("span", { class: "name", title: [...parts, ds.icon].filter(Boolean).join(" · ") },
        el("span", { class: "full" }, parts.length ? parts.join(" · ") : (d.started ? "Ruhetag" : "–"),
          d.warnings.length ? el("span", { class: "sub" }, `⚠ ${d.warnings[0].message}`) : null),
        // Desktop-Wochenleiste: nur Symbole wie im Monat (Details im Tooltip und im Tag)
        el("span", { class: "compact" },
          ...cellText(d).map((text) => el("span", { class: "line" }, text)),
          d.warnings.length ? el("span", { class: "line" }, "⚠") : null)),
      el("span", { class: "kcal" }, ds.icon));
  });
  renderTests();
  $("week-list").replaceChildren(...items);
  const { can_start: canStart, can_stop: canStop } = state.week.deload;
  $("week-deload-row").hidden = !canStart && !canStop;
  $("week-deload").textContent = canStop ? "Erholungswoche beenden" : "Erholungswoche aktivieren";
}

// ---------------------------------------------------------------- Events

function renderEvents() {
  const items = state.events.map((e) => el("li", { onclick: () => openEventPrep(e) },
    el("span", { class: "day-tag" }, fmtDate(e.event_date, { day: "numeric", month: "short" })),
    el("span", { class: "name" }, `${e.priority} · ${e.name}`,
      el("span", { class: "sub" }, `${fmtMinutes(e.expected_minutes)} · ${e.kind === "rennen" ? "Rennen" : "Tour"}`)),
    el("span", { class: "kcal" }, "›")));
  $("event-list").replaceChildren(...(items.length ? items : [el("li", {}, el("span", { class: "name" }, "Keine kommenden Events."))]));
}

function openEventDialog() {
  const form = $("event-form");
  form.reset();
  form.elements.event_date.value = state.date;
  $("event-msg").textContent = "";
  openDialog("event-dialog");
}

async function submitEvent(submitEvt) {
  submitEvt.preventDefault();
  const form = new FormData(submitEvt.target);
  const body = {
    name: form.get("name"),
    event_date: form.get("event_date"),
    expected_minutes: Number(form.get("expected_minutes")),
    priority: form.get("priority"),
    kind: form.get("kind"),
  };
  const { ok, data } = await api("POST", "/api/events", body);
  if (!ok) {
    $("event-msg").textContent = data.error;
    return;
  }
  $("event-dialog").close();
  await load();
}

async function openEventPrep(event) {
  $("event-prep-title").textContent = `${event.name} · ${fmtDate(event.event_date)}`;
  const { ok, data } = await api("GET", `/api/events/${event.id}/prep`);
  const body = $("event-prep-body");
  if (!ok) {
    body.replaceChildren(el("p", { class: "warning" }, data.error || "Laden fehlgeschlagen"));
    openDialog("event-prep-dialog");
    return;
  }
  const rows = data.days.map((d) => el("li", {},
    el("span", { class: "day-tag" }, `${d.label} · ${fmtDate(d.date, { weekday: "short", day: "numeric" })}`),
    el("span", { class: "name" },
      [EVENT_PHASE_NAMES[d.phase],
        d.volume_pct !== null ? `Volumen ${d.volume_pct} %` : null,
        d.carbs_g ? `KH ${d.carbs_g} g (${d.carbs_g_per_kg} g/kg)` : null,
        d.deficit_factor < 1 ? (d.deficit_factor === 0 ? "kein Defizit" : "halbes Defizit") : null,
        d.strength_blocked ? "keine Kraft" : null].filter(Boolean).join(" · "),
      ...d.hints.map((hint) => el("span", { class: "sub" }, hint)))));
  body.replaceChildren(
    el("ul", { class: "list" }, ...rows),
    el("p", { class: "hint" }, `KH-Mengen für ${data.weight_kg} kg (letzter Check-in).`),
    el("button", { class: "danger", onclick: () => deleteEvent(event) }, "Event löschen"));
  openDialog("event-prep-dialog");
}

async function deleteEvent(event) {
  if (!confirm(`Event „${event.name}“ löschen? Der Plan fällt auf den Standard zurück.`)) return;
  const { ok, data } = await api("DELETE", `/api/events/${event.id}`);
  if (!ok) {
    $("event-list-msg").textContent = data.error;
    return;
  }
  $("event-prep-dialog").close();
  await load();
}

async function onWeekDay(iso) {
  if (!state.swapMode) {
    state.date = iso;
    await load();
    return;
  }
  if (state.swapFirst === null) {
    state.swapFirst = iso;
    renderWeek();
    return;
  }
  const first = state.swapFirst;
  state.swapFirst = null;
  state.swapMode = false;
  if (first === iso) {
    renderWeek();
    return;
  }
  await swap(first, iso);
  renderWeek();
}

async function resetWeek() {
  if (!confirm("Alle heutigen und künftigen, nicht erledigten Tage dieser Woche auf den Standard zurücksetzen?")) return;
  const { ok, data } = await api("POST", `/api/calendar/week/${state.date}/reset`);
  if (!ok) {
    $("week-msg").textContent = data.error;
    return;
  }
  await load();
}

async function toggleDeload() {
  const method = state.week.deload.can_stop ? "DELETE" : "POST";
  const { ok, data } = await api(method, `/api/calendar/week/${state.date}/deload`);
  $("week-msg").textContent = ok ? "" : data.error;
  if (ok) await load();
}

function bindEvents() {
  $("prev-day").addEventListener("click", () => shiftView(-1));
  $("next-day").addEventListener("click", () => shiftView(1));
  window.addEventListener("hashchange", () => { state.view = viewFromHash(); load(); });
  $("today-btn").addEventListener("click", () => selectDay(today()));
  $("focus-dialog").addEventListener("close", () => stopActiveTimer());
  $("swap-toggle").addEventListener("click", () => {
    state.swapMode = !state.swapMode;
    state.swapFirst = null;
    $("week-msg").textContent = "";
    renderWeek();
  });
  $("week-reset").addEventListener("click", resetWeek);
  $("week-deload").addEventListener("click", toggleDeload);
  $("plan-slot").addEventListener("change", updateMinutesField);
  $("plan-form").addEventListener("submit", submitPlan);
  $("modified-form").addEventListener("submit", submitModified);
  $("event-add").addEventListener("click", openEventDialog);
  $("event-form").addEventListener("submit", submitEvent);
  $("cancel-form").addEventListener("submit", submitCancel);
  for (const button of document.querySelectorAll("[data-close]")) {
    button.addEventListener("click", () => button.closest("dialog").close());
  }
}

// Manueller Abgleich: Aktivitaeten/Wellness holen, geplante Workouts an intervals.icu schicken, Ansicht neu laden
async function syncNow() {
  const button = $("sync-icu");
  button.disabled = true;
  $("page-msg").textContent = "Gleiche mit intervals.icu ab …";
  const { data } = await api("POST", "/api/intervals/sync");
  button.disabled = false;
  if (data.busy) return void ($("page-msg").textContent = "Ein Abgleich läuft bereits.");
  if (!data.synced) return void ($("page-msg").textContent = data.error || "Abgleich fehlgeschlagen");
  await load(); // load() leert die Meldung, daher danach setzen
  $("page-msg").textContent = syncSummary(data);
}

// Was der Abgleich importiert/gesendet hat, z. B. "3 Aktivitäten, 1 neuer Check-in, FTP 215 W, 5 Workouts gesendet"
function syncSummary(data) {
  const count = (n, one, many) => `${n} ${n === 1 ? one : many}`;
  const parts = [
    count(data.activities, "Aktivität", "Aktivitäten"),
    data.checkins_created ? count(data.checkins_created, "neuer Check-in", "neue Check-ins") : null,
    data.checkins_updated ? count(data.checkins_updated, "Check-in aktualisiert", "Check-ins aktualisiert") : null,
    data.ftp_updated ? `FTP ${data.ftp_watts} W übernommen` : null,
    count(data.workouts_pushed, "Workout", "Workouts") + " gesendet",
  ].filter(Boolean);
  const notes = [...(data.notes || []), data.push_error ? `Workouts nicht gesendet: ${data.push_error}` : null].filter(Boolean);
  return `Aktualisiert: ${parts.join(", ")}.${notes.length ? ` ${notes.join(" ")}` : ""}`;
}

$("sync-icu").addEventListener("click", syncNow);
state.view = viewFromHash();
bindEvents();
load();
