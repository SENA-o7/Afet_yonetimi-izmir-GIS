// Afet Erisim Karar Destek - arayuz
// Akis: giris (rol) -> bolge secimi -> alt menu: Rota (vatandas) | Plan (belediye) | Analiz | Olaylar
//   Rota:   konum -> secili mod ve senaryoda rota (yesil) + karsilastirma icin en kisa rota (gri kesikli)
//   Plan:   afet turu -> %X bugun / %Y afet sonrasi / %Z plan ile; yol guclendirme, gecici saglik noktasi, oneri
//   Analiz: bugun / afet sonrasi / plan (gelecek) grafikleri, 2020 depremi, yesil alan erisimi
//   Olaylar: 2020 depremi kayitlari + belediyenin yeni olay kayitlari ("yol kapandi" -> Plan'da senaryo)
"use strict";
const durum = { sayfa: "rota", mod: "toplanma", sen: "guvenli", konum: null, tehlike: "deprem", arac: null,
  olayKonumBekle: false, olayKonum: null };
let G = {}, H = {}, hedef = {}, katman = {}, NUF = null, ANALIZ = null, kullanici = null;
let hastaneDugum = [], adaylar = [], dugumMahalle = new Map();
const planlar = {};
const $ = s => document.querySelector(s), $$ = s => document.querySelectorAll(s);
const css = v => getComputedStyle(document.documentElement).getPropertyValue(v).trim();
const TEHLIKE_AD = { deprem: "Deprem", sel: "Sel", heyelan: "Heyelan", olay: "Kayıtlı olay" };

// tarayici deposu; gizli pencere vb. durumlarda hata verebilir -> sessizce gec
const sakla = {
  oku(k) { try { return JSON.parse(localStorage.getItem(k)); } catch { return null; } },
  yaz(k, v) { try { v == null ? localStorage.removeItem(k) : localStorage.setItem(k, JSON.stringify(v)); } catch { /* depolama kapali */ } },
};

// ================================================================ HARITA
// telefonda iki parmakla yakinlastirilir; +/- dugmeleri kapali
const harita = L.map("harita", { zoomControl: false, preferCanvas: true }).setView([38.468, 27.175], 14);
// Android WebView haritayi ekran boyutu belli olmadan (0x0) baslatabiliyor; kutu boyutu degisince Leaflet'e bildir
new ResizeObserver(() => harita.invalidateSize()).observe(harita.getContainer());
L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png",
  { maxZoom: 19, attribution: "© OpenStreetMap katkıcıları" }).addTo(harita);
// her sayfanin kendi katman grubu; sayfa degisince yalnizca o grup gorunur
const cizim = { plan: L.layerGroup(), alt: L.layerGroup() };
const grup = { rota: L.layerGroup().addTo(harita), plan: L.layerGroup([cizim.plan, cizim.alt]), olay: L.layerGroup() };
const ikon = {
  hastane: L.divIcon({ className: "", html: '<div class="hastane-ikon">✚</div>', iconSize: [22, 22], iconAnchor: [11, 11] }),
  nokta: L.divIcon({ className: "", html: '<div class="nokta-ikon">⛑</div>', iconSize: [26, 26], iconAnchor: [13, 13] }),
  olay: e => L.divIcon({ className: "", html: `<div class="olay-ikon">${e}</div>`, iconSize: [22, 22], iconAnchor: [11, 11] }),
};

function baglantiGoster() {
  const r = $("#baglanti");
  r.textContent = navigator.onLine ? "Çevrimiçi" : "Çevrimdışı";
  r.title = navigator.onLine ? "" : "İnternet yok - rota ve analizler yine çalışır";
  r.classList.toggle("cevrimdisi", !navigator.onLine);
}
addEventListener("online", baglantiGoster); addEventListener("offline", baglantiGoster); baglantiGoster();

// ================================================================ GIRIS VE BOLGE SECIMI
const ILLER = ["Adana", "Adıyaman", "Afyonkarahisar", "Ağrı", "Aksaray", "Amasya", "Ankara", "Antalya", "Ardahan", "Artvin",
  "Aydın", "Balıkesir", "Bartın", "Batman", "Bayburt", "Bilecik", "Bingöl", "Bitlis", "Bolu", "Burdur", "Bursa", "Çanakkale",
  "Çankırı", "Çorum", "Denizli", "Diyarbakır", "Düzce", "Edirne", "Elazığ", "Erzincan", "Erzurum", "Eskişehir", "Gaziantep",
  "Giresun", "Gümüşhane", "Hakkari", "Hatay", "Iğdır", "Isparta", "İstanbul", "İzmir", "Kahramanmaraş", "Karabük", "Karaman",
  "Kars", "Kastamonu", "Kayseri", "Kilis", "Kırıkkale", "Kırklareli", "Kırşehir", "Kocaeli", "Konya", "Kütahya", "Malatya",
  "Manisa", "Mardin", "Mersin", "Muğla", "Muş", "Nevşehir", "Niğde", "Ordu", "Osmaniye", "Rize", "Sakarya", "Samsun",
  "Şanlıurfa", "Siirt", "Sinop", "Sivas", "Şırnak", "Tekirdağ", "Tokat", "Trabzon", "Tunceli", "Uşak", "Van", "Yalova",
  "Yozgat", "Zonguldak"];
