self.addEventListener('install', (event) => {
    self.skipWaiting();
});

self.addEventListener('activate', (event) => {
    event.waitUntil(clients.claim());
});

self.addEventListener('fetch', (event) => {
  // Mantém todas as requisições online em tempo real (ideal para financeiro/Pix)
    event.respondWith(fetch(event.request));
});

