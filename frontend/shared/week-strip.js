"use strict";

// Gemeinsame Wochenleiste (Heute, Essen, Training). Stile: .week-strip in shared.css.
// days: [{ date: "YYYY-MM-DD", status, cycling, strength }]
// options: { selected, today, href(iso) oder onSelect(iso), statusNames }
const weekStrip = (() => {
  const ICONS = {
    cycling: '<circle cx="5.5" cy="17" r="3.5"/><circle cx="18.5" cy="17" r="3.5"/><path d="M5.5 17 9 9h6l3.5 8M9 9l3 8M14 6h2.5"/>',
    strength: '<path d="M6 8v8M18 8v8M3 10v4M21 10v4M6 12h12"/>',
  };
  const STATUS_MARKS = { done: "✓", modified: "✎", skipped: "✗" };
  const STATUS_NAMES = { done: "erledigt", modified: "angepasst", skipped: "abgesagt" };

  const span = (className, text) => Object.assign(document.createElement("span"), { className, textContent: text });

  return (days, { selected, today, href, onSelect, statusNames = STATUS_NAMES }) => {
    const strip = Object.assign(document.createElement("nav"), { className: "week-strip" });
    strip.setAttribute("aria-label", "Woche");
    for (const day of days) {
      const date = new Date(`${day.date}T12:00:00`);
      const link = Object.assign(document.createElement("a"), { href: href ? href(day.date) : "#" });
      if (onSelect) link.addEventListener("click", (event) => { event.preventDefault(); onSelect(day.date); });
      if (day.status === "done" || day.status === "modified") link.classList.add("done");
      if (day.status === "skipped") link.classList.add("skipped");
      if (day.date === today) link.classList.add("today");
      if (day.date === selected) link.setAttribute("aria-current", "date");
      const parts = [day.cycling && "cycling", day.strength && "strength"].filter(Boolean);
      link.setAttribute("aria-label", [
        date.toLocaleDateString("de-CH", { weekday: "long", day: "numeric", month: "long" }),
        day.cycling && "Rad", day.strength && "Kraft", statusNames[day.status],
      ].filter(Boolean).join(", "));

      const marks = span("marks", STATUS_MARKS[day.status] || "");
      for (const part of parts) {
        marks.insertAdjacentHTML("beforeend", `<svg viewBox="0 0 24 24" aria-hidden="true">${ICONS[part]}</svg>`);
      }
      link.append(span("dow", date.toLocaleDateString("de-CH", { weekday: "short" }).replace(".", "")),
        span("dom", String(date.getDate())), marks);
      strip.append(link);
    }
    return strip;
  };
})();
