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
const MEALS = [
  ["fruehstueck", "Frühstück"],
  ["snack", "Snack 1"],
  ["mittag", "Mittag"],
  ["training", "Snack 2"],
  ["abend", "Abend"],
];
const NO_TOTALS = { kcal: 0, protein_g: 0, carbs_g: 0, fat_g: 0 };

async function api(path) {
  // relativ zur App-Wurzel aufloesen (Seite liegt direkt unter <praefix>/)
  const response = await fetch(path.replace(/^\//, ""));
  const data = await response.json().catch(() => ({}));
  return { ok: response.ok, data };
}

function localIso(date) {
  const pad = (n) => String(n).padStart(2, "0");
  return `${date.getFullYear()}-${pad(date.getMonth() + 1)}-${pad(date.getDate())}`;
}

function el(tag, attrs = {}, ...children) {
  const node = document.createElement(tag);
  for (const [key, value] of Object.entries(attrs)) {
    if (key === "class") node.className = value;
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

function fmtDate(iso, options) {
  return new Date(`${iso}T12:00:00`).toLocaleDateString("de-CH", options);
}

// ---------------------------------------------------------------- Training

// Intensitaetsprofil: Breite = Dauer, Hoehe = %FTP, ab Tempo hervorgehoben (Ramp-Test ohne Vorgabe: keins)
const WORK_PCT = 76;

function profileBars(segments) {
  // ein einzelner Block (z.B. Rekom) sagt nichts aus
  if (segments.length < 2 || segments.some((s) => s.pct_ftp_low === null)) return null;
  const mid = (s) => (s.pct_ftp_low + s.pct_ftp_high) / 2;
  const scale = Math.max(100, ...segments.map(mid));
  const bars = segments.map((s) => el("span", {
    class: s.pct_ftp_high >= WORK_PCT ? "work" : "",
    style: `flex: ${s.minutes} 1 0; height: ${Math.round((mid(s) / scale) * 100)}%`,
  }));
  return el("div", { class: "profile", role: "img", "aria-label": "Intensitätsprofil der Einheit" }, ...bars);
}

// Wattbereich der Arbeitsabschnitte, ohne solche der laengste Abschnitt
function wattText(segments) {
  const work = segments.filter((s) => s.pct_ftp_high >= WORK_PCT);
  const key = work.length ? work : [...segments].sort((a, b) => b.minutes - a.minutes).slice(0, 1);
  if (!key.length || key.some((s) => s.watts_low === null)) return null;
  return `${Math.min(...key.map((s) => s.watts_low))}–${Math.max(...key.map((s) => s.watts_high))} W`;
}

function trainingCard(day, isToday) {
  if (!day.started) {
    return { hero: false, nodes: [el("h2", {}, "Training"), el("p", { class: "hint" }, "Vor dem Programmstart ist nichts geplant.")] };
  }
  const done = day.imported.some((a) => a.is_ride || a.is_run || a.is_strength);
  const badges = el("p", { class: "badges" },
    el("span", { class: "badge" }, `${PHASE_NAMES[day.phase.phase_id] || day.phase.phase_id} · Woche ${day.phase.week_in_phase}`),
    day.phase.deload ? el("span", { class: "badge" }, "Erholungswoche") : null,
    done
      ? el("span", { class: "badge" }, "erledigt (Garmin)")
      : day.status !== "planned" ? el("span", { class: "badge" }, STATUS_NAMES[day.status]) : null);
  const { cycling, strength } = day;
  const title = cycling ? cycling.title : strength ? strength.title : "Ruhetag";
  const sub = cycling
    ? [fmtMinutes(cycling.minutes), wattText(cycling.segments)].filter(Boolean).join(" · ")
    : strength ? `Kraft · ${strength.duration_minutes} min` : "Nur Mobility";
  const link = isToday
    ? el("a", { class: "hero-action", href: "training/#tag" }, "Training öffnen")
    : el("a", { class: "hero-action", href: "training/#woche" }, "Zur Wochenansicht");
  return {
    hero: Boolean(cycling || strength || day.event),
    nodes: [
      badges,
      el("h2", { class: "hero-title" }, title),
      el("p", { class: "hero-sub" }, sub),
      cycling ? profileBars(cycling.segments) : null,
      cycling && strength ? el("p", {}, `+ Kraft: ${strength.title} · ${strength.duration_minutes} min`) : null,
      day.event ? el("p", {}, `🏁 ${day.event.name} · ${day.event.label}`) : null,
      ...day.warnings.map((warning) => el("p", { class: "hero-sub" }, `⚠ ${warning.message}`)),
      link,
    ].filter(Boolean),
  };
}

// ---------------------------------------------------------------- Ernaehrung

function bar(value, target) {
  const pct = target > 0 ? Math.min(100, (value / target) * 100) : 0;
  return el("div", { class: value > target ? "bar over" : "bar" }, el("span", { style: `width: ${pct}%` }));
}

function macroRow(name, value, target) {
  return el("div", { class: "macro" }, el("span", {}, name), bar(value, target),
    el("span", { class: "num" }, `${round(value)} / ${round(target)} g`));
}

function svg(tag, attrs = {}, text) {
  const node = document.createElementNS("http://www.w3.org/2000/svg", tag);
  for (const [key, value] of Object.entries(attrs)) node.setAttribute(key, value);
  if (text !== undefined) node.textContent = text;
  return node;
}

function kcalRing(eaten, target) {
  const left = round(target - eaten);
  const label = left >= 0 ? "kcal übrig" : "kcal drüber";
  const length = 2 * Math.PI * 44;
  const share = target > 0 ? Math.min(1, eaten / target) : 0;
  const ring = svg("svg", { class: left < 0 ? "ring over" : "ring", viewBox: "0 0 104 104", role: "img",
    "aria-label": `${round(eaten)} von ${round(target)} kcal, ${Math.abs(left)} ${label}` });
  ring.append(svg("circle", { class: "track", cx: 52, cy: 52, r: 44 }));
  // runde Linienenden wuerden bei 0 einen Punkt zeichnen
  if (share > 0) {
    ring.append(svg("circle", { class: "value", cx: 52, cy: 52, r: 44, transform: "rotate(-90 52 52)",
      "stroke-dasharray": `${share * length} ${length}` }));
  }
  ring.append(svg("text", { class: "big", x: 52, y: 53 }, String(Math.abs(left))),
    svg("text", { class: "small", x: 52, y: 70 }, label));
  return ring;
}

const eatenKcal = (loggedMeals, slot) =>
  (loggedMeals[slot] || []).filter((e) => e.status === "eaten").reduce((sum, e) => sum + e.kcal, 0);
const slotDone = (loggedMeals, slot) => slot.kcal > 0 && eatenKcal(loggedMeals, slot.slot) >= slot.kcal * 0.8;
// Verpflegung waehrend der Fahrt wird nicht als Mahlzeit erfasst
const canAdd = (slot) => slot.slot !== "intra" && slot.kcal > 0;
// Schnell-Erfassen gilt fuer heute (die Ernaehrungsseite kennt keinen Datums-Parameter)
const addLink = (meal, name) => el("a", { class: "add", href: `ernaehrung/?add=${meal}`, "aria-label": `${name} erfassen` }, "+");

function nextSlot(plan, loggedMeals) {
  const nowTime = new Date().toTimeString().slice(0, 5);
  return (plan.timeline || []).find((slot) => canAdd(slot) && slot.time >= nowTime && !slotDone(loggedMeals, slot)) || null;
}

// Tagesablauf: Uhrzeit, Slot, gegessen/Soll, heute mit Plus; ohne Zeitplan nur die Mahlzeiten
function timelineList(plan, loggedMeals, isToday) {
  const next = isToday ? nextSlot(plan, loggedMeals) : null;
  const items = plan.timeline
    ? plan.timeline.map((slot) => {
      const done = slotDone(loggedMeals, slot);
      return el("li", { class: `${slot.kind}${slot === next ? " next" : ""}${done ? " done" : ""}` },
        el("span", { class: "time" }, slot.time),
        el("span", { class: "name" }, slot.label),
        el("span", { class: "kcal" }, slot.kcal ? `${done ? "✓ " : ""}${round(eatenKcal(loggedMeals, slot.slot))} / ${round(slot.kcal)} kcal` : "Wasser"),
        isToday && canAdd(slot) ? addLink(slot.slot, slot.label) : null);
    })
    : MEALS.map(([meal, name]) => el("li", {}, el("span", { class: "name" }, name), addLink(meal, name)));
  return el("ul", { class: "timeline" }, ...items);
}

function nutritionCard(plan, totals, isToday) {
  const head = el("h2", {}, isToday ? "Ernährung heute" : "Ernährung");
  if (plan.error) {
    return [head, el("p", { class: "hint" }, `Nicht verfügbar: ${plan.error}`),
      el("a", { class: "action-link", href: "profil/" }, "Zum Profil →")];
  }
  const target = plan.nutrition.target_kcal;
  const m = plan.macros;
  return [
    head,
    el("p", { class: "hint" }, `${round(totals.kcal)} von ${round(target)} kcal gegessen`),
    el("div", { class: "ring-row" }, kcalRing(totals.kcal, target),
      el("div", {},
        macroRow("Protein", totals.protein_g, m.protein_g),
        macroRow("KH", totals.carbs_g, m.carbs_g),
        macroRow("Fett", totals.fat_g, m.fat_g))),
    el("a", { class: "action-link", href: "ernaehrung/" }, "Zum Ernährungs-Tagebuch →"),
  ];
}

function renderNutrition(plan, totals, loggedMeals, isToday) {
  $("nutrition-card").replaceChildren(...nutritionCard(plan, totals, isToday));

  const next = isToday && !plan.error ? nextSlot(plan, loggedMeals) : null;
  $("next-card").hidden = !next;
  if (next) {
    $("next-card").replaceChildren(
      el("div", {}, el("p", { class: "kicker" }, `ALS NÄCHSTES · ${next.time}`), el("h2", {}, next.label),
        el("p", { class: "hint" }, `${round(next.kcal)} kcal`)),
      addLink(next.slot, next.label));
  }

  const showTimeline = !plan.error && (Boolean(plan.timeline) || isToday);
  $("timeline-card").hidden = !showTimeline;
  if (showTimeline) {
    $("timeline-card").replaceChildren(el("summary", {}, plan.timeline ? "Ganzer Tagesablauf" : "Mahlzeit erfassen"),
      timelineList(plan, loggedMeals, isToday));
  }
}

// ---------------------------------------------------------------- Review

async function loadReviewBanner() {
  const { ok, data } = await api("/api/review");
  const banner = $("review-banner");
  const count = ok ? data.findings.length : 0;
  banner.hidden = count === 0;
  if (!count) return;
  const urgent = data.findings.some((f) => f.severity === "alert");
  banner.className = urgent ? "card banner alert" : "card banner";
  banner.textContent = `${urgent ? "⚠ " : ""}${count} offene${count === 1 ? "r Hinweis" : " Hinweise"} im Check-in-Review →`;
}

// ---------------------------------------------------------------- Laden

function requestedDate() {
  const value = new URLSearchParams(location.search).get("date");
  return value && /^\d{4}-\d{2}-\d{2}$/.test(value) ? value : today();
}

async function load() {
  const iso = requestedDate();
  const isToday = iso === today();
  $("kicker").textContent = fmtDate(iso, { weekday: "long", day: "numeric", month: "long" });
  $("greeting").textContent = isToday ? "Heute" : fmtDate(iso, { weekday: "long" });
  if (!isToday) {
    $("kicker").append(" · ", el("a", { href: "./" }, "zurück zu heute"));
  }
  const [week, plan, log] = await Promise.all([
    api(`/api/calendar/week/${iso}`),
    api(isToday ? "/api/plan/today" : `/api/plan/${iso}`),
    api(`/api/food-log/${iso}`),
  ]);
  if (!week.ok) {
    $("page-msg").textContent = `${week.data.error || "Laden fehlgeschlagen"} – Profil anlegen unter Profil.`;
    return;
  }
  const day = week.data.days.find((d) => d.date === iso);
  const training = trainingCard(day, isToday);
  $("training-card").className = training.hero ? "card hero" : "card calm";
  $("training-card").replaceChildren(...training.nodes);
  renderNutrition(plan.ok ? plan.data : { error: plan.data.error }, log.ok ? log.data.totals : NO_TOTALS,
    log.ok ? log.data.meals : {}, isToday);
  $("week").replaceChildren(weekStrip(week.data.days,
    { selected: iso, today: today(), href: (date) => (date === today() ? "./" : `./?date=${date}`) }));
  mountDayComment($("comment-card"), { base: "", date: iso });
  loadReviewBanner();
}

load();
