"use strict";

// Leerzustand ohne Profil (Heute, Training): neutrale Karte mit Weg zum Profil statt roter Fehlermeldung

function isMissingProfile(result) {
  return result.status === 404 && result.data.error === "kein Profil vorhanden";
}

function showProfileOnboarding(main, profileHref) {
  const card = document.createElement("section");
  card.className = "card onboarding";
  const title = document.createElement("h2");
  title.textContent = "Starte mit deinem Profil";
  const text = document.createElement("p");
  text.textContent = "Alter, Grösse, Gewicht und Ziel – daraus berechnet die App Training und Ernährung.";
  const action = Object.assign(document.createElement("a"), { className: "button primary", href: profileHref });
  action.textContent = "Profil anlegen";
  card.append(title, text, action);
  main.replaceChildren(...[...main.children].filter((child) => child.matches(".page-head")), card);
}
