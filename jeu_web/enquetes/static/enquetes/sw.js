// Service worker (US-H3.31, P-18) : pages déjà vues relisibles sans réseau.
// Aucune progression hors SQLite (G19) : les envois (POST) ne sont ni mis en cache ni rejoués ; hors ligne, on relit
// seulement. Servi à la racine par la vue `service_worker`, qui remplace VERSION et HORS_LIGNE.
"use strict";
const VERSION = "__VERSION__";
const STATIQUE = "statique-" + VERSION;
const PAGES = "pages-" + VERSION;
const HORS_LIGNE = "__HORS_LIGNE__";
const EXCLUS = ["/compte/", "/admin/", "/i18n/", "/sw.js"];

self.addEventListener("install", (e) => {
  e.waitUntil(caches.open(PAGES).then((c) => c.add(HORS_LIGNE)).then(() => self.skipWaiting()));
});

self.addEventListener("activate", (e) => {
  e.waitUntil(caches.keys()
    .then((cles) => Promise.all(cles.filter((k) => k !== STATIQUE && k !== PAGES).map((k) => caches.delete(k))))
    .then(() => self.clients.claim()));
});

self.addEventListener("fetch", (e) => {
  const request = e.request;
  if (request.method !== "GET") return;
  const url = new URL(request.url);
  if (url.origin !== self.location.origin || EXCLUS.some((p) => url.pathname.startsWith(p))) return;
  if (url.pathname.startsWith("/static/")) {  // fichiers versionnés (?v=empreinte) : le cache d'abord
    e.respondWith(caches.open(STATIQUE).then(async (c) => (await c.match(request)) || fetch(request).then((r) => {
      if (r.ok) c.put(request, r.clone());
      return r;
    })));
    return;
  }
  const manifeste = url.pathname === "/manifest.webmanifest";
  if (request.headers.get("HX-Request") || (request.mode !== "navigate" && !manifeste)) return;  // fragments htmx : en ligne
  e.respondWith(fetch(request).then((r) => {  // le réseau d'abord, la copie vue en dernier recours
    if (r.ok && !r.redirected) {
      const copie = r.clone();
      caches.open(PAGES).then((c) => c.put(request, copie));
    }
    return r;
  }).catch(async () => (await caches.match(request)) || (await caches.match(HORS_LIGNE))));
});
