"use strict";
/* YerelİK – tek sayfa arayüz. Sunucudan gelen tüm metinler textContent ile yazılır (XSS'e karşı). */

const kok = document.getElementById("uygulama");
const durum = { kullanici: null, sekme: null, oturumId: null, mesaj: "", sohbetKok: null, bakiyeYenile: null,
  girisModu: "calisan", secilenGorusme: null };

const ARAC_ADLARI = {
  politika_ara: "Politika araması", izin_bakiyesi_sorgula: "İzin bakiyesi sorgusu",
  izin_talebi_hazirla: "İzin talebi taslağı", izin_taleplerimi_listele: "Talep listesi",
  ik_uzmanina_yonlendir: "İK'ya yönlendirme",
};
const ROL_ADLARI = { calisan: "Çalışan", ik: "İK uzmanı", yonetici: "Yönetici", aday: "Aday" };
const TUR_ADLARI = { yillik: "Yıllık izin", mazeret: "Mazeret izni" };

class ApiHatasi extends Error {
  constructor(kod, mesaj) { super(mesaj); this.kod = kod; }
}

function el(etiket, ozellik = {}, ...cocuklar) {
  const e = document.createElement(etiket);
  for (const [k, v] of Object.entries(ozellik)) {
    if (v === false || v == null) continue;
    if (k === "class") e.className = v;
    else if (k.startsWith("on")) e.addEventListener(k.slice(2), v);
    else e.setAttribute(k, v === true ? "" : v);
  }
  for (const c of cocuklar.flat()) {
    if (c == null || c === false) continue;
    e.append(c.nodeType ? c : document.createTextNode(String(c)));
  }
  return e;
}

function tarihGoster(iso) {
  if (!iso) return "";
  const [y, a, g] = String(iso).slice(0, 10).split("-");
  return `${g}.${a}.${y}`;
}
function zamanGoster(iso) {
  const d = new Date(iso);
  return isNaN(d) ? String(iso) : d.toLocaleString("tr-TR");
}

function hataMetni(veri, kod) {
  const d = veri && veri.detail;
  if (typeof d === "string") return d;
  if (Array.isArray(d)) return d.map((x) => x.msg || JSON.stringify(x)).join("; ");
  return `İstek başarısız (HTTP ${kod})`;
}

async function api(yol, { yontem = "GET", govde } = {}) {
  const baslik = { "Content-Type": "application/json" };
  const token = sessionStorage.getItem("token");
  if (token) baslik.Authorization = "Bearer " + token;
  let yanit;
  try {
    yanit = await fetch(yol, { method: yontem, headers: baslik, body: govde === undefined ? undefined : JSON.stringify(govde) });
  } catch (_) {
    throw new ApiHatasi(0, "Sunucuya ulaşılamıyor. Bağlantınızı kontrol edip tekrar deneyin.");
  }
  let veri = null;
  try { veri = await yanit.json(); } catch (_) { /* gövde yok */ }
  if (yanit.status === 401 && yol !== "/auth/giris" && yol !== "/aday/giris") {
    oturumuKapat("Oturumunuzun süresi doldu. Lütfen yeniden giriş yapın.");
    throw new ApiHatasi(401, "Oturum sona erdi");
  }
  if (!yanit.ok) throw new ApiHatasi(yanit.status, hataMetni(veri, yanit.status));
  return veri;
}

function oturumuKapat(mesaj = "") {
  sessionStorage.removeItem("token"); sessionStorage.removeItem("tip");
  durum.kullanici = null; durum.sekme = null; durum.oturumId = null; durum.mesaj = mesaj;
  durum.sohbetKok = null; durum.bakiyeYenile = null; durum.secilenGorusme = null; durum.girisModu = "calisan";
  goster();
}

/* ---------------- giriş ---------------- */
function adayGirisEkrani() {
  const hata = el("div", { class: "hata-kutu", role: "alert", hidden: true });
  const kod = el("input", { id: "aday-kodu", type: "text", autocomplete: "off", required: true, maxlength: "20", placeholder: "ADY-001" });
  const dugme = el("button", { class: "btn", type: "submit" }, "Giriş yap");
  const form = el("form", {
    onsubmit: async (ev) => {
      ev.preventDefault(); hata.hidden = true; dugme.disabled = true;
      try {
        const r = await api("/aday/giris", { yontem: "POST", govde: { kod: kod.value } });
        sessionStorage.setItem("token", r.token); sessionStorage.setItem("tip", "aday");
        durum.mesaj = ""; durum.kullanici = null;
        goster();
      } catch (e) { hata.textContent = e.message; hata.hidden = false; dugme.disabled = false; }
    },
  }, el("div", { class: "alan" }, el("label", { for: "aday-kodu" }, "Aday kodunuz"), kod,
      el("span", { class: "ipucu" }, "Size e-posta ile iletilen kodu girin. Adınız veya kişisel bilgileriniz istenmez.")), hata, dugme);
  return el("main", {}, el("div", { class: "kart giris" },
    el("h1", {}, "Aday ön görüşmesi"),
    el("p", { class: "ipucu" }, "Bu görüşme yapay zekâ destekli bir asistan tarafından yürütülür; sonucu bir İK uzmanı değerlendirir."),
    durum.mesaj ? el("div", { class: "bilgi-kutu", role: "status" }, durum.mesaj) : null, form,
    el("p", { class: "demo" }, "Demo kodlar: ADY-001, ADY-002, ADY-003 · ",
      el("button", { type: "button", onclick: () => { durum.girisModu = "calisan"; goster(); } }, "Çalışan / İK girişi"))));
}