const IZMIR = ["Aliağa", "Balçova", "Bayındır", "Bayraklı", "Bergama", "Beydağ", "Bornova", "Buca", "Çeşme", "Çiğli", "Dikili",
  "Foça", "Gaziemir", "Güzelbahçe", "Karabağlar", "Karaburun", "Karşıyaka", "Kemalpaşa", "Kınık", "Kiraz", "Konak", "Menderes",
  "Menemen", "Narlıdere", "Ödemiş", "Seferihisar", "Selçuk", "Tire", "Torbalı", "Urla"];
const HAZIR = { "İzmir": ["Bayraklı"] };          // verisi hazir bolgeler

$("#ilSec").innerHTML = ILLER.map(il => `<option ${HAZIR[il] ? "" : "disabled"} ${il === "İzmir" ? "selected" : ""}>${il}${HAZIR[il] ? "" : " (yakında)"}</option>`).join("");
function ilceDoldur() {
  const il = $("#ilSec").value, liste = il === "İzmir" ? IZMIR : [];
  $("#ilceSec").innerHTML = liste.map(c => `<option ${(HAZIR[il] || []).includes(c) ? "" : "disabled"} ${c === "Bayraklı" ? "selected" : ""}>${c}${(HAZIR[il] || []).includes(c) ? "" : " (yakında)"}</option>`).join("");
}
$("#ilSec").onchange = ilceDoldur; ilceDoldur();

$("#girisForm").onsubmit = e => {
  e.preventDefault();
  const ad = $("#girisAd").value.trim(); if (!ad) return;
  sakla.yaz("kullanici", { ad, rol: document.querySelector("[name=rol]:checked").value });
  ekranAkisi();
};
$("#yerForm").onsubmit = e => { e.preventDefault(); sakla.yaz("yer", { il: $("#ilSec").value, ilce: $("#ilceSec").value }); ekranAkisi(); };
$("#kullaniciDugme").onclick = () => { $("#kullaniciMenu").hidden = !$("#kullaniciMenu").hidden; };
$("#kullaniciMenu").onclick = e => {
  const islem = e.target.dataset.islem; $("#kullaniciMenu").hidden = true;
  if (islem === "cikis") sakla.yaz("kullanici", null);
  if (islem === "bolge") sakla.yaz("yer", null);
  ekranAkisi();
};

const yetkili = () => kullanici?.rol === "belediye";
function ekranAkisi() {
  kullanici = sakla.oku("kullanici");
  const yer = sakla.oku("yer");
  $("#giris").hidden = !!kullanici;
  $("#yerSec").hidden = !kullanici || !!yer;
  if (kullanici) $("#kullaniciDugme").textContent = (yetkili() ? "🏛 " : "👤 ") + kullanici.ad;
  if (yer) $("#yerAdi").textContent = `${yer.il} · ${yer.ilce}`;
  $$(".kilit").forEach(k => k.hidden = yetkili());
  $$(".yetkili").forEach(k => k.hidden = !yetkili());
  if (G.arac) sayfaAc(durum.sayfa);
}

// ================================================================ VERI
const oku = f => fetch("data/" + f).then(r => r.json());
Promise.all(["graf_yaya.json", "graf_arac.json", "hedefler.json", "mahalleler.json", "risk_deprem.json", "nufus_arac.json", "analiz.json"].map(oku))
  .then(([gy, ga, h, mah, risk, nuf, analiz]) => {
    G.yaya = Rota.grafHazirla(gy, "yaya");
    G.arac = Rota.grafHazirla(ga, "arac");
    H = h; NUF = nuf; ANALIZ = analiz;
    // hedefler en yakin dugume baglanir; "kapanma" senaryosunda riskli toplanma alanlari devre disi
    hedef = {
      toplanma: Rota.hedefHaritasi(G.yaya, H.toplanma),
      toplanmaGuvenli: Rota.hedefHaritasi(G.yaya, H.toplanma, t => t.guvenli === 1),
      hastane: Rota.hedefHaritasi(G.arac, H.hastane),
    };
    hastaneDugum = [...hedef.hastane.keys()];
    // gecici saglik noktasi adaylari: guvenli toplanma alanlari (acik alan, bilinen adres)
    adaylar = H.toplanma.filter(t => t.guvenli === 1)
      .map(t => ({ ad: t.ad, k: t.k, dugum: Rota.enYakinDugum(G.arac, t.k[0], t.k[1]).dugum }));
    for (const [d, m] of NUF.kayit) dugumMahalle.set(d, NUF.mahalle[m]);

    katman.risk = L.imageOverlay("data/risk_deprem.png", risk.sinir, { opacity: 0.7 }).addTo(harita);
    L.geoJSON(mah, { style: { color: "#111", weight: 1.2, fill: false, interactive: false } }).addTo(harita);
    for (const t of H.toplanma)
      L.circleMarker(t.k, { radius: 5, color: "#fff", weight: 1, fillColor: t.guvenli ? "#16a34a" : "#dc2626", fillOpacity: 1 })
        .bindPopup(`<b>${Grafik.kacis(t.ad)}</b><br>Konum riski: ${t.risk.toFixed(2)}${t.guvenli ? "" : "<br><b>Riskli alan</b>"}`).addTo(grup.rota);
    for (const t of H.hastane) L.marker(t.k, { icon: ikon.hastane }).bindPopup(`<b>${Grafik.kacis(t.ad)}</b><br>Acil servis`).addTo(harita);
    $("#yukleniyor").hidden = true;
    adrestenBaslat();
    ekranAkisi();
  })
  .catch(e => { $("#yukleniyor").innerHTML = "<div>Veri yüklenemedi: " + e + "</div>"; });

