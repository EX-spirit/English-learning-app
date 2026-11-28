const CACHE_NAME = "testweave-knowledge-v8";
const APP_SHELL = [
  "./",
  "./index.html",
  "./styles.css",
  "./manifest.webmanifest",
  "./icons/icon.svg",
  "./icons/icon-192.png",
  "./icons/icon-512.png",
  "./js/app.js",
  "./js/ai.js",
  "./js/analysis-client.js",
  "./js/analyzer.js",
  "./js/asset-references.js",
  "./js/code-analyzer.js",
  "./js/db.js",
  "./js/diff.js",
  "./js/knowledge-categories.js",
  "./js/limits.js",
  "./js/log-baseline.js",
  "./js/log-worker.js",
  "./js/parser.js",
  "./js/retrieval.js",
  "./js/rules.js",
  "./js/seed.js",
  "./js/storage.js",
  "./js/zip.js",
];

self.addEventListener("install", (event) => {
  event.waitUntil(
    caches.open(CACHE_NAME)
      .then((cache) => cache.addAll(APP_SHELL))
      .then(() => self.skipWaiting()),
  );
});

self.addEventListener("activate", (event) => {
  event.waitUntil(
    caches.keys()
      .then((keys) => Promise.all(keys.filter((key) => key !== CACHE_NAME).map((key) => caches.delete(key))))
      .then(() => self.clients.claim()),
  );
});

async function networkFirst(request) {
  const cache = await caches.open(CACHE_NAME);
  try {
    const response = await fetch(request);
    if (response && response.status === 200 && !response.headers.has("Content-Range")) {
      await cache.put(request, response.clone());
    }
    return response;
  } catch (error) {
    const cached = await cache.match(request, { ignoreSearch: request.mode === "navigate" });
    if (cached) return cached;
    if (request.mode === "navigate") {
      const shell = await cache.match("./index.html");
      if (shell) return shell;
    }
    throw error;
  }
}

async function cacheFirst(request) {
  const cached = await caches.match(request);
  if (cached) return cached;
  const response = await fetch(request);
  if (response && response.status === 200 && !response.headers.has("Content-Range")) {
    const cache = await caches.open(CACHE_NAME);
    await cache.put(request, response.clone());
  }
  return response;
}

self.addEventListener("fetch", (event) => {
  const request = event.request;
  if (request.method !== "GET" || !request.url.startsWith(`${self.location.origin}/`)) return;
  const isDocument = request.mode === "navigate" || request.destination === "document";
  const isRuntimeAsset = ["script", "style", "manifest", "worker"].includes(request.destination);
  event.respondWith(isDocument || isRuntimeAsset ? networkFirst(request) : cacheFirst(request));
});