function girisEkrani() {
  if (durum.girisModu === "aday") return adayGirisEkrani();
  const hata = el("div", { class: "hata-kutu", role: "alert", hidden: true });
  const eposta = el("input", { id: "eposta", type: "email", autocomplete: "username", required: true });
  const sifre = el("input", { id: "sifre", type: "password", autocomplete: "current-password", required: true });
  const dugme = el("button", { class: "btn", type: "submit" }, "Giriş yap");
  const form = el("form", {
    onsubmit: async (ev) => {
      ev.preventDefault();
      hata.hidden = true; dugme.disabled = true;
      try {
        const r = await api("/auth/giris", { yontem: "POST", govde: { eposta: eposta.value, sifre: sifre.value } });
        sessionStorage.setItem("token", r.token);
        durum.kullanici = r.kullanici; durum.mesaj = ""; durum.sekme = null;
        goster();
      } catch (e) {
        hata.textContent = e.message; hata.hidden = false; dugme.disabled = false;
      }
    },
  },
    el("div", { class: "alan" }, el("label", { for: "eposta" }, "E-posta"), eposta),
    el("div", { class: "alan" }, el("label", { for: "sifre" }, "Şifre"), sifre),
    hata, dugme);
  const demo = el("p", { class: "demo" }, "Demo kullanıcılar (şifre: Demo123!): ",
    ...[["Elif (çalışan)", "elif.sahin@ornek.com.tr"], ["Ayşe (İK)", "ayse.demir@ornek.com.tr"], ["Mert (yönetici)", "mert.kaya@ornek.com.tr"]]
      .flatMap(([ad, ep], i) => [i ? " · " : "", el("button", { type: "button", onclick: () => { eposta.value = ep; sifre.value = "Demo123!"; sifre.focus(); } }, ad)]));
  return el("main", {}, el("div", { class: "kart giris" },
    el("h1", {}, "YerelİK"),
    el("p", { class: "ipucu" }, "Şirket içinde çalışan yapay zekâ destekli İK asistanı. Verileriniz şirket dışına çıkmaz."),
    durum.mesaj ? el("div", { class: "bilgi-kutu", role: "status" }, durum.mesaj) : null,
    form, demo,
    el("p", { class: "demo" }, "Aday mısınız? ", el("button", { type: "button", onclick: () => { durum.girisModu = "aday"; goster(); } }, "Aday kodu ile giriş"))));
}

/* ---------------- ortak iskelet ---------------- */
function sekmeListesi() {
  const rol = durum.kullanici.rol;
  const s = [["asistan", "Asistan"]];
  if (rol === "ik" || rol === "yonetici") s.push(["talepler", "Bekleyen izin talepleri"]);
  if (rol === "ik") s.push(["yonlendirmeler", "İK'ya yönlendirilen sorular"], ["denetim", "Denetim kaydı"], ["adaylar", "Aday görüşmeleri"]);
  return s;
}

function iskelet() {
  const k = durum.kullanici;
  const sekmeler = sekmeListesi();
  if (!sekmeler.some(([id]) => id === durum.sekme)) durum.sekme = sekmeler[0][0];
  const icerik = el("main", { id: "icerik" });
  const ust = el("header", { class: "ust" },
    el("div", { class: "ust-ic" },
      el("span", { class: "marka" }, "YerelİK"),
      el("div", { class: "kullanici" }, `${k.ad} ${k.soyad}`, el("span", { class: "rozet-rol" }, ROL_ADLARI[k.rol] || k.rol),
        el("button", { class: "btn ikincil kucuk", onclick: () => oturumuKapat() }, "Çıkış"))),
    sekmeler.length > 1 ? el("div", { class: "sekmeler", role: "tablist" }, sekmeler.map(([id, ad]) =>
      el("button", { class: "sekme", role: "tab", "aria-selected": String(id === durum.sekme),
        onclick: () => { durum.sekme = id; durum.secilenGorusme = null; goster(); } }, ad))) : null);
  return [ust, icerik];
}

