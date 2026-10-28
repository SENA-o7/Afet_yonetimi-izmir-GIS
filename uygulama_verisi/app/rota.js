// Bayrakli Guvenli Rota - rota motoru
// Tarayicida (window.Rota) ve Node.js'te (module.exports) calisir; internet gerektirmez.
//
// Graf: her dugum bir kose, her kenar iki kose arasi yol parcasi.
// Senaryolar:
//   normal  -> maliyet = sure
//   guvenli -> maliyet = sure x (1 + K x risk)        (riskli yollar "pahali")
//   kapanma -> guvenli + riski >= KAPANMA olan yollar tamamen kapali (enkaz)
(function (kok) {
  "use strict";
  const K = 3, KAPANMA = 0.8, YURUME_M_DK = 5000 / 60;   // yola ulasana kadar 5 km/sa yurume

  // ---- ikili yigin (min-heap): Dijkstra'da en ucuz dugumu hizli secmek icin
  class Yigin {
    constructor() { this.d = []; this.m = []; }
    get bos() { return this.d.length === 0; }
    ekle(dugum, maliyet) {
      const d = this.d, m = this.m; let i = d.length; d.push(dugum); m.push(maliyet);
      while (i > 0) {
        const u = (i - 1) >> 1; if (m[u] <= m[i]) break;
        [d[u], d[i]] = [d[i], d[u]]; [m[u], m[i]] = [m[i], m[u]]; i = u;
      }
    }
    al() {
      const d = this.d, m = this.m, ust = [d[0], m[0]], sd = d.pop(), sm = m.pop();
      if (d.length) {
        d[0] = sd; m[0] = sm; let i = 0;
        for (;;) {
          const l = 2 * i + 1, r = l + 1; let k = i;
          if (l < d.length && m[l] < m[k]) k = l;
          if (r < d.length && m[r] < m[k]) k = r;
          if (k === i) break;
          [d[k], d[i]] = [d[i], d[k]]; [m[k], m[i]] = [m[i], m[k]]; i = k;
        }
      }
      return ust;
    }
  }

  // ---- JSON grafindan komsuluk dizileri (CSR bicimi: hizli ve az bellek)
  function grafHazirla(veri, tip) {
    const n = veri.dugum.length, yonlu = [];
    for (const e of veri.kenar) {
      if (tip === "yaya") {                  // [a, b, ileri_dk, geri_dk, risk, uzunluk]
        yonlu.push([e[0], e[1], e[2], e[4], e[5]], [e[1], e[0], e[3], e[4], e[5]]);
      } else {                               // [a, b, sure, risk, uzunluk, yon, risk_sel, risk_heyelan]
        const ek = [e[6] || 0, e[7] || 0];
        yonlu.push([e[0], e[1], e[2], e[3], e[4], ...ek]);
        if (e[5] === 0) yonlu.push([e[1], e[0], e[2], e[3], e[4], ...ek]);
      }
    }
    const bas = new Int32Array(n + 1);
    for (const e of yonlu) bas[e[0] + 1]++;
    for (let i = 0; i < n; i++) bas[i + 1] += bas[i];
    const yer = bas.slice(0, n), m = yonlu.length;
    const hedef = new Int32Array(m), sure = new Float32Array(m), risk = new Float32Array(m), uz = new Float32Array(m);
    const sel = new Float32Array(m), heyelan = new Float32Array(m);
    for (const [a, b, s, r, u, rs, rh] of yonlu) {
      const j = yer[a]++; hedef[j] = b; sure[j] = s; risk[j] = r; uz[j] = u; sel[j] = rs || 0; heyelan[j] = rh || 0;
    }
    const lat = new Float64Array(n), lon = new Float64Array(n);
    veri.dugum.forEach(([y, x], i) => { lat[i] = y; lon[i] = x; });
    // afet turune gore kenar riskleri (belediye ekrani); "risk" = deprem, vatandas rotasi bunu kullanir
    return { n, bas, hedef, sure, risk, uz, lat, lon, tip, riskler: { deprem: risk, sel, heyelan } };
  }

  // ---- en yakin dugum (esdikdortgen yaklasimi; ilce olceginde yeterince dogru)
  function enYakinDugum(g, lat, lon) {
    const kx = Math.cos(lat * Math.PI / 180) * 111320, ky = 110540;
    let en = -1, ed = Infinity;
    for (let i = 0; i < g.n; i++) {
      const dx = (g.lon[i] - lon) * kx, dy = (g.lat[i] - lat) * ky, d = dx * dx + dy * dy;
      if (d < ed) { ed = d; en = i; }
    }
    return { dugum: en, mesafe: Math.sqrt(ed) };
  }

  // ---- Dijkstra: kaynaktan baslar, ILK ulasilan hedefte durur (= en yakin hedef)
  //      hedefler: Map(dugum -> hedef bilgisi)
  //      sec.risk: afet turunun kenar riski (varsayilan deprem), sec.acik: guclendirilip acik kalan kenarlar
  function rotaBul(g, kaynak, hedefler, senaryo, sec = {}) {
    const riskD = sec.risk || g.risk, acik = sec.acik;
    const maliyet = new Float64Array(g.n).fill(Infinity), onceki = new Int32Array(g.n).fill(-1);
    const yigin = new Yigin(); maliyet[kaynak] = 0; yigin.ekle(kaynak, 0);
    while (!yigin.bos) {
      const [u, mu] = yigin.al();
      if (mu > maliyet[u]) continue;
      if (hedefler.has(u)) return yolCikar(g, kaynak, u, onceki, hedefler.get(u), mu, riskD);
      for (let j = g.bas[u]; j < g.bas[u + 1]; j++) {
        const r = riskD[j];
        if (senaryo === "kapanma" && r >= KAPANMA && !(acik && acik[j])) continue;   // enkazla kapali yol
        const c = senaryo === "normal" ? g.sure[j] : g.sure[j] * (1 + K * r);
        const v = g.hedef[j], yeni = mu + c;
        if (yeni < maliyet[v]) { maliyet[v] = yeni; onceki[v] = j; yigin.ekle(v, yeni); }
      }
    }
    return null;                                                       // hicbir hedefe yol yok
  }

  function yolCikar(g, kaynak, son, onceki, hedefBilgi, maliyet, riskD = g.risk) {
    const kenarlar = []; let v = son;
    while (v !== kaynak) { const j = onceki[v]; kenarlar.push(j); v = kaynakBul(g, j); }
    kenarlar.reverse();
    let sure = 0, uzunluk = 0, riskUz = 0; const nokta = [[g.lat[kaynak], g.lon[kaynak]]];
    for (const j of kenarlar) {
      sure += g.sure[j]; uzunluk += g.uz[j]; riskUz += riskD[j] * g.uz[j];
      nokta.push([g.lat[g.hedef[j]], g.lon[g.hedef[j]]]);
    }
    return { hedef: hedefBilgi, nokta, sure, uzunluk, risk: uzunluk ? riskUz / uzunluk : 0, maliyet };
  }

  // kenar j'nin baslangic dugumu: bas[] dizisinde ikili arama
  function kaynakBul(g, j) {
    let lo = 0, hi = g.n - 1;
    while (lo < hi) { const mid = (lo + hi + 1) >> 1; if (g.bas[mid] <= j) lo = mid; else hi = mid - 1; }
    return lo;
  }

  // ---- hedef noktalarini en yakin dugume baglayip Map olusturur
  function hedefHaritasi(g, liste, filtre) {
    const h = new Map();
    for (const t of liste) {
      if (filtre && !filtre(t)) continue;
      const { dugum } = enYakinDugum(g, t.k[0], t.k[1]);
      if (!h.has(dugum)) h.set(dugum, t);
    }
    return h;
  }

  // ======================================================== BELEDIYE PLANLAMA
  // Ters komsuluk: her dugume GELEN kenarlar (hastaneden geriye dogru arama icin)
  function tersHazirla(g) {
    if (g.tBas) return g;
    const m = g.hedef.length, tBas = new Int32Array(g.n + 1), tKenar = new Int32Array(m), kaynak = new Int32Array(m);
    for (let u = 0; u < g.n; u++) for (let j = g.bas[u]; j < g.bas[u + 1]; j++) kaynak[j] = u;
    for (let j = 0; j < m; j++) tBas[g.hedef[j] + 1]++;
    for (let i = 0; i < g.n; i++) tBas[i + 1] += tBas[i];
    const yer = tBas.slice(0, g.n);
    for (let j = 0; j < m; j++) tKenar[yer[g.hedef[j]]++] = j;
    g.tBas = tBas; g.tKenar = tKenar; g.kaynak = kaynak;
    return g;
  }

  // Cok kaynakli Dijkstra (hastanelerden geriye): her dugumden en yakin hedefe GERCEK sure (dk).
  // Rota "kapanma" kuralina gore secilir (maliyet = sure x (1 + K x risk), kapali yol yok),
  // ama 10 dk olcutu icin secilen yolun gercek suresi toplanir (08 betigiyle ayni).
  //   acik:  Uint8Array (kenar basina) - riskli ama guclendirildigi icin acik kalan kenarlar
  //   sinir: bu maliyetin otesine gitme (tek kaynakli aday taramasini hizlandirir)
  function erisimSuresi(g, kaynaklar, senaryo, acik, sinir = Infinity, riskD = g.risk) {
    tersHazirla(g);
    const maliyet = new Float64Array(g.n).fill(Infinity), sure = new Float64Array(g.n).fill(Infinity);
    const yigin = new Yigin();
    for (const k of kaynaklar) { maliyet[k] = 0; sure[k] = 0; yigin.ekle(k, 0); }
    while (!yigin.bos) {
      const [u, mu] = yigin.al();
      if (mu > maliyet[u]) continue;
      for (let t = g.tBas[u]; t < g.tBas[u + 1]; t++) {
        const j = g.tKenar[t], r = riskD[j];
        if (senaryo === "kapanma" && r >= KAPANMA && !(acik && acik[j])) continue;
        const v = g.kaynak[j], yeni = mu + (senaryo === "normal" ? g.sure[j] : g.sure[j] * (1 + K * r));
        if (yeni < maliyet[v] && yeni <= sinir) { maliyet[v] = yeni; sure[v] = sure[u] + g.sure[j]; yigin.ekle(v, yeni); }
      }
    }
    return sure;
  }

  // Kapanan yol kesimleri: birbirine degen kapali kenarlar tek kesim (birlesim-bul)
  function kapaliKesimler(g, riskD = g.risk) {
    tersHazirla(g);
    const ata = Int32Array.from({ length: g.n }, (_, i) => i);
    const bul = x => { while (ata[x] !== x) x = ata[x] = ata[ata[x]]; return x; };
    const kapali = [];
    for (let j = 0; j < g.hedef.length; j++) if (riskD[j] >= KAPANMA) {
      kapali.push(j); const a = bul(g.kaynak[j]), b = bul(g.hedef[j]); if (a !== b) ata[a] = b;
    }
    const kesim = new Map();
    for (const j of kapali) {
      const k = bul(g.kaynak[j]);
      if (!kesim.has(k)) kesim.set(k, { kenar: [], uzunluk: 0 });
      const s = kesim.get(k); s.kenar.push(j);
      // cift yonlu yol iki kenar olarak duruyor; uzunlugu bir kez say
      if (g.kaynak[j] < g.hedef[j] || !ciftYonMu(g, j)) s.uzunluk += g.uz[j];
    }
    return [...kesim.values()];
  }
  function ciftYonMu(g, j) {
    const a = g.kaynak[j], b = g.hedef[j];
    for (let i = g.bas[b]; i < g.bas[b + 1]; i++) if (g.hedef[i] === a) return true;
    return false;
  }

  const api = { grafHazirla, enYakinDugum, rotaBul, hedefHaritasi, erisimSuresi, kapaliKesimler, tersHazirla, K, KAPANMA, YURUME_M_DK };
  if (typeof module !== "undefined" && module.exports) module.exports = api; else kok.Rota = api;
})(typeof window !== "undefined" ? window : this);