// ================================================================ SAYFALAR
$$("#altMenu button").forEach(b => b.onclick = () => sayfaAc(b.dataset.git));
function sayfaAc(ad) {
  durum.sayfa = ad; aracSec(null);
  $$("[data-sayfa]").forEach(s => s.hidden = s.dataset.sayfa !== ad);
  $$("#altMenu button").forEach(b => b.classList.toggle("secili", b.dataset.git === ad));
  for (const k of ["rota", "plan", "olay"]) k === ad ? harita.addLayer(grup[k]) : harita.removeLayer(grup[k]);
  document.body.classList.toggle("tam", ad === "analiz");      // grafikler icin panel tam ekran
  $("#riskDugme").hidden = ad === "analiz";
  if (!G.arac) return;
  if (ad === "plan" && yetkili()) planGoster();
  if (ad === "analiz") analizGoster();
  if (ad === "olay") olayGoster();
  $("#panel").scrollTop = 0;
}

$("#riskDugme").onclick = e => {
  const acik = e.target.getAttribute("aria-pressed") !== "true";
  e.target.setAttribute("aria-pressed", acik); acik ? katman.risk.addTo(harita) : katman.risk.remove();
};

harita.on("click", e => {
  const { lat, lng } = e.latlng;
  if (durum.sayfa === "rota") konumAyarla(lat, lng);
  else if (durum.sayfa === "plan" && yetkili()) planTik(lat, lng);
  else if (durum.sayfa === "olay" && durum.olayKonumBekle) olayKonumAyarla(lat, lng);
});

// ================================================================ ROTA (vatandas)
document.querySelectorAll("[data-mod]").forEach(b => b.onclick = () => sec("mod", b));
document.querySelectorAll("[data-sen]").forEach(b => b.onclick = () => sec("sen", b));
function sec(alan, b) {
  b.parentElement.querySelectorAll("button").forEach(x => x.classList.toggle("secili", x === b));
  durum[alan] = b.dataset[alan]; if (durum.konum) hesapla();
}
$("#konumDugme").onclick = () => {
  if (!navigator.geolocation) return alert("Bu cihazda konum servisi yok. Haritaya dokunarak konum seçin.");
  navigator.geolocation.getCurrentPosition(
    p => konumAyarla(p.coords.latitude, p.coords.longitude, true),
    () => alert("Konum alınamadı. Haritada bulunduğunuz yere dokunun."),
    { enableHighAccuracy: true, timeout: 15000 });
};
function konumAyarla(lat, lon, gps) {
  durum.konum = [lat, lon];
  if (katman.ben) katman.ben.remove();
  katman.ben = L.circleMarker([lat, lon], { radius: 9, color: "#fff", weight: 3, fillColor: "#2563eb", fillOpacity: 1 }).addTo(grup.rota);
  if (gps) harita.setView([lat, lon], 16);
  hesapla();
}

function hesapla() {
  const g = durum.mod === "toplanma" ? G.yaya : G.arac;
  const hedefler = durum.mod === "hastane" ? hedef.hastane : (durum.sen === "kapanma" ? hedef.toplanmaGuvenli : hedef.toplanma);
  const bas = Rota.enYakinDugum(g, durum.konum[0], durum.konum[1]);
  const kutu = $("#sonuc"); kutu.hidden = false;
  if (bas.mesafe > 400) {
    kutu.innerHTML = "<h2>Konum çalışma alanı dışında</h2>Bu sürüm yalnızca Bayraklı ve yakın çevresini kapsar.";
    return temizle();
  }
  const secilen = Rota.rotaBul(g, bas.dugum, hedefler, durum.sen);
  const enKisa = durum.sen === "normal" ? secilen : Rota.rotaBul(g, bas.dugum, hedefler, "normal");
  const ek = bas.mesafe / Rota.YURUME_M_DK;   // yola ulasana kadar yurume suresi
  temizle();
  if (!secilen) {
    kutu.innerHTML = `<h2>Güvenli bir yol bulunamadı</h2>
      <div class="uyari-kutu">Çevrenizdeki yollar bu senaryoda kapalı sayılıyor. Bulunduğunuz yerde açık alanda kalın ve yardım isteyin (112).</div>`;
    return;
  }
  if (enKisa && enKisa !== secilen && !ayniRota(enKisa, secilen))
    katman.kisa = L.polyline(enKisa.nokta, { color: "#4b5563", weight: 4, dashArray: "6 8", opacity: .9 }).addTo(grup.rota);
  const renk = durum.sen === "kapanma" ? "#7b3294" : "#15803d";
  katman.rota = L.polyline(secilen.nokta, { color: "#fff", weight: 9, opacity: .9 }).addTo(grup.rota);
  katman.rota2 = L.polyline(secilen.nokta, { color: renk, weight: 6 }).addTo(grup.rota);
  harita.fitBounds(katman.rota.getBounds().extend(durum.konum), { padding: [30, 30], maxZoom: 17 });

  const dk = secilen.sure + ek;
  let karsi = "";
  if (enKisa && !ayniRota(enKisa, secilen)) {
    const fark = Math.round(dk - enKisa.sure - ek);
    karsi = `<div class="karsi">Gri kesikli çizgi en kısa yol: ${(enKisa.sure + ek).toFixed(0)} dk, risk ${riskEtiket(enKisa.risk)}.
      ${fark >= 1 ? `Önerilen yol ${fark} dk daha uzun ama daha güvenli.` : "Önerilen yol aynı sürede ama daha düşük riskli."}</div>`;
  } else if (durum.sen !== "normal") {
    karsi = `<div class="karsi">En kısa yol aynı zamanda en güvenli yol.</div>`;
  }
  kutu.innerHTML = `<h2>${durum.mod === "toplanma" ? "🚶 " : "🚑 "}${Grafik.kacis(secilen.hedef.ad)}</h2>
    <div class="satir"><span class="buyuk">${dk.toFixed(0)} dk</span><span>${uzunlukYaz(secilen.uzunluk)}</span>
      <span>Yol riski ${riskEtiket(secilen.risk)}</span></div>${karsi}`;
}
const uzunlukYaz = u => u >= 1000 ? (u / 1000).toFixed(1).replace(".", ",") + " km" : u.toFixed(0) + " m";
function ayniRota(a, b) { return a.hedef === b.hedef && Math.abs(a.uzunluk - b.uzunluk) < 5; }
function temizle() { for (const k of ["kisa", "rota", "rota2"]) if (katman[k]) { katman[k].remove(); katman[k] = null; } }
function riskEtiket(r) {
  const [ad, renk] = r < .3 ? ["düşük", "#91cf60"] : r < .6 ? ["orta", "#fee08b"] : ["yüksek", "#fc8d59"];
  return `<span class="risk" style="background:${renk}">${ad} (${r.toFixed(2)})</span>`;
}

