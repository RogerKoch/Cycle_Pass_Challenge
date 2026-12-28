"use strict";

// Zeitraum-Schieber: Mini-Kurve ueber 12 Monate mit zwei Griffen, dazu Knoepfe. Liefert [von, bis] als ISO-Datum.

const R_DAYS = 365;    // Index 365 = heute
const R_MIN_SPAN = 14; // kleinster Ausschnitt in Tagen
const R_START = 42;    // Start ohne (genug) Programm: 6 Wochen

function rIso(index) {
  const d = new Date(`${localToday()}T12:00:00`);
  d.setDate(d.getDate() - (R_DAYS - index));
  return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`;
}

function rangeControl(onChange) {
  const inputs = [$("range-from"), $("range-to")];
  const chips = [...document.querySelectorAll("#range-chips button")];
  const mini = $("range-mini");
  let from = R_DAYS - R_START + 1, to = R_DAYS;
  let curve = [];
  let programStart = null;
  let initial = true; // beim ersten Laden gilt «Programm»

  const index = (iso) => R_DAYS - Math.round((chartTime(localToday()) - chartTime(iso)) / DAY_MS);
  const chipFrom = (chip) => {
    if (chip.dataset.days) return R_DAYS - Number(chip.dataset.days) + 1;
    return programStart === null ? null : Math.max(0, index(programStart));
  };

  function draw() {
    const W = mini.parentElement.clientWidth || 300, H = 40;
    const x = (i) => 7 + (i / R_DAYS) * (W - 14); // 7 = halbe Griffbreite
    mini.setAttribute("width", W);
    mini.replaceChildren(vNode("rect", { class: "window", x: x(from), width: x(to) - x(from), y: 0, height: H }));
    if (curve.length > 1) {
      const max = Math.max(1, ...curve.map((p) => p.value));
      const points = curve.map((p) => `${x(Math.max(0, index(p.date)))},${H - 2 - (p.value / max) * (H - 6)}`);
      mini.append(vNode("polyline", { class: "line", points: points.join(" ") }));
    }
  }

  function update() {
    inputs.forEach((input, i) => {
      const value = i ? to : from;
      input.value = value;
      input.setAttribute("aria-valuetext", chartDate(rIso(value)));
    });
    for (const chip of chips) {
      const start = chipFrom(chip);
      chip.disabled = start === null || start > R_DAYS - R_MIN_SPAN + 1;
      chip.setAttribute("aria-pressed", String(to === R_DAYS && from === start));
    }
    $("range-text").textContent = `${chartDate(rIso(from))} – ${chartDate(rIso(to))}`;
    draw();
  }

  function set(a, b) {
    from = a;
    to = b;
    update();
    onChange(rIso(from), rIso(to));
  }

  inputs[0].addEventListener("input", () => set(Math.min(Number(inputs[0].value), to - R_MIN_SPAN + 1), to));
  inputs[1].addEventListener("input", () => set(from, Math.max(Number(inputs[1].value), from + R_MIN_SPAN - 1)));
  for (const chip of chips) chip.addEventListener("click", () => set(chipFrom(chip), R_DAYS));
  new ResizeObserver(draw).observe(mini.parentElement);

  return {
    selected: () => [rIso(from), rIso(to)],
    setData(points, program) {
      curve = points;
      programStart = program;
      const start = chipFrom(chips.find((chip) => !chip.dataset.days));
      if (initial && start !== null && start <= R_DAYS - R_MIN_SPAN + 1) from = start;
      initial = false;
      update();
    },
  };
}
