// Bayrakli Guvenli Rota - belediye planlama motoru
//
// Problem: nufusun %X'i acil hastaneye 10 dk icinde ulasiyor; afet sonrasi riskli yollar (risk >= 0.8)
// kapaninca bu oran %Y'ye dusuyor. Belediye bu farki iki mudahaleyle kapatmaya calisir:
//   1) Yol guclendirme:      kapanan bir yol kesimini guclendir (istinat, riskli bina yikim/guclendirme,
//                             dere islahi) -> kesim afet sonrasi acik kalir
//   2) Gecici saglik noktasi: guvenli bir toplanma alanina sahra hastanesi / ambulans konuslanma noktasi
//                             -> yeni bir "hastane" gibi davranir
// Afet turu (deprem / sel / heyelan / kayitli olaylar) yalnizca kenar risk dizisini degistirir.
// Her degisiklikte araç agi uzerinde erisim yeniden hesaplanir (telefonda, internetsiz).
(function (kok) {
  "use strict";
  const R = typeof Rota !== "undefined" ? Rota : require("./rota.js");
  const ESIK = 10;                                           // dk - acil saglik erisim olcutu
  const SURE_SINIF = [[0, 5, "0–5 dk"], [5, 10, "5–10 dk"], [10, 15, "10–15 dk"], [15, 20, "15–20 dk"],
                      [20, Infinity, "20 dk +"]];

  class Plan {
    // g: arac grafi, veri: nufus_arac.json, hastane: dugum listesi, adaylar: [{ad, dugum, k}], risk: kenar risk dizisi
    constructor(g, veri, hastane, adaylar, risk) {
      this.g = g; this.risk = risk || g.risk; this.mahalle = veri.mahalle; this.adaylar = adaylar;
      this.kayit = veri.kayit;                               // [dugum, mahalle_no, nufus, yola_yurume_dk]
      this.toplam = this.kayit.reduce((s, k) => s + k[2], 0);
      this.hastane = [...new Set(hastane)];
      this.kesimler = R.kapaliKesimler(g, this.risk);
      this.normal = R.erisimSuresi(g, this.hastane, "normal");
      this.baz = R.erisimSuresi(g, this.hastane, "kapanma", null, Infinity, this.risk);
      this.X = this.olc(this.normal); this.Y = this.olc(this.baz);
      this.guclu = new Set(); this.noktalar = [];            // belediyenin plani
      this.liste = [];                                       // plan maddeleri (sira ve kazanc ile)
      this.sure = this.baz; this.Z = this.Y;
    }

    // kenar maskesi: guclendirilen kesimlerdeki kenarlar acik
    acik() {
      const a = new Uint8Array(this.g.hedef.length);
      for (const i of this.guclu) for (const j of this.kesimler[i].kenar) a[j] = 1;
      return a;
    }
    kaynaklar() { return [...this.hastane, ...this.noktalar.map(n => n.dugum)]; }
    hesapla() {
      this.sure = R.erisimSuresi(this.g, this.kaynaklar(), "kapanma", this.acik(), Infinity, this.risk);
      return (this.Z = this.olc(this.sure));
    }

    // sure dizisinden: 10 dk icinde ulasan nufus (yuzde, kisi) ve mahalle bazinda
    olc(sure) {
      let ic = 0; const mah = this.mahalle.map(ad => ({ ad, nufus: 0, ic: 0 }));
      for (const [d, m, n, ek] of this.kayit) {
        mah[m].nufus += n;
        if (sure[d] + ek <= ESIK) { ic += n; mah[m].ic += n; }
      }
      return { yuzde: 100 * ic / this.toplam, kisi: ic, disarida: this.toplam - ic, mahalle: mah };
    }

    // nufusun sure siniflarina dagilimi (kisi); son sinif "ulasilamiyor"
    dagilim(sure) {
      const s = SURE_SINIF.map(([, , ad]) => ({ ad, kisi: 0 })); s.push({ ad: "Ulaşılamıyor", kisi: 0 });
      for (const [d, , n, ek] of this.kayit) {
        const t = sure[d] + ek;
        if (!isFinite(t)) { s[s.length - 1].kisi += n; continue; }
        s[SURE_SINIF.findIndex(([a, b]) => t >= a && t < b)].kisi += n;
      }
      return s;
    }

    // normalde 10 dk icinde ama planla hala disarida kalan nufus (haritada gosterilir)
    kayiplar() {
      const s = new Map();
      for (const [d, , n, ek] of this.kayit)
        if (this.normal[d] + ek <= ESIK && !(this.sure[d] + ek <= ESIK)) s.set(d, (s.get(d) || 0) + n);
      return s;
    }

    // ---- plan maddeleri
    yolEkle(i, kazanc) {
      if (this.guclu.has(i)) return null;
      const once = this.Z.kisi; this.guclu.add(i); this.hesapla();
      const m = { tur: "yol", kesim: i, uzunluk: this.kesimler[i].uzunluk, kazanc: kazanc ?? this.Z.kisi - once };
      this.liste.push(m); return m;
    }
    noktaEkle(n) {
      const once = this.Z.kisi; this.noktalar.push(n); this.hesapla();
      const m = { tur: "nokta", nokta: n, kazanc: this.Z.kisi - once };
      this.liste.push(m); return m;
    }
    cikar(m) {
      this.liste = this.liste.filter(x => x !== m);
      if (m.tur === "yol") this.guclu.delete(m.kesim); else this.noktalar = this.noktalar.filter(n => n !== m.nokta);
      this.hesapla();
    }
    sifirla() { this.guclu.clear(); this.noktalar = []; this.liste = []; this.sure = this.baz; this.Z = this.Y; }

    // ---- oneri: en cok kisiyi 10 dk icine geri getiren gecici saglik noktasi (aday: guvenli toplanma alanlari)
    // Her aday icin tek kaynakli, sinirli arama (maliyet <= 10 x (1 + K x 0.8)); kazanc = su an disarida olup
    // adaydan 10 dk icinde ulasilan nufus. Yaklasik bir siralamadir; secilen nokta eklenince tam hesap yapilir.
    noktaOner() {
      const acik = this.acik(), sinir = ESIK * (1 + R.K * R.KAPANMA), kullanilan = new Set(this.noktalar.map(n => n.dugum));
      let en = null;
      for (const a of this.adaylar) {
        if (kullanilan.has(a.dugum)) continue;
        const s = R.erisimSuresi(this.g, [a.dugum], "kapanma", acik, sinir, this.risk);
        let kazanc = 0;
        for (const [d, , n, ek] of this.kayit) if (!(this.sure[d] + ek <= ESIK) && s[d] + ek <= ESIK) kazanc += n;
        if (!en || kazanc > en.kazanc) en = { ...a, kazanc };
      }
      return en && en.kazanc > 0 ? en : null;
    }

    // ---- oneri: guclendirilince en cok kisiyi geri getiren yol kesimi
    // Aday kesimler: disarida kalan nufusa 1 km'den yakin olanlar; her biri icin tam yeniden hesap.
    yolOner() {
      const kayip = this.kayiplar(); if (!kayip.size) return null;
      const g = this.g, kx = 88000, ky = 111000, yakin = 1000 * 1000, kd = [...kayip.keys()];
      const simdi = this.Z.kisi, kaynak = this.kaynaklar();
      let en = null;
      this.kesimler.forEach((k, i) => {
        if (this.guclu.has(i)) return;
        const u = g.kaynak[k.kenar[0]];
        if (!kd.some(d => ((g.lat[d] - g.lat[u]) * ky) ** 2 + ((g.lon[d] - g.lon[u]) * kx) ** 2 < yakin)) return;
        this.guclu.add(i);
        const kazanc = this.olc(R.erisimSuresi(g, kaynak, "kapanma", this.acik(), Infinity, this.risk)).kisi - simdi;
        this.guclu.delete(i);
        if (!en || kazanc > en.kazanc) en = { kesim: i, kazanc };
      });
      return en && en.kazanc > 0 ? en : null;
    }

    // kesimin haritada gosterilecek orta noktasi
    kesimOrta(i) {
      const k = this.kesimler[i], j = k.kenar[Math.floor(k.kenar.length / 2)], g = this.g;
      return [g.lat[g.kaynak[j]], g.lon[g.kaynak[j]]];
    }
  }

  if (typeof module !== "undefined" && module.exports) module.exports = { Plan, ESIK }; else { kok.Plan = Plan; kok.PLAN_ESIK = ESIK; }
})(typeof window !== "undefined" ? window : this);
