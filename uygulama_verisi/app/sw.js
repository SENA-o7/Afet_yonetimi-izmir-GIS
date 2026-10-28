// Service worker: uygulama dosyalarini telefona kaydeder; internet kesilince bile acilir.
const SURUM = "guvenli-rota-v3";
const DOSYALAR = ["./", "index.html", "stil.css", "uygulama.js", "rota.js", "plan.js", "grafik.js", "manifest.webmanifest",
  "ikon-192.png", "ikon-512.png", "lib/leaflet.js", "lib/leaflet.css",
  "data/graf_yaya.json", "data/graf_arac.json", "data/hedefler.json", "data/mahalleler.json",
  "data/risk_deprem.json", "data/risk_deprem.png", "data/nufus_arac.json", "data/analiz.json"];

self.addEventListener("install", e => e.waitUntil(caches.open(SURUM).then(c => c.addAll(DOSYALAR))));
self.addEventListener("activate", e => e.waitUntil(
  caches.keys().then(k => Promise.all(k.filter(x => x !== SURUM).map(x => caches.delete(x))))));
// once onbellek; harita karolari gibi disaridan gelenler icin ag (yoksa sessizce bos)
self.addEventListener("fetch", e => e.respondWith(
  caches.match(e.request).then(r => r || fetch(e.request).catch(() => new Response("", { status: 504 })))));
