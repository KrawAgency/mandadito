// Guarda la app en el teléfono para que abra sin señal.
// - index.html: primero la red (4 s de espera), si no, la copia guardada.
// - Imágenes propias, tipografía y librerías: la copia guardada primero.
// - Firebase (datos) nunca pasa por aquí: index.html guarda su propia copia.
// Si cambias la lista de abajo, sube el número de VERSION.
const VERSION = 'mandadito-v1';
const PROPIOS = ['./', 'manifest.json', 'icon-192.png', 'logo-icono.png', 'logo-texto.png', 'logo-texto-claro.png'];
const SDK = 'https://www.gstatic.com/firebasejs/10.12.0/';
const EXTERNOS = [
  SDK + 'firebase-app.js', SDK + 'firebase-database.js', SDK + 'firebase-auth.js',
  'https://cdnjs.cloudflare.com/ajax/libs/Sortable/1.15.2/Sortable.min.js',
  'https://fonts.googleapis.com/css2?family=Nunito:wght@400;600;700;800;900&display=swap',
];
const HOSTS_COPIA = ['cdnjs.cloudflare.com', 'fonts.googleapis.com', 'fonts.gstatic.com'];

self.addEventListener('install', (e) => {
  self.skipWaiting();
  e.waitUntil(caches.open(VERSION).then((c) => Promise.all([
    c.addAll(PROPIOS),
    // Si una librería externa falla, la app se instala igual y se guarda después
    ...EXTERNOS.map((u) => fetch(u, { mode: 'cors' }).then((r) => r.ok && c.put(u, r)).catch(() => {})),
  ])));
});

self.addEventListener('activate', (e) => {
  e.waitUntil(caches.keys()
    .then((ks) => Promise.all(ks.filter((k) => k.startsWith('mandadito-') && k !== VERSION).map((k) => caches.delete(k))))
    .then(() => self.clients.claim()));
});

async function guardar(url, r) {
  if (r && (r.ok || r.type === 'opaque')) (await caches.open(VERSION)).put(url, r.clone());
  return r;
}

async function primeroRed(url) {
  const red = fetch(url, { cache: 'no-cache' }).then((r) => guardar(url, r));
  red.catch(() => {});
  const espera = new Promise((_, no) => setTimeout(() => no(new Error('lento')), 4000));
  try {
    return await Promise.race([red, espera]);
  } catch (err) {
    return (await caches.match(url, { ignoreSearch: true })) || red;
  }
}

async function primeroCopia(req) {
  const copia = await caches.match(req.url);
  return copia || guardar(req.url, await fetch(req));
}

self.addEventListener('fetch', (e) => {
  if (e.request.method !== 'GET') return;
  const u = new URL(e.request.url);
  if (u.origin === location.origin) {
    if (e.request.mode === 'navigate') e.respondWith(primeroRed(new URL('./', self.registration.scope).href));
    else e.respondWith(primeroCopia(e.request));
  } else if (HOSTS_COPIA.includes(u.hostname) || e.request.url.startsWith(SDK)) {
    e.respondWith(primeroCopia(e.request));
  }
});
