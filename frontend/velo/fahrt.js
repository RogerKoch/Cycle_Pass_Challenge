"use strict";

// Seite einer Fahrt: Kennzahlen, Strecke mit Hoehenprofil, Verlauf mit Ausschnitt, Zeit in Zonen.
// Nutzt vChart (charts.js) mit Sekunden ab Start als Zeitachse.

const MIN_POINTS = 10; // kleinster Ausschnitt
const num = (v, digits = 0) => v.toLocaleString("de-CH", { minimumFractionDigits: digits, maximumFractionDigits: digits });
const rideId = new URLSearchParams(location.search).get("id") || "";

let detail = null;
let from = 0, to = 0;       // Ausschnitt als Index in den Verlaufsdaten
let zoneSource = "zone_secs";
let map = null, track = null, part = null, marker = null;

function clock(seconds) {
  const m = Math.floor(seconds / 60);
  return `${Math.floor(m / 60)}:${String(m % 60).padStart(2, "0")}`;
}

const mean = (values) => {
  const list = (values || []).filter((v) => v !== null);
  return list.length ? list.reduce((a, b) => a + b, 0) / list.length : null;
};

// runde Minuten-Marken fuer die Zeitachse
function timeTicks(t0, t1) {
  const max = matchMedia("(min-width: 700px)").matches ? 9 : 5;
  const step = [1, 2, 5, 10, 15, 30, 60, 120].find((m) => (t1 - t0) / (m * 60) <= max) || 240;
  const ticks = [];
  for (let t = Math.ceil(t0 / (step * 60)) * step * 60; t <= t1; t += step * 60) ticks.push({ time: t, text: clock(t) });
  return ticks;
}

function pointText(i) {
  const s = detail.streams;
  return [`Zeit ${clock(s.time[i])}`,
    s.altitude?.[i] != null && `${num(s.altitude[i])} m`,
    s.watts?.[i] != null && `${num(s.watts[i])} W`,
    s.heartrate?.[i] != null && `${num(s.heartrate[i])} bpm`,
    s.cadence?.[i] != null && `${num(s.cadence[i])} U/min`].filter(Boolean);
}

function showPosition(i) {
  const s = detail.streams;
  setMsg("position", i === null ? "Über das Profil oder den Verlauf fahren zeigt die Stelle." : pointText(i).join(" · "));
  if (!marker) return;
  if (i === null || s.lat[i] == null || s.lng[i] == null) marker.remove();
  else marker.setLatLng([s.lat[i], s.lng[i]]).addTo(map);
}

function latlngs(a, b) {
  const s = detail.streams;
  const list = [];
  for (let i = a; i <= b; i++) if (s.lat[i] != null && s.lng[i] != null) list.push([s.lat[i], s.lng[i]]);
  return list;
}

function renderRoute() {
  const { ride, streams } = detail;
  $("route-card").hidden = ride.indoor || !streams.time;
  if ($("route-card").hidden) return;
  const route = streams.lat ? latlngs(0, streams.time.length - 1) : [];
  $("map").hidden = !route.length;
  setMsg("route-hint", route.length ? "" : "Keine GPS-Daten zu dieser Fahrt.");
  if (route.length) {
    if (!map) {
      map = L.map("map", { scrollWheelZoom: false });
      // Referrer mitsenden: ohne ihn sperrt OpenStreetMap die Kacheln
      L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png", {
        maxZoom: 19, referrerPolicy: "strict-origin-when-cross-origin",
        attribution: '© <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>-Mitwirkende',
      }).addTo(map);
      track = L.polyline([], { className: "track" }).addTo(map);
      part = L.polyline([], { className: "track-part", weight: 5 }).addTo(map);
      marker = L.circleMarker(route[0], { radius: 7, className: "track-marker", fillOpacity: 1 });
    }
    track.setLatLngs(route);
    map.fitBounds(track.getBounds(), { padding: [16, 16] });
  }
  $("profile").hidden = !streams.altitude;
  if (!streams.altitude) {
    setMsg("route-hint", route.length ? "Keine Höhendaten zu dieser Fahrt." : "Keine GPS- und Höhendaten zu dieser Fahrt.");
    return;
  }
  vChart($("profile"), {
    label: "Höhenprofil; mit Pfeiltasten entlang der Strecke",
    times: streams.time,
    domain: [streams.time[0], streams.time.at(-1)],
    xTicks: timeTicks(streams.time[0], streams.time.at(-1)),
    panels: [{ height: [70, 90], title: "Höhe (m)", series: [{ kind: "area", values: streams.altitude, cls: "height" }] }],
    onSelect: showPosition,
  });
}