// ================================================================ PLAN (belediye)
function riskDizisi(t) { return t === "olay" ? olayRiski() : G.arac.riskler[t]; }
function planAl(t = durum.tehlike) {
  return planlar[t] || (planlar[t] = new Plan(G.arac, NUF, hastaneDugum, adaylar, riskDizisi(t)));
}

$$("#tehlikeSec button").forEach(b => b.onclick = () => {
  $$("#tehlikeSec button").forEach(x => x.classList.toggle("secili", x === b));
  durum.tehlike = b.dataset.tehlike; aracSec(null); cizim.alt.clearLayers(); $("#altRota").hidden = true;
  planGoster();
});
$("#yolDugme").onclick = () => aracSec(durum.arac === "yol" ? null : "yol");
$("#noktaDugme").onclick = () => aracSec(durum.arac === "nokta" ? null : "nokta");
$("#sifirlaDugme").onclick = () => { planAl().sifirla(); cizim.alt.clearLayers(); $("#altRota").hidden = true; planGoster(); };
$("#onerDugme").onclick = () => mesgul(() => {
  const p = planAl(), n = p.noktaOner(), y = p.yolOner();
  if (!n && !y) return alert("Önerilecek müdahale kalmadı: 10 dakikanın dışında kalan nüfus ya yok ya da tek müdahaleyle kazanılamıyor.");
  if (n && (!y || n.kazanc >= y.kazanc)) p.noktaEkle({ ad: n.ad, dugum: n.dugum, k: n.k, aday: true });
  else p.yolEkle(y.kesim);
  planGoster();
});
function mesgul(f) { $("#mesgul").hidden = false; setTimeout(() => { try { f(); } finally { $("#mesgul").hidden = true; } }, 40); }

const IPUCU = {
  null: "Haritaya dokunun: o noktadan hastaneye normal yol ve afet sonrası alternatif yol gösterilir.",
  yol: "Güçlendirmek istediğiniz kırmızı (kapanan) yola dokunun. Tekrar dokunmak güçlendirmeyi kaldırır.",
  nokta: "Geçici sağlık noktası (sahra hastanesi / ambulans konuşlanma) kurulacak yere dokunun.",
};
function aracSec(a) {
  durum.arac = a;
  $("#yolDugme").setAttribute("aria-pressed", a === "yol"); $("#noktaDugme").setAttribute("aria-pressed", a === "nokta");
  $("#planIpucu").textContent = IPUCU[a];
}

function planGoster() {
  const p = planAl(), Z = p.Z, fark = p.X.kisi - p.Y.kisi, kazanilan = Z.kisi - p.Y.kisi;
  $("#kX").textContent = Grafik.yuzde(p.X.yuzde); $("#kY").textContent = Grafik.yuzde(p.Y.yuzde); $("#kZ").textContent = Grafik.yuzde(Z.yuzde);
  $("#farkCubuk .kapanan").style.width = fark > 1 ? Math.min(100, 100 * kazanilan / fark) + "%" : "0%";
  const km = p.kesimler.reduce((s, k) => s + k.uzunluk, 0) / 1000;
  $("#farkMetin").innerHTML = fark < 1
    ? (durum.tehlike === "olay" ? "Kayıtlı yol kapanması yok. <b>Olaylar</b> sekmesinden “Yol kapandı” kaydı ekleyin; bu senaryo o yolları kapalı sayar."
                                : "Bu afet türünde 10 dakika erişiminde kayıp yok.")
    : `${TEHLIKE_AD[durum.tehlike]} sonrası <b>${p.kesimler.length} yol kesimi (${km.toFixed(1).replace(".", ",")} km)</b> kapanıyor ve
       <b>${Grafik.sayi(fark)} kişi</b> acil hastaneye 10 dakikada ulaşamıyor.
       ${kazanilan < 1 ? "Henüz müdahale yok: <b>Öneri al</b> ile başlayın." :
         `Plan bu farkın <b>%${Math.round(100 * kazanilan / fark)}</b> kadarını (${Grafik.sayi(kazanilan)} kişi) kapatıyor.`}`;
  planListeCiz(p); planHaritaCiz(p);
}

