"use strict";

// Gemeinsame Navigation. Seite markiert sich mit <body data-nav="<key>">.
// Links relativ zum Prefix (Server haengt unter /cpc/), daher Basis aus der eigenen Script-URL.
(() => {
  const base = new URL("../", document.currentScript.src);

  const ICONS = {
    heute: '<circle cx="12" cy="12" r="4"/><path d="M12 3v2M12 19v2M3 12h2M19 12h2M5.6 5.6l1.4 1.4M17 17l1.4 1.4M5.6 18.4 7 17M17 7l1.4-1.4"/>',
    training: '<circle cx="5.5" cy="17" r="3.5"/><circle cx="18.5" cy="17" r="3.5"/><path d="M5.5 17 9 9h6l3.5 8M9 9l3 8M14 6h2.5"/>',
    velo: '<path d="M4 18a9 9 0 1 1 16 0M12 14l4-5M12 14h.01"/>',
    ernaehrung: '<path d="M12 7c-2-2-6-1-6 4 0 4 3 8 6 8s6-4 6-8c0-5-4-6-6-4zM12 7c0-2 1-3 3-4"/>',
    checkins: '<path d="M4 19V5M4 19h16M8 15l3-4 3 2 4-6"/>',
    paesse: '<path d="M3 19 9 7l4 7 2-3 6 8zM7.5 10l1.5 1.5L10.5 10"/>',
    profil: '<circle cx="12" cy="8" r="4"/><path d="M4 21c0-4 3.5-6.5 8-6.5s8 2.5 8 6.5"/>',
    mehr: '<path d="M5 12h.01M12 12h.01M19 12h.01" stroke-width="3"/>',
    hilfe: '<circle cx="12" cy="12" r="9"/><path d="M9.5 9.5a2.5 2.5 0 1 1 3.5 2.3c-.7.4-1 1-1 1.7M12 17h.01"/>',
  };

  const ITEMS = [
    { key: "heute", label: "Heute", path: "" },
    { key: "training", label: "Training", path: "training/" },
    { key: "velo", label: "Velo", path: "velo/" },
    { key: "ernaehrung", label: "Essen", path: "ernaehrung/" },
    { key: "checkins", label: "Check-in", path: "checkins/" },
    { key: "paesse", label: "Pässe", path: "passuebersicht/", more: true },
    { key: "profil", label: "Profil", path: "profil/", more: true },
    { key: "hilfe", label: "Hilfe", path: "hilfe/", more: true },
  ];

  const active = document.body.dataset.nav;
  const nav = document.createElement("nav");
  nav.className = "nav";
  nav.setAttribute("aria-label", "Hauptnavigation");

  const brand = document.createElement("a");
  brand.className = "nav-brand";
  brand.href = new URL("", base).href;
  brand.textContent = "CPC";
  nav.append(brand);

  const fill = (node, icon, label) => {
    node.innerHTML = `<svg viewBox="0 0 24 24" aria-hidden="true">${ICONS[icon]}</svg>`;
    node.append(Object.assign(document.createElement("span"), { textContent: label }));
    return node;
  };
  const navLink = (item) => {
    const link = Object.assign(document.createElement("a"), { className: "nav-item", href: new URL(item.path, base).href });
    if (item.key === active) link.setAttribute("aria-current", "page");
    return fill(link, item.key, item.label);
  };
  const logoutForm = (className) => {
    const form = Object.assign(document.createElement("form"), { className, method: "post", action: new URL("logout", base).href });
    form.append(Object.assign(document.createElement("button"), { type: "submit", textContent: "Abmelden" }));
    // Offline-Cache enthaelt persoenliche Daten: vor dem Abmelden leeren
    form.addEventListener("submit", async (event) => {
      if (!("caches" in window)) return;
      event.preventDefault();
      await Promise.all((await caches.keys()).map((key) => caches.delete(key))).catch(() => {});
      form.submit();
    });
    return form;
  };

  // Mobil: Eintraege mit `more` und Abmelden liegen im Blatt "Mehr"; die Desktop-Seitenleiste zeigt alle
  const sheet = Object.assign(document.createElement("dialog"), { className: "sheet more-sheet" });
  const head = Object.assign(document.createElement("div"), { className: "sheet-head" });
  const close = Object.assign(document.createElement("button"), { type: "button", className: "icon-btn", textContent: "✕" });
  close.setAttribute("aria-label", "Schliessen");
  close.addEventListener("click", () => sheet.close());
  head.append(close, Object.assign(document.createElement("h2"), { textContent: "Mehr" }));
  sheet.append(head);
  sheet.addEventListener("click", (event) => { if (event.target === sheet) sheet.close(); }); // Tipp neben das Blatt

  for (const item of ITEMS) {
    const link = navLink(item);
    if (item.more) {
      link.classList.add("in-more");
      sheet.append(navLink(item));
    }
    nav.append(link);
  }
  sheet.append(logoutForm("more-logout"));

  const more = fill(Object.assign(document.createElement("button"), { type: "button", className: "nav-item nav-more" }), "mehr", "Mehr");
  if (ITEMS.some((item) => item.more && item.key === active)) more.setAttribute("aria-current", "page");
  more.addEventListener("click", () => sheet.showModal());
  nav.append(more, logoutForm("nav-logout"));

  document.body.prepend(nav);
  document.body.append(sheet);

  // Offline: Service Worker liefert den zuletzt geladenen Stand, Banner macht das sichtbar
  const offline = Object.assign(document.createElement("p"), {
    className: "offline-banner", hidden: navigator.onLine, textContent: "Offline – du siehst den zuletzt geladenen Stand.",
  });
  offline.setAttribute("role", "status");
  (document.querySelector("main") || document.body).prepend(offline);
  window.addEventListener("offline", () => { offline.hidden = false; });
  window.addEventListener("online", () => { offline.hidden = true; });
  if ("serviceWorker" in navigator) {
    navigator.serviceWorker.addEventListener("message", (event) => {
      if (event.data && event.data.type === "offline") offline.hidden = false;
    });
    navigator.serviceWorker.register(new URL("sw.js", base)).catch(() => {}); // ohne SW laeuft die App normal
  }

  // Offene Review-Hinweise (Check-in faellig, FTP-Test, Benchmark ...) als Zaehler am Check-ins-Eintrag,
  // damit sie auch auf dem Handy (Tab-Leiste) auffallen
  const checkinsLink = nav.querySelector('a[href$="checkins/"]');
  firstReview
    .then(({ ok, data }) => {
      const review = ok ? data : null;
      // Laeufer haben keinen Radplan: Velo und Paesse ausblenden (Paesse steht auch im Blatt "Mehr")
      if (review && review.summary.sport === "running") {
        document.querySelectorAll('a.nav-item[href$="velo/"], a.nav-item[href$="passuebersicht/"]').forEach((link) => link.remove());
      }
      const count = review ? review.findings.length : 0;
      if (!count || !checkinsLink) return;
      const urgent = review.findings.some((f) => f.severity === "alert");
      const badge = Object.assign(document.createElement("span"), { className: `nav-badge${urgent ? " alert" : ""}`, textContent: String(count) });
      badge.setAttribute("aria-label", `${count} offene Hinweise`);
      checkinsLink.append(badge);
    })
    .catch(() => {}); // Badge ist nur ein Hinweis
})();