async function sekmeIcerigi(icerik) {
  const harita = { asistan: asistanEkrani, talepler: taleplerPaneli, yonlendirmeler: yonlendirmelerPaneli,
    denetim: denetimPaneli, adaylar: adaylarPaneli };
  await harita[durum.sekme](icerik);
}

/* ---------------- çalışan: asistan ---------------- */
function bakiyeKarti(b) {
  const hak = b.hak_gun || 0;
  const yuzde = (x) => (hak ? Math.min(100, (x / hak) * 100) : 0);
  return el("div", { class: "bakiye" },
    el("div", { class: "bakiye-ust" }, el("span", {}, TUR_ADLARI[b.tur] || b.tur), el("span", {}, `${hak} gün hak`)),
    el("div", { class: "kalan" }, `${b.kalan_gun}`, el("span", { class: "ipucu" }, " gün kaldı")),
    el("div", { class: "cubuk", role: "img", "aria-label": `${b.kullanilan_gun} gün kullanıldı, ${b.onay_bekleyen_gun} gün onay bekliyor` },
      el("span", { class: "kul", style: `width:${yuzde(b.kullanilan_gun)}%` }),
      el("span", { class: "bek", style: `width:${yuzde(b.onay_bekleyen_gun)}%` })),
    el("div", { class: "bakiye-alt" }, `Kullanılan: ${b.kullanilan_gun} · Onay bekleyen: ${b.onay_bekleyen_gun}`));
}

async function bakiyeYukle(kutu) {
  try {
    const r = await api("/izin-bakiyem");
    kutu.replaceChildren(el("h3", {}, `İzin bakiyem (${r.yil})`),
      ...(r.bakiyeler.length ? r.bakiyeler.map(bakiyeKarti) : [el("p", { class: "bos" }, "Bakiye bilgisi bulunamadı.")]));
  } catch (e) {
    if (e.kod !== 401) kutu.replaceChildren(el("h3", {}, "İzin bakiyem"), el("div", { class: "hata-kutu" }, e.message));
  }
}

