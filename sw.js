const CACHE = 'pt-v10';
const ASSETS = ['./', './index.html', './privacy.html', './manifest.webmanifest',
  './icons/icon-192.png', './icons/icon-512.png', './icons/maskable-512.png'];
/* Recorded audio (audio/*.mp3) is not pre-cached: each file is cached the first time it plays. */
const AUDIO_CACHE = 'pt-audio';

self.addEventListener('install', e => {
  e.waitUntil(caches.open(CACHE).then(c => c.addAll(ASSETS)).then(() => self.skipWaiting()));
});
self.addEventListener('activate', e => {
  /* keep the audio cache across app updates so downloaded recordings survive */
  e.waitUntil(caches.keys().then(keys => Promise.all(keys.filter(k => k !== CACHE && k !== AUDIO_CACHE).map(k => caches.delete(k))))
    .then(() => self.clients.claim()));
});
self.addEventListener('fetch', e => {
  if (e.request.method !== 'GET') return;
  const url = new URL(e.request.url);
  if (url.origin === location.origin && /\/audio\/[^/]+\.mp3$/.test(url.pathname)) {
    /* cache only real files; a missing file answers 404 (never index.html) so the app falls back to the phone's voice */
    e.respondWith(caches.open(AUDIO_CACHE).then(c => c.match(url.pathname).then(hit => hit || fetch(e.request).then(res => {
      if (res.ok) c.put(url.pathname, res.clone());
      return res;
    }))).catch(() => new Response('', { status: 404 })));
    return;
  }
  e.respondWith(caches.match(e.request).then(hit => hit || fetch(e.request).then(res => {
    const copy = res.clone();
    caches.open(CACHE).then(c => c.put(e.request, copy));
    return res;
  }).catch(() => caches.match('./index.html'))));
});