function kesimMahalle(p, i) {
  const g = p.g;
  for (const j of p.kesimler[i].kenar) for (const d of [g.kaynak[j], g.hedef[j]]) if (dugumMahalle.has(d)) return dugumMahalle.get(d);
  return "";
}
function planListeCiz(p) {
  const ul = $("#planListe");
  if (!p.liste.length) { ul.innerHTML = `<li class="bos">Henüz müdahale yok. “Öneri al” ile başlayabilirsiniz.</li>`; return; }
  ul.innerHTML = p.liste.map((m, i) => {
    const [ad, alt] = m.tur === "yol"
      ? ["🛠 Yol kesimi güçlendirme", `${kesimMahalle(p, m.kesim)} · ${uzunlukYaz(m.uzunluk)} kapanan yol`]
      : ["⛑ Geçici sağlık noktası", m.nokta.ad];
    return `<li><div class="ic">${ad}<small>${Grafik.kacis(alt)}</small></div>
      <span class="kazanc">+${Grafik.sayi(m.kazanc)} kişi</span><button class="sil" data-i="${i}" aria-label="Kaldır">✕</button></li>`;
  }).join("");
  ul.querySelectorAll(".sil").forEach(b => b.onclick = () => { p.cikar(p.liste[+b.dataset.i]); planGoster(); });
}

function planHaritaCiz(p) {
  const g = p.g, kapali = [], guclu = [];
  cizim.plan.clearLayers();
  p.kesimler.forEach((k, i) => {
    const hedefDizi = p.guclu.has(i) ? guclu : kapali;
    for (const j of k.kenar) hedefDizi.push([[g.lat[g.kaynak[j]], g.lon[g.kaynak[j]]], [g.lat[g.hedef[j]], g.lon[g.hedef[j]]]]);
  });
  if (kapali.length) L.polyline(kapali, { color: css("--kapali"), weight: 3.5, opacity: .9, interactive: false }).addTo(cizim.plan);
  if (guclu.length) L.polyline(guclu, { color: css("--s3"), weight: 6, interactive: false }).addTo(cizim.plan);
  for (const [d, n] of p.kayiplar())
    L.circleMarker([g.lat[d], g.lon[d]], { radius: Math.min(12, 2.5 + Math.sqrt(n) / 3), stroke: false,
      fillColor: css("--kayip"), fillOpacity: .7, interactive: false }).addTo(cizim.plan);
  for (const n of p.noktalar)
    L.marker(n.k, { icon: ikon.nokta }).bindPopup(`<b>Geçici sağlık noktası</b><br>${Grafik.kacis(n.ad)}`).addTo(cizim.plan);
}

function planTik(lat, lon) {
  const p = planAl(), g = G.arac;
  if (durum.arac === "yol") {
    // en yakin kapanan kenar (80 m icinde)
    const kx = Math.cos(lat * Math.PI / 180) * 111320, ky = 110540;
    let en = -1, ed = 80 * 80;
    p.kesimler.forEach((k, i) => {
      for (const j of k.kenar) {
        const y = (g.lat[g.kaynak[j]] + g.lat[g.hedef[j]]) / 2, x = (g.lon[g.kaynak[j]] + g.lon[g.hedef[j]]) / 2;
        const d = ((y - lat) * ky) ** 2 + ((x - lon) * kx) ** 2;
        if (d < ed) { ed = d; en = i; }
      }
    });
    if (en < 0) return ($("#planIpucu").textContent = "Dokunduğunuz yerin yakınında kapanan yol yok. Kırmızı çizgilere dokunun.");
    const var_ = p.liste.find(m => m.tur === "yol" && m.kesim === en);
    mesgul(() => { var_ ? p.cikar(var_) : p.yolEkle(en); planGoster(); });
  } else if (durum.arac === "nokta") {
    const bas = Rota.enYakinDugum(g, lat, lon);
    if (bas.mesafe > 300) return ($("#planIpucu").textContent = "Bu nokta araç yoluna çok uzak. Yola yakın bir yer seçin.");
    mesgul(() => { p.noktaEkle({ ad: `Seçilen konum (${lat.toFixed(4)}, ${lon.toFixed(4)})`, dugum: bas.dugum, k: [lat, lon] }); planGoster(); });
  } else {
    alternatifRota(lat, lon);
  }
}