function asistanEkrani(icerik) {
  if (durum.sohbetKok) {  // sekme değişiminde sohbet kaybolmasın
    icerik.replaceChildren(durum.sohbetKok);
    durum.bakiyeYenile();
    return;
  }
  const mesajlar = el("div", { class: "mesajlar", id: "mesajlar", role: "log", "aria-live": "polite", "aria-label": "Sohbet" });
  const bakiyeKutusu = el("div", { class: "kart yan-bakiye" }, el("h3", {}, "İzin bakiyem"), el("p", { class: "bos" }, "Yükleniyor…"));
  const girdi = el("textarea", { id: "girdi", rows: "1", maxlength: "2000", placeholder: "Sorunuzu yazın… (Enter: gönder, Shift+Enter: yeni satır)", "aria-label": "Mesajınız" });
  const gonder = el("button", { class: "btn", type: "button" }, "Gönder");
  let mesgul = false;

  const kaydir = () => { mesajlar.scrollTop = mesajlar.scrollHeight; };
  const ekle = (sinif, ...c) => { const b = el("div", { class: `balon ${sinif}` }, ...c); mesajlar.append(b); kaydir(); return b; };

  ekle("asistan-b", `Merhaba ${durum.kullanici.ad}! Ben YerelİK, yapay zekâ destekli İK asistanıyım (insan değilim). İzin bakiyenizi sorabilir, izin talebi hazırlatabilir ya da şirket politikalarıyla ilgili soru sorabilirsiniz.`);

  function talepKarti(t, balon) {
    const durumSatiri = el("div", { class: "talep-eylem" });
    const onayla = el("button", { class: "btn", type: "button" }, "Onayla");
    const vazgec = el("button", { class: "btn ikincil", type: "button" }, "Vazgeç");
    onayla.addEventListener("click", async () => {
      onayla.disabled = vazgec.disabled = true;
      try {
        const r = await api(`/izin-talepleri/${t.talep_id}/onayla`, { yontem: "POST" });
        durumSatiri.replaceChildren(el("span", { class: "durum ok" }, `✓ Talebiniz gönderildi (durum: ${r.durum}). İK/yönetici kararı beklenecek.`));
        bakiyeYukle(bakiyeKutusu);
      } catch (e) {
        onayla.disabled = vazgec.disabled = false;
        if (e.kod !== 401) durumSatiri.append(el("span", { class: "durum no", role: "alert" }, e.message));
      }
    });
    vazgec.addEventListener("click", () => durumSatiri.replaceChildren(el("span", { class: "durum" }, "Taslaktan vazgeçildi; talep gönderilmedi.")));
    durumSatiri.append(onayla, vazgec);
    balon.append(el("div", { class: "talep-karti" }, el("h4", {}, "İzin talebi taslağı – onayınız gerekiyor"),
      el("dl", {}, el("dt", {}, "Tür"), el("dd", {}, TUR_ADLARI[t.tur] || t.tur),
        el("dt", {}, "Tarih"), el("dd", {}, `${tarihGoster(t.baslangic)} – ${tarihGoster(t.bitis)}`),
        el("dt", {}, "İş günü"), el("dd", {}, String(t.is_gunu)),
        t.aciklama ? [el("dt", {}, "Açıklama"), el("dd", {}, t.aciklama)] : null),
      durumSatiri));
  }

  async function yolla(metin) {
    metin = metin.trim();
    if (!metin || mesgul) return;
    mesgul = true; gonder.disabled = true; girdi.value = "";
    ekle("kullanici-b", metin);
    const yaziyor = el("div", { class: "yaziyor", role: "status" }, "Asistan yazıyor",
      el("span", { class: "nokta" }), el("span", { class: "nokta" }), el("span", { class: "nokta" }));
    mesajlar.append(yaziyor); kaydir();
    try {
      const r = await api("/sohbet", { yontem: "POST", govde: { mesaj: metin, oturum_id: durum.oturumId } });
      durum.oturumId = r.oturum_id;
      yaziyor.remove();
      const balon = ekle("asistan-b", r.cevap);
      const kaynaklar = [...new Map((r.kaynaklar || []).filter((x) => x.kaynak).map((x) => [x.kaynak, x])).values()];
      const araclar = [...new Set(r.araclar || [])];
      if (kaynaklar.length || araclar.length) {
        balon.append(el("div", { class: "etiketler" },
          kaynaklar.map((x) => el("span", { class: "etiket kaynak", title: x.baslik || "" }, `📄 ${x.kaynak}`)),
          araclar.map((a) => el("span", { class: "etiket" }, `⚙ ${ARAC_ADLARI[a] || a}`))));
      }
      if (r.taslak_talep) talepKarti(r.taslak_talep, balon);
      balon.append(el("div", { class: "yapay-not" }, r.engellendi ? "Güvenlik filtresi bu isteği engelledi." : "Bu cevap yapay zekâ tarafından üretilmiştir."));
      kaydir();
    } catch (e) {
      yaziyor.remove();
      if (e.kod === 503) ekle("hata-b", "Yapay zekâ modeli şu anda kapalı veya yanıt vermiyor. Lütfen birkaç dakika sonra tekrar deneyin; acil konularda İK ekibiyle doğrudan iletişime geçebilirsiniz.");
      else if (e.kod !== 401) ekle("hata-b", e.message);
    } finally {
      mesgul = false; gonder.disabled = false; girdi.focus();
    }
  }

  gonder.addEventListener("click", () => yolla(girdi.value));
  girdi.addEventListener("keydown", (ev) => {
    if (ev.key === "Enter" && !ev.shiftKey && !ev.isComposing) { ev.preventDefault(); yolla(girdi.value); }
  });
  girdi.addEventListener("input", () => { girdi.style.height = "auto"; girdi.style.height = Math.min(girdi.scrollHeight, 140) + "px"; });

  const oneriler = el("div", { class: "oneriler" }, ["Kaç gün iznim kaldı?", "Yıllık izin süreleri nelerdir?", "Gelecek pazartesiden itibaren 2 gün izin almak istiyorum"]
    .map((m) => el("button", { class: "oneri", type: "button", onclick: () => yolla(m) }, m)));
  const yeni = el("button", { class: "btn ikincil kucuk", type: "button", onclick: () => { durum.oturumId = null; durum.sohbetKok = null; goster(); } }, "Yeni sohbet");

  durum.sohbetKok = el("div", { class: "izgara" },
    el("section", { class: "kart sohbet", "aria-label": "Asistan sohbeti" }, mesajlar, oneriler,
      el("div", { class: "yazma" }, girdi, gonder)),
    el("aside", { class: "yan" }, bakiyeKutusu, el("div", { style: "margin-top:12px" }, yeni)));
  durum.bakiyeYenile = () => bakiyeYukle(bakiyeKutusu);
  icerik.replaceChildren(durum.sohbetKok);
  durum.bakiyeYenile();
  girdi.focus();
}

/* ---------------- İK / yönetici panelleri ---------------- */
function yukleniyor(icerik, baslik) {
  icerik.replaceChildren(el("div", { class: "kart" }, el("h2", {}, baslik), el("p", { class: "bos" }, "Yükleniyor…")));
}
function hataKutusu(icerik, baslik, e) {
  if (e.kod === 401) return;
  icerik.replaceChildren(el("div", { class: "kart" }, el("h2", {}, baslik), el("div", { class: "hata-kutu", role: "alert" }, e.message)));
}