// Zielbereich aus dem Plan je Messpunkt (Zeit ab Start)
function target(times) {
  const segments = detail.plan?.segments || [];
  const at = times.map((t) => segments.find((s) => t >= s.from && t < s.to));
  return at.some(Boolean)
    ? { kind: "band", values: at.map((s) => s?.high ?? null), low: at.map((s) => s?.low ?? null) }
    : null;
}

function renderCourse() {
  const s = detail.streams;
  const slice = (list) => list.slice(from, to + 1);
  const times = slice(s.time);
  const panels = [];
  if (s.watts) {
    const band = target(times);
    panels.push({ height: [110, 150], title: band ? "Leistung (W) · Ziel aus dem Plan hinterlegt" : "Leistung (W)",
      series: [...(band ? [band] : []), { kind: "line", values: slice(s.watts), cls: "line thin" }] });
  }
  if (s.heartrate) panels.push({ height: [80, 100], title: "Puls (bpm)", series: [{ kind: "line", values: slice(s.heartrate), cls: "line2" }] });
  if (s.cadence) panels.push({ height: [60, 70], title: "Trittfrequenz (U/min)", series: [{ kind: "line", values: slice(s.cadence), cls: "line3" }] });
  $("course").hidden = !panels.length;
  const missing = [!s.watts && "Leistung", !s.heartrate && "Puls", !s.cadence && "Trittfrequenz"].filter(Boolean);
  setMsg("course-hint", missing.length ? `Ohne ${missing.join(", ")}: nicht aufgezeichnet.` : "");
  if (!panels.length) return;
  vChart($("course"), {
    label: "Verlauf der Fahrt; mit Pfeiltasten durch die Zeit",
    times,
    domain: [times[0], times.at(-1)],
    xTicks: timeTicks(times[0], times.at(-1)),
    panels,
    tip: (i) => pointText(from + i),
    onSelect: (i) => showPosition(i === null ? null : from + i),
    onRange: (a, b) => setRange(from + a, from + b),
  });
}

function renderTiles() {
  const { ride, streams } = detail;
  const whole = !streams.time || (from === 0 && to === streams.time.length - 1);
  const part = (key) => mean(streams[key]?.slice(from, to + 1));
  const values = whole ? [
    ["Fahrzeit", ride.minutes, (v) => clock(v * 60)],
    ["Load", ride.load, num],
    ["Leistung Ø", ride.avg_watts, (v) => `${num(v)} W`],
    ["Gewichtet", ride.weighted_watts, (v) => `${num(v)} W`],
    ["Puls Ø", ride.avg_hr, (v) => `${num(v)} bpm`],
    ["Höhenmeter", ride.elevation_gain, (v) => `${num(v)} m`],
  ] : [
    ["Zeitspanne (mit Pausen)", streams.time[to] - streams.time[from], clock],
    ["Leistung Ø", part("watts"), (v) => `${num(v)} W`],
    ["Puls Ø", part("heartrate"), (v) => `${num(v)} bpm`],
    ["Trittfrequenz Ø", part("cadence"), (v) => `${num(v)} U/min`],
  ];
  $("tiles").replaceChildren(...values.filter(([, v]) => v !== null).map(([label, v, format]) => {
    const tile = el("div", undefined, "tile");
    tile.append(el("dt", label), el("dd", format(v), "big"));
    return tile;
  }));
}

function drawMini() {
  const s = detail.streams, mini = $("range-mini");
  const W = mini.parentElement.clientWidth || 300, H = 40, last = s.time.length - 1;
  const x = (i) => 7 + (i / Math.max(1, last)) * (W - 14); // 7 = halbe Griffbreite
  mini.setAttribute("width", W);
  mini.replaceChildren(vNode("rect", { class: "window", x: x(from), width: x(to) - x(from), y: 0, height: H }));
  const values = s.watts || s.heartrate || s.altitude;
  if (!values) return;
  const known = values.filter((v) => v !== null);
  const lo = Math.min(...known), hi = Math.max(...known, lo + 1);
  const points = values.map((v, i) => (v === null ? null : `${x(i)},${H - 2 - ((v - lo) / (hi - lo)) * (H - 6)}`));
  mini.append(vNode("polyline", { class: "line", points: points.filter(Boolean).join(" ") }));
}

