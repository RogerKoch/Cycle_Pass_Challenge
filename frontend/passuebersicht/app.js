"use strict";

// Passliste: suchen, filtern, als Ziel markieren, eigene Paesse ergaenzen (Helfer aus shared/core.js)

const COUNTRIES = { I: "Italien", F: "Frankreich", FL: "Liechtenstein" };
let passes = [];

// "Flüela" und "fluela", "Cœur" und "coeur" finden dasselbe
const plain = (text) => text.toLowerCase().replace(/œ/g, "oe").normalize("NFD").replace(/[\u0300-\u036f]/g, "");
// "CH" steht nur bei einem Grenzpass und taugt nicht als Filter
const regionsOf = (pass) => pass.region.split("-").map((part) => part.trim()).filter((part) => part && part !== "CH");

function matches(pass) {
  const region = $("filter-region").value;
  const status = $("filter-status").value;
  return plain(pass.name).includes(plain($("search").value.trim()))
    && (!region || regionsOf(pass).includes(region))
    && pass.elevation_m >= Number($("filter-height").value)
    && (!status || pass.status === status);
}

function renderGoalCount() {
  $("goal-count").textContent = passes.filter((p) => p.status === "ziel").length;
}

function renderRegions() {
  const select = $("filter-region");
  const current = select.value;
  const label = (region) => COUNTRIES[region] || region;
  const regions = [...new Set(passes.flatMap(regionsOf))]
    .sort((a, b) => (a in COUNTRIES) - (b in COUNTRIES) || label(a).localeCompare(label(b), "de"));
  select.replaceChildren(el("option", { value: "" }, "Alle"), ...regions.map((r) => el("option", { value: r }, label(r))));
  select.value = regions.includes(current) ? current : "";
}

function passRow(pass) {
  const box = el("input", { type: "checkbox", id: `goal-${pass.key}` });
  box.checked = pass.status === "ziel";
  box.addEventListener("change", () => setGoal(pass, box));
  const facts = [`${pass.elevation_m} m`, pass.region, pass.kind === "sackgasse" && "Sackgasse", pass.custom && "eigener Pass"];
  const link = pass.url_quaeldich || pass.url_paesse_info;
  return el("li", {},
    el("label", {}, box, el("span", { class: "name" }, pass.name, el("span", { class: "sub" }, facts.filter(Boolean).join(" · ")))),
    link && el("a", { class: "pass-link", href: link, target: "_blank", rel: "noopener noreferrer", "aria-label": `${pass.name}: Beschreibung in neuem Tab` }, "Info"),
    pass.custom && el("button", { type: "button", class: "icon-btn", "aria-label": `${pass.name} löschen`, onclick: () => removePass(pass) }, "✕"));
}

function renderList() {
  const shown = passes.filter(matches);
  $("result-count").textContent = `${shown.length} von ${passes.length} Pässen`;
  $("pass-list").replaceChildren(...(shown.length ? shown.map(passRow) : [el("li", { class: "empty" }, "Kein Pass gefunden")]));
}

function renderAll() {
  renderGoalCount();
  renderRegions();
  renderList();
}

// Netzfehler wie eine Fehlerantwort behandeln, damit die Seite eine Meldung zeigt
async function request(method, path, body) {
  try {
    return await api(method, path, body);
  } catch {
    return { ok: false, status: 0, data: { error: "Keine Verbindung" } };
  }
}

// Die Zeile bleibt auch bei aktivem Status-Filter stehen, damit ein Fehltipp gleich korrigierbar ist
async function setGoal(pass, box) {
  const goal = box.checked;
  box.disabled = true;
  const { ok, data } = await request("PUT", `/api/passes/${encodeURIComponent(pass.key)}/goal`, { goal });
  box.disabled = false;
  box.focus({ preventScroll: true });
  if (ok) pass.status = data.status;
  // Suche oder Filter koennen die Zeile inzwischen neu gebaut haben
  for (const current of [box, $(box.id)]) if (current) current.checked = pass.status === "ziel";
  $("page-msg").textContent = ok ? "" : `${pass.name} nicht gespeichert: ${data.error || "Fehler"}`;
  renderGoalCount();
}

async function removePass(pass) {
  if (!window.confirm(`${pass.name} löschen?`)) return;
  const { ok, data } = await request("DELETE", `/api/passes/${encodeURIComponent(pass.key)}`);
  $("page-msg").textContent = ok ? "" : `${pass.name} nicht gelöscht: ${data.error || "Fehler"}`;
  if (ok) await load();
}

async function load() {
  const { ok, data } = await request("GET", "/api/passes");
  if (!ok) {
    $("page-msg").textContent = `Passliste nicht geladen: ${data.error || "Fehler"}`;
    return;
  }
  passes = data;
  renderAll();
}

$("search").addEventListener("input", renderList);
for (const id of ["filter-region", "filter-height", "filter-status"]) $(id).addEventListener("change", renderList);

$("pass-add").addEventListener("click", () => {
  $("pass-msg").textContent = "";
  openDialog("pass-dialog");
});
$("pass-close").addEventListener("click", () => $("pass-dialog").close());
$("pass-form").addEventListener("submit", async (event) => {
  event.preventDefault();
  const form = event.target;
  const values = Object.fromEntries(new FormData(form));
  const submit = form.querySelector("button[type=submit]");
  submit.disabled = true;
  const { ok, data } = await request("POST", "/api/passes", { ...values, elevation_m: Number(values.elevation_m) });
  submit.disabled = false;
  if (!ok) {
    $("pass-msg").textContent = data.error || "Nicht gespeichert";
    return;
  }
  form.reset();
  $("pass-dialog").close();
  await load();
});

load();