async function taleplerPaneli(icerik) {
  const baslik = "Bekleyen izin talepleri";
  yukleniyor(icerik, baslik);
  try {
    const talepler = await api("/ik/izin-talepleri");
    const liste = el("div", { class: "liste" });
    const kart = el("div", { class: "kart" }, el("h2", {}, baslik),
      el("p", { class: "ipucu" }, "Asistan karar vermez; izin talepleri burada İK/yönetici tarafından karara bağlanır."), liste);
    const doldur = () => {
      liste.replaceChildren(...(talepler.length ? talepler.map(talepSatiri) : [el("p", { class: "bos" }, "Bekleyen talep yok.")]));
    };
    function talepSatiri(t) {
      const sonuc = el("span", { class: "durum" });
      const karar = async (k, dugmeler) => {
        if (k === "reddedildi" && !confirm(`${t.ad_soyad} adlı çalışanın talebi reddedilsin mi?`)) return;
        dugmeler.forEach((d) => (d.disabled = true));
        try {
          await api(`/ik/izin-talepleri/${t.talep_id}/karar`, { yontem: "POST", govde: { karar: k } });
          const i = talepler.indexOf(t); if (i >= 0) talepler.splice(i, 1);
          doldur();
        } catch (e) {
          dugmeler.forEach((d) => (d.disabled = false));
          if (e.kod !== 401) { sonuc.className = "durum no"; sonuc.textContent = e.message; }
        }
      };
      const onay = el("button", { class: "btn kucuk", type: "button" }, "Onayla");
      const red = el("button", { class: "btn tehlike kucuk", type: "button" }, "Reddet");
      onay.addEventListener("click", () => karar("onaylandi", [onay, red]));
      red.addEventListener("click", () => karar("reddedildi", [onay, red]));
      return el("div", { class: "kart satir-kart" },
        el("div", {}, el("strong", {}, `${t.ad_soyad} (${t.sicil_no})`),
          el("div", { class: "meta" }, `${TUR_ADLARI[t.tur] || t.tur} · ${tarihGoster(t.baslangic)} – ${tarihGoster(t.bitis)} · ${t.is_gunu} iş günü`),
          t.aciklama ? el("div", { class: "meta" }, `Açıklama: ${t.aciklama}`) : null, sonuc),
        el("div", { class: "talep-eylem" }, onay, red));
    }
    doldur();
    icerik.replaceChildren(kart);
  } catch (e) { hataKutusu(icerik, baslik, e); }
}

function tablo(basliklar, satirlar) {
  if (!satirlar.length) return el("p", { class: "bos" }, "Kayıt yok.");
  return el("div", { class: "tablo-kap" }, el("table", { class: "tablo" },
    el("thead", {}, el("tr", {}, basliklar.map((b) => el("th", { scope: "col" }, b)))),
    el("tbody", {}, satirlar.map((s) => el("tr", {}, s.map((h) => el("td", {}, h)))))));
}

async function yonlendirmelerPaneli(icerik) {
  const baslik = "İK'ya yönlendirilen sorular";
  yukleniyor(icerik, baslik);
  try {
    const r = await api("/ik/yonlendirmeler");
    icerik.replaceChildren(el("div", { class: "kart" }, el("h2", {}, baslik),
      el("p", { class: "ipucu" }, "Asistanın cevaplayamadığı veya hassas bulduğu sorular (kişisel veriler maskelenmiştir)."),
      tablo(["#", "Zaman", "Çalışan no", "Soru", "Durum"], r.map((x) => [x.id, zamanGoster(x.olusturma), x.calisan_id, x.soru, x.durum]))));
  } catch (e) { hataKutusu(icerik, baslik, e); }
}

async function denetimPaneli(icerik) {
  const baslik = "Denetim kaydı";
  yukleniyor(icerik, baslik);
  try {
    const r = await api("/ik/denetim?limit=200");
    icerik.replaceChildren(el("div", { class: "kart" }, el("h2", {}, baslik),
      el("p", { class: "ipucu" }, "Son 200 kayıt. Yapay zekâ çıktıları ve tüm işlemler kaydedilir; kişisel veriler maskelidir."),
      tablo(["#", "Zaman", "Kullanıcı", "Eylem", "Ayrıntı"], r.map((x) => [x.id, zamanGoster(x.zaman), x.kullanici_id ?? "-", x.eylem,
        el("details", {}, el("summary", {}, "göster"), el("pre", {}, x.detay))]))));
  } catch (e) { hataKutusu(icerik, baslik, e); }
}