function setRange(a, b) {
  const s = detail.streams, last = s.time.length - 1;
  const span = Math.min(MIN_POINTS, last);
  from = Math.max(0, Math.min(a, last - span));
  to = Math.min(last, Math.max(b, from + span));
  for (const [id, value] of [["range-from", from], ["range-to", to]]) {
    const input = $(id);
    input.max = last;
    input.value = value;
    input.setAttribute("aria-valuetext", clock(s.time[value]));
  }
  const whole = from === 0 && to === last;
  $("whole").disabled = whole;
  setMsg("range-text", whole ? "Ganze Fahrt · Griffe ziehen für einen Ausschnitt" : `${clock(s.time[from])} – ${clock(s.time[to])}`);
  drawMini();
  renderTiles();
  renderCourse();
  if (part) part.setLatLngs(whole ? [] : latlngs(from, to));
}

function renderZones() {
  const seconds = detail.ride[zoneSource];
  $("zones-card").hidden = false; // ohne Zonen steht der Grund in der Karte
  const max = Math.max(1, ...(seconds || []));
  $("zones").replaceChildren(...(seconds || []).map((value, i) => {
    const row = el("div", undefined, "zone-row");
    const bar = el("i", undefined, `p${i + 1}`);
    bar.style.width = `${(value / max) * 100}%`;
    const track = el("span");
    track.append(bar);
    row.append(el("span", `Z${i + 1}`), track, el("b", `${num(value / 60)} min`));
    return row;
  }));
  setMsg("zones-hint", seconds ? "" : zoneSource === "zone_secs" ? "Keine Leistungs-Zonen." : "Keine Puls-Zonen.");
}

function render() {
  const { ride, plan, streams, reason } = detail;
  document.title = ride.name || "Fahrt";
  $("title").textContent = ride.name || "Fahrt";
  const day = new Date(`${ride.date}T12:00:00`).toLocaleDateString("de-CH", { weekday: "short", day: "numeric", month: "long", year: "numeric" });
  setMsg("subtitle", [day, ride.indoor ? "drinnen" : "draussen", plan && `geplant: ${plan.title} (${clock(plan.minutes * 60)} h)`]
    .filter(Boolean).join(" · "));
  setMsg("page-msg", reason);
  $("reload").hidden = false;
  from = 0;
  to = streams.time ? streams.time.length - 1 : 0;
  renderRoute();
  $("course-card").hidden = !streams.time;
  if (streams.time) setRange(0, to);
  else renderTiles();
  renderZones();
}

async function load(reload = false) {
  setMsg("page-msg", "Lädt …");
  const path = `/api/velo/ride/${encodeURIComponent(rideId)}`;
  const { ok, data } = await api(reload ? "POST" : "GET", reload ? `${path}/reload` : path)
    .catch(() => ({ ok: false, data: {} }));
  if (!ok) {
    setMsg("page-msg", data.error || "Laden fehlgeschlagen.");
    return;
  }
  detail = data;
  render();
}

$("range-from").addEventListener("input", (e) => setRange(Math.min(Number(e.target.value), to - MIN_POINTS), to));
$("range-to").addEventListener("input", (e) => setRange(from, Math.max(Number(e.target.value), from + MIN_POINTS)));
$("whole").addEventListener("click", () => setRange(0, detail.streams.time.length - 1));
$("reload").addEventListener("click", () => load(true));
for (const button of document.querySelectorAll("#zone-source button")) {
  button.addEventListener("click", () => {
    zoneSource = button.dataset.source;
    for (const other of document.querySelectorAll("#zone-source button")) {
      other.setAttribute("aria-pressed", String(other === button));
    }
    renderZones();
  });
}
new ResizeObserver(() => { if (detail?.streams.time) drawMini(); }).observe($("range-mini").parentElement);
load();