// dokunulan noktadan hastaneye: normal yol (gri kesikli) ve afet sonrasi alternatif yol (mor)
function alternatifRota(lat, lon) {
  const p = planAl(), g = G.arac, bas = Rota.enYakinDugum(g, lat, lon), kutu = $("#altRota");
  cizim.alt.clearLayers(); kutu.hidden = false;
  if (bas.mesafe > 400) { kutu.innerHTML = "Bu nokta çalışma alanı dışında."; return; }
  const ek = bas.mesafe / Rota.YURUME_M_DK;
  const hedefler = new Map(hedef.hastane);
  for (const n of p.noktalar) hedefler.set(n.dugum, { ad: "⛑ " + n.ad });
  const normal = Rota.rotaBul(g, bas.dugum, hedef.hastane, "normal");
  const afet = Rota.rotaBul(g, bas.dugum, hedefler, "kapanma", { risk: p.risk, acik: p.acik() });
  L.circleMarker([lat, lon], { radius: 8, color: "#fff", weight: 3, fillColor: "#2563eb", fillOpacity: 1 }).addTo(cizim.alt);
  if (normal) L.polyline(normal.nokta, { color: "#374151", weight: 4, dashArray: "6 8" }).addTo(cizim.alt);
  if (afet) {
    L.polyline(afet.nokta, { color: "#fff", weight: 9, opacity: .9 }).addTo(cizim.alt);
    L.polyline(afet.nokta, { color: css("--kayip"), weight: 6 }).addTo(cizim.alt);
  }
  const dk = r => (r.sure + ek).toFixed(0);
  const satirN = normal ? `<div>Normal gün: <b>${dk(normal)} dk</b> → ${Grafik.kacis(normal.hedef.ad)} <span class="karsi">(gri kesikli)</span></div>` : "";
  let satirA;
  if (!afet) satirA = `<div class="uyari-kutu">${TEHLIKE_AD[durum.tehlike]} sonrası kapalı yollar nedeniyle bu noktadan hastaneye araçla ulaşılamıyor.
    Bu bölge için yol güçlendirme ya da geçici sağlık noktası gerekli.</div>`;
  else {
    const fark = afet.sure - (normal ? normal.sure : afet.sure), ayni = normal && ayniRota(normal, afet);
    satirA = `<div>${TEHLIKE_AD[durum.tehlike]} sonrası: <b>${dk(afet)} dk</b> → ${Grafik.kacis(afet.hedef.ad)}
      <span class="karsi">${ayni ? "(aynı yol açık kalıyor)" : `(mor: alternatif yol${fark > 0.5 ? `, +${fark.toFixed(0)} dk` : ""})`}</span></div>`;
    if (afet.sure + ek > PLAN_ESIK) satirA += `<div class="uyari-kutu">10 dakika ölçütünün dışında.</div>`;
  }
  kutu.innerHTML = `<h3>Bu noktadan acil hastaneye</h3>${satirN}${satirA}`;
  const sinir = L.latLngBounds([[lat, lon]]);
  for (const r of [normal, afet]) if (r) sinir.extend(L.latLngBounds(r.nokta));
  harita.fitBounds(sinir, { padding: [30, 30], maxZoom: 16 });
}

// ================================================================ ANALIZ
const SERI3 = [{ ad: "Bugün", renk: "var(--s1)" }, { ad: "Afet sonrası", renk: "var(--s2)" }, { ad: "Plan ile (gelecek)", renk: "var(--s3)" }];
function analizGoster() {
  const T = ["deprem", "sel", "heyelan"], ps = T.map(t => planAl(t)), p = planAl();
  let h = Grafik.cubuk({
    baslik: "Acil hastaneye 10 dakikada ulaşamayan nüfus",
    alt: "Bugün, afet sonrası (riskli yollar kapalı) ve belediye planı uygulandığında. Plan sekmesindeki her değişiklik buraya yansır.",
    seriler: SERI3, kategoriler: ps.map((q, i) => ({ ad: TEHLIKE_AD[T[i]], degerler: [q.X.disarida, q.Y.disarida, q.Z.disarida] })),
    bicim: v => Grafik.sayi(v) + " kişi",
  });

  const d = [p.dagilim(p.normal), p.dagilim(p.baz), p.dagilim(p.sure)];
  h += Grafik.cubuk({
    baslik: `Hastaneye araçla erişim süresi (${TEHLIKE_AD[durum.tehlike]})`, alt: "Her süre aralığındaki nüfus",
    seriler: SERI3, kategoriler: d[0].map((s, i) => ({ ad: s.ad, degerler: d.map(x => x[i].kisi) })),
    bicim: v => Grafik.sayi(v),
  });

  const mah = p.X.mahalle.map((m, i) => ({ ad: m.ad, n: m.nufus, d: [m, p.Y.mahalle[i], p.Z.mahalle[i]].map(x => 100 * (1 - x.ic / m.nufus)) }))
    .filter(m => m.n > 500 && m.d[1] > 0.05).sort((a, b) => b.d[1] - a.d[1]).slice(0, 8);
  if (mah.length) h += Grafik.cubuk({
    baslik: `En çok etkilenen mahalleler (${TEHLIKE_AD[durum.tehlike]})`, alt: "Mahalle nüfusunun 10 dakikanın dışında kalan yüzdesi",
    seriler: SERI3, kategoriler: mah.map(m => ({ ad: m.ad, degerler: m.d })), bicim: v => Grafik.yuzde(v),
  });

  h += gecmisKarti() + yesilKarti();
  $("#analizIcerik").innerHTML = h;
}

