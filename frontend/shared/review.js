"use strict";

// Check-in-Review einmal pro Seitenaufruf laden: Navigation (Zaehler) und Seite teilen sich die erste Antwort.
// Danach (z. B. nach dem Speichern) holt fetchReview() immer den frischen Stand.
const { firstReview, fetchReview } = (() => {
  const url = new URL("../api/review", document.currentScript.src);
  const request = async () => {
    const response = await fetch(url, { headers: { Accept: "application/json" } });
    const data = await response.json().catch(() => ({}));
    return { ok: response.ok, status: response.status, data };
  };
  const first = request();
  let used = false;
  return {
    firstReview: first,
    fetchReview() {
      if (used) return request();
      used = true;
      return first;
    },
  };
})();
