"use strict";

// Gemeinsame Diagramme (Heute, Essen, Training). Stile: .profile und .ring in shared.css.
const { profileBars, kcalRing, WORK_PCT } = (() => {
  const WORK_PCT = 76; // ab Tempo gilt ein Abschnitt als Arbeit

  // Intensitaetsprofil: Breite = Dauer, Hoehe = %FTP (Ramp-Test ohne Vorgabe: keins)
  function profileBars(segments) {
    // ein einzelner Block (z.B. Rekom) sagt nichts aus
    if (segments.length < 2 || segments.some((s) => s.pct_ftp_low === null)) return null;
    const mid = (s) => (s.pct_ftp_low + s.pct_ftp_high) / 2;
    const scale = Math.max(100, ...segments.map(mid));
    const box = Object.assign(document.createElement("div"), { className: "profile" });
    box.setAttribute("role", "img");
    box.setAttribute("aria-label", "Intensitätsprofil der Einheit");
    for (const s of segments) {
      const bar = document.createElement("span");
      if (s.pct_ftp_high >= WORK_PCT) bar.className = "work";
      bar.style.cssText = `flex: ${s.minutes} 1 0; height: ${Math.round((mid(s) / scale) * 100)}%`;
      box.append(bar);
    }
    return box;
  }

  function svg(tag, attrs = {}, text) {
    const node = document.createElementNS("http://www.w3.org/2000/svg", tag);
    for (const [key, value] of Object.entries(attrs)) node.setAttribute(key, value);
    if (text !== undefined) node.textContent = text;
    return node;
  }

  // Ring: gegessen gegen Soll, in der Mitte der Rest
  function kcalRing(eaten, target) {
    const left = Math.round(target - eaten);
    const label = left >= 0 ? "kcal übrig" : "kcal drüber";
    const length = 2 * Math.PI * 44;
    const share = target > 0 ? Math.min(1, eaten / target) : 0;
    const ring = svg("svg", { class: left < 0 ? "ring over" : "ring", viewBox: "0 0 104 104", role: "img",
      "aria-label": `${Math.round(eaten)} von ${Math.round(target)} kcal, ${Math.abs(left)} ${label}` });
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

  return { profileBars, kcalRing, WORK_PCT };
})();
