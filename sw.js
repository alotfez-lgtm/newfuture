const CACHE_NAME = 'nf-portfolio-v3';
const CORE_ASSETS = [
  '/newfuture/',
  '/newfuture/index.html',
  '/newfuture/styles.css?v=3',
  '/newfuture/data.js?v=3',
  '/newfuture/app.js?v=3',
  '/newfuture/manifest.json',
  '/newfuture/icon-192.png',
  '/newfuture/profile.jpg',
  '/newfuture/logo.png'
];

self.addEventListener('install', (event) => {
  event.waitUntil(
    caches.open(CACHE_NAME)
      .then((cache) => cache.addAll(CORE_ASSETS))
      .then(() => self.skipWaiting())
      .catch(() => {})
  );
});

self.addEventListener('activate', (event) => {
  event.waitUntil(
    caches.keys().then((keys) =>
      Promise.all(keys.filter((k) => k !== CACHE_NAME).map((k) => caches.delete(k)))
    ).then(() => self.clients.claim())
  );
});

self.addEventListener('fetch', (event) => {
  const req = event.request;
  if (req.method !== 'GET') return;
  const url = new URL(req.url);
  if (url.origin !== self.location.origin) return;

  // Network-first: always serve fresh content when online, fall back to cache offline
  event.respondWith(
    fetch(req)
      .then((res) => {
        if (res && res.ok) {
          const copy = res.clone();
          caches.open(CACHE_NAME).then((cache) => cache.put(req, copy)).catch(() => {});
        }
        return res;
      })
      .catch(() =>
        caches.match(req).then((cached) => {
          if (cached) return cached;
          if (req.mode === 'navigate') return caches.match('/newfuture/index.html');
          return undefined;
        })
      )
  );
});
