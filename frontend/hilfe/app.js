"use strict";

const MARKED_URL = "https://cdn.jsdelivr.net/npm/marked@12.0.2/marked.min.js";

function loadMarked() {
  return new Promise((resolve, reject) => {
    const script = document.createElement("script");
    script.src = MARKED_URL;
    script.onload = resolve;
    script.onerror = () => reject(new Error("Darstellung konnte nicht geladen werden"));
    document.head.append(script);
  });
}

// Ein <p>, das nur einen Anker <a id> enthaelt
const anchorOf = (node) => (node.tagName === "P" && !node.textContent.trim() ? node.querySelector("a[id]") : null);

function foldCard(heading, id, className) {
  const card = Object.assign(document.createElement("details"), { id, className });
  const summary = document.createElement("summary");
  summary.append(Object.assign(document.createElement("span"), { innerHTML: heading.innerHTML }));
  card.append(summary);
  return card;
}

// Jedes Kapitel (h2) wird eine aufklappbare Karte, bei den Begriffen zusaetzlich jeder Begriff (h3)
function groupIntoCards(content) {
  let chapter = null;
  let term = null;
  let anchor = null;
  const nodes = [...content.children];
  content.replaceChildren();
  for (const node of nodes) {
    if (anchorOf(node)) {
      anchor = node;
      continue;
    }
    const startsTerm = node.tagName === "H3" && chapter?.id === "begriffe";
    if (node.tagName === "H2") {
      chapter = foldCard(node, anchor ? anchorOf(anchor).id : "", "card fold");
      term = null;
      content.append(chapter);
    } else if (startsTerm) {
      term = foldCard(node, anchor ? anchorOf(anchor).id : "", "fold term");
      chapter.append(term);
    } else {
      (term || chapter || content).append(...(anchor ? [anchor, node] : [node]));
    }
    anchor = null;
  }
}

// Karte(n) um das Sprungziel aufklappen und hinscrollen
function jump(id) {
  const target = id && document.getElementById(id);
  if (!target) return;
  for (let card = target.closest("details"); card; card = card.parentElement.closest("details")) card.open = true;
  target.scrollIntoView();
}

async function render() {
  const content = document.getElementById("content");
  try {
    const [text] = await Promise.all([fetch("inhalt.md").then((r) => r.text()), loadMarked()]);
    content.innerHTML = marked.parse(text);
    groupIntoCards(content);
    // Anker (#ftp usw.) erst nach dem Rendern vorhanden
    jump(location.hash.slice(1));
  } catch (error) {
    content.innerHTML = "";
    content.append(Object.assign(document.createElement("p"), { className: "msg", textContent: error.message }));
  }
}

window.addEventListener("hashchange", () => jump(location.hash.slice(1)));
// auch beim zweiten Klick auf denselben Link (dann gibt es kein hashchange)
document.getElementById("content").addEventListener("click", (event) => {
  const link = event.target.closest('a[href^="#"]');
  if (link && link.hash === location.hash) jump(link.hash.slice(1));
});

render();