function gecmisKarti() {
  const g = ANALIZ.gecmis, yik = g.olay.filter(o => o.durum === "Yıkıldı").length, can = g.olay.reduce((s, o) => s + (o.can || 0), 0);
  const mahSay = {}; for (const o of g.olay) mahSay[o.mahalle] = (mahSay[o.mahalle] || 0) + 1;
  const mRisk = Object.fromEntries(ANALIZ.mahalle.map(m => [m.ad, m.risk]));
  const ist = g.istasyon;
  return `<div class="grafik"><h3>Geçmiş: 30 Ekim 2020 depremi (Mw 6,6)</h3>
    <p class="grafik-alt">Bayraklı'da incelenen binalar ve aynı depremde ölçülen yer ivmesi</p>
    <div class="tile-satir">
      <div class="tile"><b>${yik}</b><span>yıkılan bina</span></div>
      <div class="tile"><b>${g.olay.length - yik}</b><span>ağır hasarlı bina</span></div>
      <div class="tile"><b>${can}</b><span>can kaybı (bu binalarda)</span></div>
    </div>
    <table class="tablo"><tr><th>Mahalle</th><th class="s">Hasarlı bina</th><th class="s">Model deprem riski</th></tr>
      ${Object.entries(mahSay).map(([m, n]) => `<tr><td>${m}</td><td class="s">${n}</td><td class="s">${(mRisk[m] ?? 0).toFixed(2).replace(".", ",")}</td></tr>`).join("")}
      <tr><td>Bayraklı ortalaması</td><td class="s"></td><td class="s">${g.dogrulama.tum_ort_risk.toFixed(2).replace(".", ",")}</td></tr></table>
    <p class="grafik-alt" style="margin-top:8px">Hasarlı binaların hepsi modelin yüksek riskli bulduğu üç mahallede. Bina bazında ise model yıkımı
      tek başına açıklamıyor; raporlar beton ve donatı kusurlarına işaret ediyor (yapı kalitesi modelde yok).</p>
    </div>` + Grafik.cubuk({
    baslik: "Zemin etkisi: aynı ilçede iki istasyon",
    alt: "30 Ekim 2020'de ölçülen en büyük yer ivmesi (kuzey–güney, gal). Modeldeki alüvyon zemin değeri parantez içinde.",
    seriler: [{ ad: "PGA", renk: "var(--s2)" }],
    kategoriler: ist.map(s => ({ ad: `${s.ad} · ${s.zemin >= 0.5 ? "alüvyon" : "kaya"} (zemin ${s.zemin.toFixed(2).replace(".", ",")})`, degerler: [s.pga_kg] })),
    bicim: v => Grafik.sayi(v) + " gal",
    kaynak: "Kaynaklar: BTÜ 30 Ekim 2020 deprem raporu (Tablo 4.1); Atılım Üniv. raporu (Tablo 2.3, AFAD istasyonları); Vikipedi (can kaybı).",
  });
}

function yesilKarti() {
  const o = ANALIZ.ozet, m = [...ANALIZ.mahalle].filter(x => x.nufus > 500).sort((a, b) => a.yesil_300 - b.yesil_300).slice(0, 10);
  return `<div class="grafik"><h3>Yeşil alana erişim (bugün)</h3>
    <p class="grafik-alt">Park, bahçe, oyun alanı ve rekreasyon alanları (OSM). Afet sonrası geçici barınma ve toplanma için de kritik.</p>
    <div class="tile-satir">
      <div class="tile"><b>%${o.yesil_300.toLocaleString("tr-TR")}</b><span>nüfus 300 m içinde yeşil alana sahip</span></div>
      <div class="tile"><b>${o.yesil_ort_m} m</b><span>en yakın yeşil alana ortalama uzaklık</span></div>
      <div class="tile"><b>${o.kisi_basi_yesil_m2.toLocaleString("tr-TR")} m²</b><span>kişi başı yeşil alan (sık kullanılan ölçüt ≥ 9 m²)</span></div>
    </div></div>` + Grafik.cubuk({
    baslik: "Yeşil alana en uzak mahalleler", alt: "Nüfusun 300 m içinde yeşil alanı olan yüzdesi (en düşük 10 mahalle)",
    seriler: [{ ad: "300 m içinde", renk: "var(--s3)" }], kategoriler: m.map(x => ({ ad: x.ad, degerler: [x.yesil_300] })),
    bicim: v => Grafik.yuzde(v), maks: 100,
  });
}

// ================================================================ OLAYLAR
const OLAY_IKON = { yol: "🚧", bina: "🏚", heyelan: "⛰", sel: "🌊" };
const OLAY_AD = { yol: "Yol kapandı", bina: "Bina hasarlı", heyelan: "Heyelan", sel: "Su baskını" };
const olaylariOku = () => sakla.oku("olaylar") || [];

// kayitli "yol kapandi" olaylari -> 40 m icindeki kenarlar kapali (risk 1)
function olayRiski() {
  const g = Rota.tersHazirla(G.arac), r = new Float32Array(g.hedef.length);
  const yollar = olaylariOku().filter(o => o.tur === "yol");
  for (let j = 0; j < r.length && yollar.length; j++) {
    const y = (g.lat[g.kaynak[j]] + g.lat[g.hedef[j]]) / 2, x = (g.lon[g.kaynak[j]] + g.lon[g.hedef[j]]) / 2;
    for (const o of yollar) {
      const dy = (y - o.k[0]) * 110540, dx = (x - o.k[1]) * 87000;
      if (dx * dx + dy * dy < 40 * 40) { r[j] = 1; break; }
    }
  }
  return r;
}

function olayGoster() {
  const g = ANALIZ.gecmis;
  $("#olayGecmis").innerHTML = `<div class="kart"><h3>30 Ekim 2020 depremi · Bayraklı</h3>
    <ol class="liste">${g.olay.map(o => `<li><div class="ic">${Grafik.kacis(o.ad)}<small>${Grafik.kacis(o.adres)}${o.can ? ` · ${o.can} can kaybı` : ""}</small></div>
      <span class="durum ${o.durum === "Yıkıldı" ? "yikildi" : "agir"}">${Grafik.kacis(o.durum.replace(" (kısmi göçme)", ""))}</span></li>`).join("")}</ol>
    <p class="kaynak">Konumlar sokak düzeyinde yaklaşıktır (raporda kapı no var, haritada sokağın ortasına konuldu).
      Kaynak: ${Grafik.kacis(g.kaynak)}; can kayıpları Vikipedi.</p></div>`;
  $("#olayTarih").value ||= new Date().toISOString().slice(0, 10);
  olayListeCiz(); olayHaritaCiz(true);
}

