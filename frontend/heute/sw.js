"use strict";

// Service Worker: zuerst Netz, ohne Netz der zuletzt geladene Stand aus dem Cache (nur lesen).
// Schreibende Anfragen (POST/PUT/PATCH/DELETE) und Login/Logout laufen nie ueber den Cache.
const CACHE = "cpc-v1";
const OFFLINE_PAGE = `<!doctype html><html lang="de"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1"><title>Offline</title></head>
<body style="font: 16px system-ui, sans-serif; max-width: 320px; margin: 15vh auto; padding: 0 16px;">
<h1>Offline</h1><p>Diese Seite wurde noch nie geladen und ist ohne Netz nicht verfügbar.</p></body></html>`;

self.addEventListener("install", () => self.skipWaiting());

self.addEventListener("activate", (event) => {
  event.waitUntil((async () => {
    for (const key of await caches.keys()) if (key !== CACHE) await caches.delete(key);
    await self.clients.claim();
  })());
});

function cacheable(request) {
  const url = new URL(request.url);
  return request.method === "GET" && url.origin === self.location.origin && !/\/(login|logout)$/.test(url.pathname);
}

async function notifyOffline() {
  for (const client of await self.clients.matchAll()) client.postMessage({ type: "offline" });
}

async function networkFirst(request) {
  const cache = await caches.open(CACHE);
  try {
    const response = await fetch(request);
    if (response.ok && !response.redirected && response.type === "basic") await cache.put(request, response.clone());
    return response;
  } catch (error) {
    notifyOffline();
    const cached = await cache.match(request);
    if (cached) return cached;
    if (request.mode === "navigate") return new Response(OFFLINE_PAGE, { headers: { "Content-Type": "text/html; charset=utf-8" } });
    throw error;
  }
}

self.addEventListener("fetch", (event) => {
  if (cacheable(event.request)) event.respondWith(networkFirst(event.request));
});