/* ---------------- aday ekranı (E4) ---------------- */
async function adayEkrani() {
  const ust = el("header", { class: "ust" }, el("div", { class: "ust-ic" }, el("span", { class: "marka" }, "YerelİK · Aday ön görüşmesi"),
    el("div", { class: "kullanici" }, el("span", { id: "aday-rozet" }, ""), el("span", { class: "rozet-rol" }, "Aday"),
      el("button", { class: "btn ikincil kucuk", onclick: () => oturumuKapat() }, "Çıkış"))));
  const icerik = el("main", { id: "icerik" });
  kok.replaceChildren(ust, icerik);
  let d;
  try { d = await api("/aday/gorusme"); } catch (e) { if (e.kod !== 401) icerik.replaceChildren(el("div", { class: "hata-kutu" }, e.message)); return; }
  document.getElementById("aday-rozet").textContent = `${d.aday_kodu} · ${d.pozisyon}`;
  if (d.durum === "tamamlandi") return adayBitti(icerik);
  if (d.durum === "bekliyor") return adayBilgilendirme(icerik, d);
  return adayGorusme(icerik, d);
}

function adayBitti(icerik, mesaj) {
  icerik.replaceChildren(el("div", { class: "kart giris" }, el("h2", {}, "Görüşmeniz tamamlandı"),
    el("p", {}, mesaj || "Teşekkür ederiz. Cevaplarınız İK uzmanımıza iletildi; sonuç size İK ekibi tarafından bildirilecektir."),
    el("p", { class: "ipucu" }, "Bu pencereyi kapatabilirsiniz.")));
}

function adayBilgilendirme(icerik, d) {
  const onay = el("input", { type: "checkbox", id: "onay" });
  const basla = el("button", { class: "btn", type: "button", disabled: true }, "Görüşmeye başla");
  const hata = el("div", { class: "hata-kutu", role: "alert", hidden: true });
  const insan = el("button", { class: "btn ikincil", type: "button" }, "Bir İK uzmanıyla görüşmek istiyorum");
  const bilgi = el("p", { class: "durum ok", role: "status" });
  onay.addEventListener("change", () => (basla.disabled = !onay.checked));
  basla.addEventListener("click", async () => {
    basla.disabled = true; hata.hidden = true;
    try { const r = await api("/aday/gorusme/basla", { yontem: "POST", govde: { onay: true } }); adayGorusme(icerik, r); }
    catch (e) { hata.textContent = e.message; hata.hidden = false; basla.disabled = false; }
  });
  insan.addEventListener("click", async () => {
    insan.disabled = true;
    try { const r = await api("/aday/insan-gorusmesi-talep", { yontem: "POST" }); bilgi.textContent = "✓ " + r.mesaj; }
    catch (e) { insan.disabled = false; if (e.kod !== 401) { hata.textContent = e.message; hata.hidden = false; } }
  });
  icerik.replaceChildren(el("div", { class: "kart giris", style: "max-width:680px" },
    el("h2", {}, `${d.pozisyon} – ön görüşme`),
    el("div", { class: "bilgi-kutu" }, d.bilgilendirme),
    el("p", {}, `Görüşme ${d.toplam} sorudan oluşur. Bazı cevaplarınız kısa ya da belirsizse asistan en fazla bir takip sorusu sorabilir.`),
    el("div", { class: "alan", style: "grid-template-columns:auto 1fr;align-items:start;gap:8px" }, onay,
      el("label", { for: "onay" }, "Bilgilendirmeyi okudum; yapay zekâ asistanıyla görüşmeyi ve cevaplarımın İK uzmanınca değerlendirilmesini kabul ediyorum.")),
    hata, el("div", { class: "talep-eylem" }, basla, insan), bilgi));
}

function adayGorusme(icerik, d0) {
  const ilerleme = el("div", { class: "ilerleme-yazi" });
  const cubuk = el("span", { style: "width:0%" });
  const mesajlar = el("div", { class: "mesajlar", role: "log", "aria-live": "polite", "aria-label": "Görüşme" });
  const girdi = el("textarea", { id: "girdi", rows: "3", maxlength: "4000", "aria-label": "Cevabınız", placeholder: "Cevabınızı yazın… (Enter: gönder, Shift+Enter: yeni satır)" });
  const gonder = el("button", { class: "btn", type: "button" }, "Gönder");
  let mesgul = false;
  const kaydir = () => { mesajlar.scrollTop = mesajlar.scrollHeight; };
  const ekle = (sinif, ...c) => { const b = el("div", { class: `balon ${sinif}` }, ...c); mesajlar.append(b); kaydir(); return b; };
  const guncelle = (d) => {
    ilerleme.textContent = d.takip ? `Soru ${d.sira} / ${d.toplam} · takip sorusu` : `Soru ${d.sira} / ${d.toplam}`;
    cubuk.style.width = `${Math.round(((d.sira - (d.takip ? 0 : 1)) / d.toplam) * 100)}%`;
  };
  guncelle(d0);
  ekle("asistan-b", d0.takip ? "Takip sorusu: " + d0.soru : d0.soru);
  async function yolla() {
    const metin = girdi.value.trim();
    if (!metin || mesgul) return;
    mesgul = true; gonder.disabled = true; girdi.value = "";
    ekle("kullanici-b", metin);
    const bekle = el("div", { class: "yaziyor", role: "status" }, "Asistan yazıyor", el("span", { class: "nokta" }), el("span", { class: "nokta" }), el("span", { class: "nokta" }));
    mesajlar.append(bekle); kaydir();
    try {
      const r = await api("/aday/gorusme/cevap", { yontem: "POST", govde: { cevap: metin } });
      bekle.remove();
      if (r.tur === "bitti") { adayBitti(icerik, r.metin); return; }
      ekle("asistan-b", (r.tur === "takip" ? "Takip sorusu: " : "") + r.metin);
      guncelle({ sira: r.sira, toplam: r.toplam, takip: r.tur === "takip" });
    } catch (e) {
      bekle.remove();
      if (e.kod !== 401) { ekle("hata-b", e.message); girdi.value = metin; }
    } finally { mesgul = false; gonder.disabled = false; girdi.focus(); }
  }
  gonder.addEventListener("click", yolla);
  girdi.addEventListener("keydown", (ev) => { if (ev.key === "Enter" && !ev.shiftKey && !ev.isComposing) { ev.preventDefault(); yolla(); } });
  icerik.replaceChildren(el("div", { class: "kart sohbet", style: "max-width:820px;margin:0 auto;height:calc(100vh - 180px)" },
    el("div", { style: "padding:12px 16px;border-bottom:1px solid var(--cizgi)" }, ilerleme, el("div", { class: "cubuk" }, cubuk),
      el("div", { class: "ipucu" }, "Lütfen adınız, yaşınız, cinsiyetiniz gibi kişisel bilgileri cevaplarınıza yazmayın.")),
    mesajlar, el("div", { class: "yazma" }, girdi, gonder)));
  girdi.focus();
}