function olayListeCiz() {
  const liste = olaylariOku();
  $("#olayListe").innerHTML = liste.length ? `<h3 class="alt-bolum">Kayıtlı olaylar (${liste.length})</h3>` + liste.map((o, i) =>
    `<li><div class="ic">${OLAY_IKON[o.tur]} ${OLAY_AD[o.tur]}<small>${Grafik.kacis(o.aciklama || "")} · ${o.tarih} · ${Grafik.kacis(o.ekleyen)}</small></div>
      ${yetkili() ? `<button class="sil" data-i="${i}" aria-label="Sil">✕</button>` : ""}</li>`).join("") : "";
  $("#olayListe").querySelectorAll(".sil").forEach(b => b.onclick = () => {
    const l = olaylariOku(); l.splice(+b.dataset.i, 1); sakla.yaz("olaylar", l); delete planlar.olay; olayListeCiz(); olayHaritaCiz();
  });
}

function olayHaritaCiz(odakla) {
  grup.olay.clearLayers();
  const g = ANALIZ.gecmis, sinir = [];
  for (const o of g.olay) {
    L.marker(o.k, { icon: ikon.olay("🏚") }).bindPopup(`<b>${Grafik.kacis(o.ad)}</b><br>${Grafik.kacis(o.adres)}<br>${o.durum}${o.can ? `, ${o.can} can kaybı` : ""}<br><small>30.10.2020 · konum yaklaşık</small>`).addTo(grup.olay);
    sinir.push(o.k);
  }
  for (const s of g.istasyon)
    L.circleMarker(s.k, { radius: 7, color: "#fff", weight: 2, fillColor: css("--s2"), fillOpacity: 1 })
      .bindPopup(`<b>İvmeölçer ${Grafik.kacis(s.ad)}</b><br>PGA ${s.pga_kg} gal (K-G)`).addTo(grup.olay);
  for (const o of olaylariOku())
    L.marker(o.k, { icon: ikon.olay(OLAY_IKON[o.tur]) }).bindPopup(`<b>${OLAY_AD[o.tur]}</b><br>${Grafik.kacis(o.aciklama || "")}<br>${o.tarih}`).addTo(grup.olay);
  if (durum.olayKonum) L.circleMarker(durum.olayKonum, { radius: 9, color: "#fff", weight: 3, fillColor: "#2563eb", fillOpacity: 1 }).addTo(grup.olay);
  if (odakla) harita.fitBounds(sinir, { padding: [40, 40], maxZoom: 15 });
}

$("#olayKonumDugme").onclick = () => {
  durum.olayKonumBekle = !durum.olayKonumBekle;
  $("#olayKonumDugme").setAttribute("aria-pressed", durum.olayKonumBekle);
  $("#olayKonumYazi").textContent = durum.olayKonumBekle ? "Haritada olayın yerine dokunun." : "";
};
function olayKonumAyarla(lat, lon) {
  durum.olayKonum = [lat, lon]; durum.olayKonumBekle = false;
  $("#olayKonumDugme").setAttribute("aria-pressed", false);
  $("#olayKonumYazi").textContent = `Konum: ${lat.toFixed(5)}, ${lon.toFixed(5)}`;
  olayHaritaCiz();
}
$("#olayForm").onsubmit = e => {
  e.preventDefault();
  if (!durum.olayKonum) return alert("Önce “Haritada konum seç” ile olayın yerini işaretleyin.");
  const l = olaylariOku();
  l.push({ tur: $("#olayTur").value, aciklama: $("#olayAciklama").value.trim(), tarih: $("#olayTarih").value,
           k: durum.olayKonum.map(v => +v.toFixed(6)), ekleyen: kullanici?.ad || "" });
  sakla.yaz("olaylar", l); delete planlar.olay;           // "Kayitli olay" senaryosu yeniden hesaplansin
  durum.olayKonum = null; $("#olayAciklama").value = ""; $("#olayKonumYazi").textContent = "Kaydedildi.";
  olayListeCiz(); olayHaritaCiz();
};

// ================================================================ SUNUM / TEST BAGLANTILARI
// index.html#konum=38.4684,27.1794&mod=toplanma&sen=kapanma
// index.html#demo=belediye&sayfa=plan&tehlike=sel
function adrestenBaslat() {
  const p = new URLSearchParams(location.hash.slice(1));
  if (p.get("demo")) { sakla.yaz("kullanici", { ad: "Demo", rol: p.get("demo") === "belediye" ? "belediye" : "vatandas" }); sakla.yaz("yer", { il: "İzmir", ilce: "Bayraklı" }); }
  for (const alan of ["mod", "sen"]) {
    const b = p.get(alan) && document.querySelector(`[data-${alan}="${p.get(alan)}"]`);
    if (b) sec(alan, b);
  }
  const t = p.get("tehlike") && document.querySelector(`[data-tehlike="${p.get("tehlike")}"]`);
  if (t) { $$("#tehlikeSec button").forEach(x => x.classList.toggle("secili", x === t)); durum.tehlike = t.dataset.tehlike; }
  if (p.get("sayfa")) durum.sayfa = p.get("sayfa");
  const k = (p.get("konum") || "").split(",").map(Number);
  if (k.length === 2 && k.every(isFinite)) konumAyarla(k[0], k[1]);
}

// ================================================================ CEVRIMDISI
if ("serviceWorker" in navigator) navigator.serviceWorker.register("sw.js").catch(() => {});
ekranAkisi();
