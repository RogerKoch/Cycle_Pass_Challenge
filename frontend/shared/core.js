"use strict";

// Gemeinsame Helfer der App-Seiten Heute, Training und Essen.
// Die Formular-Seiten (Profil, Check-ins, Velo) nutzen ui.js; beide Dateien nicht zusammen einbinden.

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

// App-Wurzel aus der eigenen Script-URL, damit die App auch unter einem Pfad-Praefix (z.B. /cpc/) laeuft
const APP_ROOT = new URL("..", document.currentScript.src);

// path beginnt mit "/" und ist relativ zur App-Wurzel
async function api(method, path, body) {
  const options = { method, headers: {} };
  if (body !== undefined) {
    options.headers["Content-Type"] = "application/json";
    options.body = JSON.stringify(body);
  }
  const response = await fetch(new URL(`.${path}`, APP_ROOT), options);
  const data = await response.json().catch(() => ({}));
  return { ok: response.ok, status: response.status, data };
}

function el(tag, attrs = {}, ...children) {
  const node = document.createElement(tag);
  for (const [key, value] of Object.entries(attrs)) {
    if (key === "onclick") node.addEventListener("click", value);
    else if (key === "oninput") node.addEventListener("input", value);
    else if (key === "class") node.className = value;
    else node.setAttribute(key, value);
  }
  for (const child of children) if (child !== null && child !== undefined && child !== false) node.append(child);
  return node;
}

function openDialog(id) {
  const dialog = $(id);
  if (!dialog.open) dialog.showModal();
}

// ---------------------------------------------------------------- Datum und Format

function localIso(date) {
  const pad = (n) => String(n).padStart(2, "0");
  return `${date.getFullYear()}-${pad(date.getMonth() + 1)}-${pad(date.getDate())}`;
}

const today = () => localIso(new Date());
const round = (value) => Math.round(Number(value));

function shiftDate(iso, days) {
  const date = new Date(`${iso}T12:00:00`);
  date.setDate(date.getDate() + days);
  return localIso(date);
}

function isoWeek(iso) {
  const date = new Date(`${iso}T12:00:00`);
  date.setDate(date.getDate() + 3 - ((date.getDay() + 6) % 7)); // Donnerstag der Woche
  const firstThursday = new Date(date.getFullYear(), 0, 4);
  return 1 + Math.round(((date - firstThursday) / 86400000 - 3 + ((firstThursday.getDay() + 6) % 7)) / 7);
}

function fmtDate(iso, options = { weekday: "short", day: "numeric", month: "short" }) {
  return new Date(`${iso}T12:00:00`).toLocaleDateString("de-CH", options);
}

function fmtMinutes(minutes) {
  const m = round(minutes);
  return m >= 60 ? `${Math.floor(m / 60)}:${String(m % 60).padStart(2, "0")} h` : `${m} min`;
}

// ---------------------------------------------------------------- Ansichten Tag/Woche/Monat (Training, Essen)

const VIEWS = ["tag", "woche", "monat"];

function viewFromHash() {
  const hash = location.hash.slice(1);
  if (VIEWS.includes(hash)) return hash;
  return window.matchMedia("(min-width: 900px)").matches ? "monat" : "tag";
}

function applyView(view) {
  $("month").hidden = view !== "monat";
  $("week").hidden = view !== "woche";
  $("cal-layout").classList.toggle("has-side", view !== "tag");
  for (const link of document.querySelectorAll("[data-view]")) {
    link.setAttribute("aria-current", link.dataset.view === view ? "page" : "false");
  }
}

// Pfeile der Kopfzeile: Tag +-1, Woche +-7, Monat +-1 Monat (im laufenden Monat: heute)
function shiftByView(view, iso, direction) {
  if (view === "tag") return shiftDate(iso, direction);
  if (view === "woche") return shiftDate(iso, 7 * direction);
  const date = new Date(`${iso}T12:00:00`);
  date.setDate(1);
  date.setMonth(date.getMonth() + direction);
  const first = localIso(date);
  return first.slice(0, 7) === today().slice(0, 7) ? today() : first;
}

// ---------------------------------------------------------------- Review-Hinweis (Heute, Training)

async function loadReviewBanner() {
  const { ok, data } = await fetchReview();
  const banner = $("review-banner");
  const count = ok ? data.findings.length : 0;
  banner.hidden = count === 0;
  if (!count) return;
  const urgent = data.findings.some((f) => f.severity === "alert");
  banner.className = urgent ? "card banner alert" : "card banner";
  banner.textContent = `${urgent ? "⚠ " : ""}${count} offene${count === 1 ? "r Hinweis" : " Hinweise"} im Check-in-Review →`;
}