/* ---------------- İK: aday görüşmeleri (E4) ---------------- */
function puanKarti(p, yenile) {
  const sonuc = el("div", { class: "durum no", role: "alert", hidden: true });
  const alan = el("div");
  const rozet = p.onerilen_puan == null ? el("span", { class: "rozet uyari" }, "Otomatik öneri yok")
    : p.kanit_dogrulandi ? el("span", { class: "rozet ok" }, "✓ Kanıt cevapta bulundu")
      : el("span", { class: "rozet uyari" }, p.kanit ? "⚠ Kanıt cevapta bulunamadı" : "⚠ Kanıt belirtilmedi");
  const kaydet = async (govde) => {
    sonuc.hidden = true;
    try { await api(`/ik/puan/${p.id}`, { yontem: "POST", govde }); yenile(); }
    catch (e) { if (e.kod !== 401) { sonuc.textContent = e.message; sonuc.hidden = false; } }
  };
  function degistirFormu() {
    const puan = el("select", { id: `puan-${p.id}`, "aria-label": "Nihai puan" }, [1, 2, 3, 4, 5].map((n) => el("option", { value: String(n) }, String(n))));
    const gerekce = el("textarea", { rows: "2", maxlength: "1000", "aria-label": "Değişiklik gerekçesi", placeholder: "Gerekçe (zorunlu)" });
    alan.replaceChildren(el("div", { class: "alan" }, el("label", {}, "Nihai puan (1-5)", puan), gerekce),
      el("div", { class: "talep-eylem" }, el("button", { class: "btn kucuk", type: "button", onclick: () => kaydet({ karar: "degistir", puan: Number(puan.value), gerekce: gerekce.value }) }, "Kaydet"),
        el("button", { class: "btn ikincil kucuk", type: "button", onclick: () => alan.replaceChildren(dugmeler()) }, "Vazgeç")));
  }
  function dugmeler() {
    return el("div", { class: "talep-eylem" },
      el("button", { class: "btn kucuk", type: "button", disabled: p.onerilen_puan == null, onclick: () => kaydet({ karar: "kabul" }) }, "Öneriyi kabul et"),
      el("button", { class: "btn ikincil kucuk", type: "button", onclick: degistirFormu }, p.onerilen_puan == null ? "Puan gir" : "Puanı değiştir"));
  }
  alan.append(dugmeler());
  return el("div", { class: "kart puan-karti" },
    el("div", { class: "puan-ust" }, el("div", {}, el("strong", {}, p.kriter), el("div", { class: "ipucu" }, `${p.kriter_aciklama} (ağırlık: ${p.agirlik})`)),
      el("div", { class: "puan-buyuk", "aria-label": "Önerilen puan" }, p.onerilen_puan == null ? "–" : `${p.onerilen_puan}/5`, el("small", {}, "öneri"))),
    p.kanit ? el("blockquote", { class: "kanit" }, p.kanit) : el("p", { class: "ipucu" }, "Kanıt alıntısı yok."),
    rozet, p.gerekce ? el("p", {}, el("strong", {}, "Gerekçe: "), p.gerekce) : null,
    p.nihai_puan != null ? el("p", { class: "durum ok" }, `İK nihai puanı: ${p.nihai_puan}/5`, p.degisiklik_gerekcesi ? ` (değiştirildi – gerekçe: ${p.degisiklik_gerekcesi})` : " (öneri kabul edildi)") : null,
    alan, sonuc);
}

