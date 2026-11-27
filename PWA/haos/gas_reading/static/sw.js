const CACHE = 'gas-shell-v6';
const SHELL = ['/', '/style.css', '/app.js', '/manifest.webmanifest', '/shinshin-large-180.png?v=2', '/shinshin-large-192.png?v=2', '/shinshin-large-512.png?v=2', '/gas_diy_s.gif'];
self.addEventListener('install', event => event.waitUntil(caches.open(CACHE).then(cache => cache.addAll(SHELL))));
self.addEventListener('activate', event => event.waitUntil(caches.keys().then(keys => Promise.all(keys.filter(key => key !== CACHE).map(key => caches.delete(key))))));
self.addEventListener('fetch', event => { if (event.request.method !== 'GET' || new URL(event.request.url).pathname.startsWith('/api/')) return; event.respondWith(fetch(event.request).catch(() => caches.match(event.request))); });
