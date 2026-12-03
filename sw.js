// 奇跡の惑星：オフラインでも開けるようにするための仕組み（サービスワーカー）
// 版の番号は index.html の CHANGELOG で決める（登録するときに sw.js?v=番号 で渡される）。
// 番号が変わると、このファイルが新しいものとして入れ替わり、古い控えが消える。
const VERSION = 'kiseki-v' + (new URL(location).searchParams.get('v') || '0');
const FILES = ['./', './index.html', './manifest.webmanifest', './icons/icon-192.png', './icons/icon-512.png', './icons/apple-touch-icon.png'];

self.addEventListener('install', e => {
  e.waitUntil(caches.open(VERSION).then(c => c.addAll(FILES)).then(() => self.skipWaiting()));
});
self.addEventListener('activate', e => {
  e.waitUntil(caches.keys().then(ks => Promise.all(ks.filter(k => k !== VERSION).map(k => caches.delete(k)))).then(() => self.clients.claim()));
});
// まずネットから最新を取りにいき、つながらないときは保存しておいた版を出す
self.addEventListener('fetch', e => {
  if (e.request.method !== 'GET') return;
  e.respondWith(
    fetch(e.request).then(r => { const copy = r.clone(); caches.open(VERSION).then(c => c.put(e.request, copy)); return r; })
      .catch(() => caches.match(e.request).then(r => r || caches.match('./index.html')))
  );
});