async function gorusmeDetayi(icerik, id) {
  yukleniyor(icerik, "Görüşme");
  try {
    const g = await api(`/ik/gorusmeler/${id}`);
    const yenile = () => gorusmeDetayi(icerik, id);
    icerik.replaceChildren(el("div", { class: "liste" },
      el("div", { class: "kart" }, el("button", { class: "btn ikincil kucuk", onclick: () => { durum.secilenGorusme = null; goster(); } }, "← Listeye dön"),
        el("h2", { style: "margin-top:10px" }, `${g.aday_kodu} · ${g.pozisyon}`),
        el("div", { class: "bilgi-kutu" }, g.bilgi),
        g.uyari ? el("div", { class: "hata-kutu", role: "alert" }, "⚠ " + g.uyari) : null,
        g.insan_gorusmesi_talebi ? el("div", { class: "bilgi-kutu" }, "Aday ön görüşmeyi bir İK uzmanıyla yapmayı talep etti (IK-POL-05 Madde 3).") : null,
        el("h3", {}, "Özet (yapay zekâ üretimi)"), el("p", {}, g.ozet || "Henüz özet yok (görüşme sürüyor)."),
        g.puanlama_notu ? el("p", { class: "ipucu" }, "Puanlama notu: " + g.puanlama_notu) : null),
      el("div", { class: "kart" }, el("h3", {}, "Soru ve cevaplar"),
        g.cevaplar.map((c, i) => el("details", {}, el("summary", {}, `Soru ${i + 1}: ${c.soru}`),
          el("p", {}, el("strong", {}, "Cevap: "), c.cevap),
          c.takip_sorusu ? [el("p", {}, el("strong", {}, "Takip sorusu: "), c.takip_sorusu), el("p", {}, el("strong", {}, "Takip cevabı: "), c.takip_cevabi || "(cevaplanmadı)")] : null))),
      el("h3", {}, "Kriter bazlı puan önerileri"),
      ...(g.puanlar.length ? g.puanlar.map((p) => puanKarti(p, yenile)) : [el("p", { class: "bos" }, "Görüşme tamamlanınca öneriler burada görünür.")])));
  } catch (e) { hataKutusu(icerik, "Görüşme", e); }
}

async function adaylarPaneli(icerik) {
  if (durum.secilenGorusme) return gorusmeDetayi(icerik, durum.secilenGorusme);
  const baslik = "Aday görüşmeleri";
  yukleniyor(icerik, baslik);
  try {
    const r = await api("/ik/gorusmeler");
    icerik.replaceChildren(el("div", { class: "kart" }, el("h2", {}, baslik),
      el("p", { class: "ipucu" }, "Adaylar yalnızca takma kodla görünür. Puanlar yapay zekâ önerisidir; nihai karar İK uzmanına aittir."),
      r.length ? el("div", { class: "tablo-kap" }, el("table", { class: "tablo" },
        el("thead", {}, el("tr", {}, ["Aday", "Pozisyon", "Durum", "Bitiş", "Nihai puan", "Notlar", ""].map((b) => el("th", { scope: "col" }, b)))),
        el("tbody", {}, r.map((x) => el("tr", {}, el("td", {}, x.aday_kodu), el("td", {}, x.pozisyon), el("td", {}, x.durum === "tamamlandi" ? "Tamamlandı" : "Devam ediyor"),
          el("td", {}, x.bitis ? zamanGoster(x.bitis) : "-"), el("td", {}, `${x.nihai_puan_sayisi}/${x.puan_sayisi}`),
          el("td", {}, x.insan_gorusmesi_talebi ? el("span", { class: "rozet uyari" }, "İnsan görüşmesi talebi") : null, " ", x.uyari ? el("span", { class: "rozet uyari" }, "Uyarı") : null),
          el("td", {}, el("button", { class: "btn kucuk", onclick: () => { durum.secilenGorusme = x.id; goster(); } }, "İncele"))))))) : el("p", { class: "bos" }, "Henüz görüşme yok.")));
  } catch (e) { hataKutusu(icerik, baslik, e); }
}

/* ---------------- ana akış ---------------- */
async function goster() {
  if (!sessionStorage.getItem("token")) { durum.kullanici = null; kok.replaceChildren(girisEkrani()); return; }
  if (sessionStorage.getItem("tip") === "aday") return adayEkrani();
  if (!durum.kullanici) {
    try { durum.kullanici = await api("/ben"); } catch (_) { return; }
  }
  const [ust, icerik] = iskelet();
  kok.replaceChildren(ust, icerik);
  await sekmeIcerigi(icerik);
}

goster();
