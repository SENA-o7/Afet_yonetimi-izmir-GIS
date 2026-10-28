// Basit, kutuphanesiz yatay cubuk grafikleri (internetsiz calisir).
// Kurallar: tek eksen, sifirdan baslar; seri rengi sabit sirada (--s1, --s2, --s3); degerler cubugun yaninda
// yazi rengiyle yazilir (renk tek basina anlam tasimaz); 2+ seride lejant; uzerine gelince/dokununca baslik ipucu.
(function (kok) {
  "use strict";
  const kacis = s => String(s).replace(/[&<>"]/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));

  // seriler: [{ad, renk}]  kategoriler: [{ad, degerler: [..]}]  bicim: sayi -> yazi
  function cubuk({ baslik, alt, seriler, kategoriler, bicim = v => v, maks, kaynak }) {
    const m = maks ?? Math.max(1e-9, ...kategoriler.flatMap(k => k.degerler.filter(Number.isFinite)));
    const lejant = seriler.length > 1
      ? `<div class="g-lejant">${seriler.map(s => `<span><i style="background:${s.renk}"></i>${kacis(s.ad)}</span>`).join("")}</div>` : "";
    const govde = kategoriler.map(k => `<div class="g-kat"><span>${kacis(k.ad)}</span>${k.degerler.map((v, i) => {
      const w = Number.isFinite(v) ? Math.max(0, 100 * v / m) : 0, ipucu = `${k.ad} · ${seriler[i].ad}: ${bicim(v)}`;
      return `<div class="g-satir" title="${kacis(ipucu)}"><div class="g-iz"><div class="g-cubuk" style="width:${w}%;background:${seriler[i].renk}"></div></div>
        <span class="g-deger">${kacis(bicim(v))}</span></div>`;
    }).join("")}</div>`).join("");
    return `<div class="grafik"><h3>${kacis(baslik)}</h3>${alt ? `<p class="grafik-alt">${alt}</p>` : ""}${lejant}${govde}
      ${kaynak ? `<p class="kaynak">${kaynak}</p>` : ""}</div>`;
  }

  const sayi = v => Number.isFinite(v) ? Math.round(v).toLocaleString("tr-TR") : "–";
  const yuzde = (v, h = 1) => Number.isFinite(v) ? "%" + v.toLocaleString("tr-TR", { minimumFractionDigits: h, maximumFractionDigits: h }) : "–";

  kok.Grafik = { cubuk, sayi, yuzde, kacis };
})(window);
