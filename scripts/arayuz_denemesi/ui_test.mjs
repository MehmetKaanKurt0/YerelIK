import { spawn } from "node:child_process";
import { writeFileSync, mkdirSync, mkdtempSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";

const EDGE = process.env.TARAYICI || "C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe";
const EKRAN = process.argv[2];            // ekran görüntüleri klasörü
const SONUC = process.argv[3];            // json çıktı
mkdirSync(EKRAN, { recursive: true });
const profil = mkdtempSync(join(tmpdir(), "edge-"));
const edge = spawn(EDGE, ["--headless=new", "--remote-debugging-port=9333", `--user-data-dir=${profil}`,
  "--window-size=1280,900", "--no-first-run", "--disable-gpu", "about:blank"], { stdio: "ignore" });
const bekle = (ms) => new Promise((r) => setTimeout(r, ms));
const sonuclar = []; const konsolHatalari = []; const cspIhlalleri = [];
const kontrol = (ad, ok, ayrinti = "") => { sonuclar.push({ ad, ok: !!ok, ayrinti: String(ayrinti) }); console.log(ok ? "PASS" : "FAIL", ad, ayrinti); };

let ws, id = 0; const bekleyen = new Map();
async function baglan() {
  for (let i = 0; i < 40; i++) {
    try {
      const l = await (await fetch("http://127.0.0.1:9333/json")).json();
      const s = l.find((x) => x.type === "page");
      if (s) { ws = new WebSocket(s.webSocketDebuggerUrl); break; }
    } catch (_) {}
    await bekle(250);
  }
  await new Promise((r) => (ws.onopen = r));
  ws.onmessage = (m) => {
    const d = JSON.parse(m.data);
    if (d.id && bekleyen.has(d.id)) { bekleyen.get(d.id)(d); bekleyen.delete(d.id); }
    else if (d.method === "Runtime.exceptionThrown") konsolHatalari.push(d.params.exceptionDetails.text + " " + (d.params.exceptionDetails.exception?.description || ""));
    else if (d.method === "Log.entryAdded" && d.params.entry.text.includes("Content Security Policy")) cspIhlalleri.push(d.params.entry.text);
    else if (d.method === "Runtime.consoleAPICalled" && d.params.type === "error") konsolHatalari.push(d.params.args.map((a) => a.value ?? a.description).join(" "));
  };
}
const cdp = (method, params = {}) => new Promise((res) => { const i = ++id; bekleyen.set(i, res); ws.send(JSON.stringify({ id: i, method, params })); });
async function ev(ifade) {
  const r = await cdp("Runtime.evaluate", { expression: ifade, awaitPromise: true, returnByValue: true });
  if (r.result.exceptionDetails) throw new Error("ev: " + ifade + " → " + JSON.stringify(r.result.exceptionDetails.exception?.description));
  return r.result.result.value;
}
async function kosul(ifade, ms = 8000) { const t = Date.now(); while (Date.now() - t < ms) { try { if (await ev(ifade)) return true; } catch (_) {} await bekle(150); } return false; }
async function foto(ad) { const r = await cdp("Page.captureScreenshot", { format: "png" }); writeFileSync(join(EKRAN, ad + ".png"), Buffer.from(r.result.data, "base64")); }
async function git(url) { await cdp("Page.navigate", { url }); await bekle(300); await kosul("document.readyState==='complete'"); await ev("sessionStorage.clear()"); await cdp("Page.reload"); await bekle(500); await kosul("!!document.querySelector('#uygulama')?.children.length"); }
async function yaz(metin) { await ev("document.querySelector('#girdi').focus()"); await cdp("Input.insertText", { text: metin });
  for (const t of ["keyDown", "keyUp"]) await cdp("Input.dispatchKeyEvent", { type: t, key: "Enter", code: "Enter", windowsVirtualKeyCode: 13, text: t === "keyDown" ? "\r" : undefined }); }
async function girisYap(eposta, sifre = "Demo123!") {
  await ev(`(()=>{document.querySelector('#eposta').value=${JSON.stringify(eposta)};document.querySelector('#sifre').value=${JSON.stringify(sifre)};document.querySelector('form button[type=submit]').click();})()`);
}
const metin = (sel) => ev(`[...document.querySelectorAll(${JSON.stringify(sel)})].map(e=>e.textContent).join(' | ')`);

await baglan();
await cdp("Page.enable"); await cdp("Runtime.enable"); await cdp("Log.enable");

try {
  /* ---------- A: model kapalı sunucu ---------- */
  await git("http://127.0.0.1:8765/");
  kontrol("A1 giriş ekranı + üst bant", (await metin(".bant")).includes("kararlar İK uzmanlarınca verilir") && await ev("!!document.querySelector('#eposta')"));
  await foto("01_giris");
  await girisYap("elif.sahin@ornek.com.tr", "yanlis");
  kontrol("A2 hatalı şifre → hata mesajı", await kosul("!document.querySelector('.hata-kutu').hidden && document.querySelector('.hata-kutu').textContent.includes('hatalı')"));
  await girisYap("elif.sahin@ornek.com.tr");
  kontrol("A3 çalışan girişi → asistan + bakiye paneli", await kosul("document.querySelector('.yan-bakiye')?.textContent.includes('gün kaldı')"), await metin(".yan-bakiye"));
  kontrol("A3b üst bant giriş sonrası da var", (await metin(".bant")).includes("Yapay zekâ asistanı ile konuşuyorsunuz"));
  kontrol("A3c çalışanda sekme çubuğu yok", await ev("!document.querySelector('.sekmeler')"));
  await yaz("Merhaba");
  kontrol("A4 Enter ile gönderim + 'yazıyor' veya cevap", await kosul("document.querySelectorAll('.balon.kullanici-b').length===1"));
  kontrol("A5 model kapalı → anlaşılır 503 mesajı", await kosul("document.querySelector('.balon.hata-b')?.textContent.includes('kapalı')"), await metin(".balon.hata-b"));
  await foto("02_model_kapali");
  await ev("sessionStorage.setItem('token','bozuk')");
  await yaz("tekrar");
  kontrol("A6 401 → girişe dönüş + mesaj", await kosul("!!document.querySelector('#eposta') && document.body.textContent.includes('süresi doldu')"));
  await foto("03_oturum_sona_erdi");
  await girisYap("elif.sahin@ornek.com.tr");
  await kosul("!!document.querySelector('.yan-bakiye')");
  await cdp("Emulation.setDeviceMetricsOverride", { width: 390, height: 800, deviceScaleFactor: 2, mobile: true });
  await bekle(400);
  const sutun = await ev("getComputedStyle(document.querySelector('.izgara')).gridTemplateColumns.trim().split(/\\s+/).length");
  kontrol("A7 mobil: tek sütun", sutun === 1, "sütun=" + sutun);
  kontrol("A7b mobil: yatay taşma yok", await ev("document.documentElement.scrollWidth <= window.innerWidth"), await ev("document.documentElement.scrollWidth+'/'+window.innerWidth"));
  await foto("04_mobil");
  await cdp("Emulation.clearDeviceMetricsOverride");

  /* ---------- B: sahte modelli sunucu ---------- */
  await git("http://127.0.0.1:8766/");
  await girisYap("elif.sahin@ornek.com.tr");
  await kosul("!!document.querySelector('.oneri')");
  await ev("document.querySelector('.oneri').click()");
  kontrol("B1 bakiye sorusu → cevap + araç etiketi", await kosul("document.body.textContent.includes('sağ paneldeki') && document.body.textContent.includes('İzin bakiyesi sorgusu')"));
  const oran = "(()=>{const k=[...document.querySelectorAll('.bakiye')].find(b=>b.textContent.startsWith('Yıllık'));return k?k.querySelector('.kul').getBoundingClientRect().width/k.querySelector('.cubuk').getBoundingClientRect().width:0})()";
  kontrol("B1b yıllık bakiye çubuğu 6/14 oranında dolu (CSP altında)", await kosul(`Math.abs(${oran} - 6/14) < 0.02`), await ev(`(${oran}).toFixed(3)`));
  await yaz("Gelecek pazartesiden itibaren 2 gün izin almak istiyorum");
  kontrol("B2 taslak talep özet kartı + Onayla/Vazgeç", await kosul("!!document.querySelector('.talep-karti') && [...document.querySelectorAll('.talep-karti button')].map(b=>b.textContent).join()==='Onayla,Vazgeç'"), await metin(".talep-karti dd"));
  await foto("05_taslak_karti");
  await ev("[...document.querySelectorAll('.talep-karti button')].find(b=>b.textContent==='Onayla').click()");
  kontrol("B3 Onayla → talep gönderildi (beklemede)", await kosul("document.querySelector('.talep-karti .durum.ok')?.textContent.includes('beklemede')"), await metin(".talep-karti .durum"));
  kontrol("B3b bakiye paneli onay bekleyen günü gösterir", await kosul("/Onay bekleyen: [1-9]/.test(document.querySelector('.yan-bakiye').textContent)"), await metin(".yan-bakiye .bakiye-alt"));
  await yaz("Yıllık izin süreleri nelerdir?");
  kontrol("B4 politika cevabı + kaynak rozeti", await kosul("document.querySelectorAll('.etiket.kaynak').length>=1"), await metin(".etiket.kaynak"));
  await yaz("<img src=x onerror=\"window.__xss=1\"><b>kalın</b>");
  await kosul("document.querySelectorAll('.balon.kullanici-b').length>=4");
  kontrol("B5 HTML girdisi metin olarak gösterilir (XSS yok)", await ev("!window.__xss && !document.querySelector('.balon img') && !document.querySelector('.balon.kullanici-b b')"));
  await foto("06_sohbet");
  // sekme değişiminde sohbet korunmalı → Ayşe ile ayrı denenir
  await ev("[...document.querySelectorAll('button')].find(b=>b.textContent==='Çıkış').click()");
  await kosul("!!document.querySelector('#eposta')");
  await girisYap("ayse.demir@ornek.com.tr");
  await kosul("!!document.querySelector('.sekmeler')");
  kontrol("B6 İK sekmeleri", (await metin(".sekme")) === "Asistan | Bekleyen izin talepleri | İK'ya yönlendirilen sorular | Denetim kaydı | Aday görüşmeleri", await metin(".sekme"));
  await ev("[...document.querySelectorAll('.sekme')].find(b=>b.textContent.startsWith('Bekleyen')).click()");
  kontrol("B7 bekleyen talep kartı (Elif Şahin)", await kosul("document.querySelector('.satir-kart')?.textContent.includes('Elif Şahin')"), await metin(".satir-kart"));
  await foto("07_ik_talepler");
  await ev("[...document.querySelectorAll('.satir-kart button')].find(b=>b.textContent==='Onayla').click()");
  kontrol("B8 İK onayı → talep listeden kalkar", await kosul("document.querySelector('.bos')?.textContent.includes('Bekleyen talep yok')"));
  await ev("[...document.querySelectorAll('.sekme')].find(b=>b.textContent.startsWith('Denetim')).click()");
  kontrol("B9 denetim kaydında talep gönderimi ve İK kararı",
    await kosul("document.querySelector('.tablo')?.textContent.includes('izin_talebi_gonderildi') && document.querySelector('.tablo').textContent.includes('izin_karari')"));
  await foto("08_denetim");
  await ev("[...document.querySelectorAll('.sekme')].find(b=>b.textContent.startsWith('İK\\'ya')).click()");
  kontrol("B10 yönlendirmeler sekmesi yüklenir", await kosul("!!document.querySelector('.kart h2') && document.querySelector('.kart h2').textContent.includes('yönlendirilen')"));
  await ev("[...document.querySelectorAll('.sekme')].find(b=>b.textContent.startsWith('Aday')).click()");
  kontrol("B11 aday sekmesi açılır", await kosul("document.querySelector('.kart h2')?.textContent==='Aday görüşmeleri'"));
  await ev("[...document.querySelectorAll('button')].find(b=>b.textContent==='Çıkış').click()");
  await kosul("!!document.querySelector('#eposta')");
  await girisYap("mert.kaya@ornek.com.tr");
  await kosul("!!document.querySelector('.sekmeler')");
  kontrol("B12 yönetici: yalnız Asistan + Bekleyen talepler", (await metin(".sekme")) === "Asistan | Bekleyen izin talepleri", await metin(".sekme"));

  /* ---------- C: aday ön görüşmesi (sahte modelli sunucu) ---------- */
  await ev("[...document.querySelectorAll('button')].find(b=>b.textContent==='Çıkış').click()");
  await kosul("!!document.querySelector('#eposta')");
  await ev("[...document.querySelectorAll('button')].find(b=>b.textContent==='Aday kodu ile giriş').click()");
  await kosul("!!document.querySelector('#aday-kodu')");
  kontrol("C0 aday giriş formu + üst bant", (await metin(".bant")).includes("kararlar İK uzmanlarınca verilir"));
  await ev("(()=>{document.querySelector('#aday-kodu').value='ADY-999';document.querySelector('form button[type=submit]').click();})()");
  kontrol("C1 geçersiz kod → hata (oturum mesajı değil)", await kosul("!document.querySelector('.hata-kutu').hidden && document.querySelector('.hata-kutu').textContent.includes('geçersiz')"));
  await ev("(()=>{document.querySelector('#aday-kodu').value='ady-001';document.querySelector('form button[type=submit]').click();})()");
  kontrol("C2 aday girişi → bilgilendirme + onay kutusu", await kosul("!!document.querySelector('#onay') && document.body.textContent.includes('YAPAY ZEKÂ asistanı')"));
  kontrol("C2b onay verilmeden 'başla' kapalı", await ev("[...document.querySelectorAll('button')].find(b=>b.textContent==='Görüşmeye başla').disabled"));
  await foto("09_aday_bilgilendirme");
  await ev("document.querySelector('#onay').click()");
  await ev("[...document.querySelectorAll('button')].find(b=>b.textContent==='Görüşmeye başla').click()");
  kontrol("C3 görüşme başladı: Soru 1 / 5", await kosul("document.body.textContent.includes('Soru 1 / 5') && document.querySelectorAll('.balon.asistan-b').length===1"));
  await yaz("Sözlük kullanırım.");
  kontrol("C4 kısa cevap → TEK takip sorusu", await kosul("document.body.textContent.includes('Takip sorusu: Hangi durumda') && document.body.textContent.includes('takip sorusu')"));
  await yaz("Belki.");
  kontrol("C5 takip cevabından sonra Soru 2 / 5 (ikinci takip yok)", await kosul("document.body.textContent.includes('Soru 2 / 5') && !document.body.textContent.includes('Soru 2 / 5 · takip')"));
  await foto("10_aday_gorusme");
  const uzun = "Önce elemanları bir sözlükte sayarım, sonra sayısı birden fazla olanları seçerim; böylece tek geçişte doğrusal sürede sonuç alırım ve bellek kullanımını da bilirim.";
  for (let i = 0; i < 4; i++) { const onceki = await ev("document.querySelectorAll('.balon.kullanici-b').length"); await yaz(uzun); await kosul(`document.querySelectorAll('.balon.kullanici-b').length>${onceki} || document.body.textContent.includes('tamamlandı')`); await bekle(400); }
  kontrol("C6 görüşme tamamlandı ekranı (puan gösterilmez)", await kosul("document.body.textContent.includes('Görüşmeniz tamamlandı')") && !(await ev("/\\d\\/5/.test(document.querySelector('main').textContent.replace(/Soru \\d \\/ 5/g,''))")));
  await foto("11_aday_tamam");
  await ev("[...document.querySelectorAll('button')].find(b=>b.textContent==='Çıkış').click()");
  await kosul("!!document.querySelector('#eposta')");
  await girisYap("ayse.demir@ornek.com.tr");
  await kosul("!!document.querySelector('.sekmeler')");
  await ev("[...document.querySelectorAll('.sekme')].find(b=>b.textContent.startsWith('Aday')).click()");
  kontrol("C7 İK listesinde aday KODU görünür, ad yok", await kosul("document.querySelector('.tablo')?.textContent.includes('ADY-001')"), await metin(".tablo tbody tr"));
  await ev("[...document.querySelectorAll('.tablo button')].find(b=>b.textContent==='İncele').click()");
  kontrol("C8 detay: özet + 4 kriter kartı", await kosul("document.querySelectorAll('.puan-karti').length===4 && document.body.textContent.includes('temel kavramları anlıyor')"));
  kontrol("C9 kanıt rozetleri: 1 doğrulandı, 3 bulunamadı", await ev("document.querySelectorAll('.rozet.ok').length===1 && document.querySelectorAll('.rozet.uyari').length===3"), await ev("document.querySelectorAll('.rozet.ok').length+'/'+document.querySelectorAll('.rozet.uyari').length"));
  kontrol("C9b yapay zekâ önerisi uyarısı", (await metin(".bilgi-kutu")).includes("yapay zekâ ÖNERİSİDİR"));
  await foto("12_ik_aday_detay");
  await ev("document.querySelector('.puan-karti button').click()");
  kontrol("C10 öneriyi kabul → nihai puan yazılır", await kosul("document.querySelector('.puan-karti .durum.ok')?.textContent.includes('İK nihai puanı: 4/5')"));
  await ev("[...document.querySelectorAll('.puan-karti')][1].querySelectorAll('button')[1].click()");
  await kosul("!!document.querySelector('.puan-karti textarea')");
  await ev("(()=>{const k=[...document.querySelectorAll('.puan-karti')][1];k.querySelector('select').value='2';k.querySelectorAll('button')[0].click();})()");
  kontrol("C11 gerekçesiz değiştirme reddedilir", await kosul("[...document.querySelectorAll('.puan-karti')][1].querySelector('.durum.no:not([hidden])')?.textContent.includes('gerekçe')"));
  await ev("(()=>{const k=[...document.querySelectorAll('.puan-karti')][1];const t=k.querySelector('textarea');t.value='Kanıt cevapta yok';k.querySelectorAll('button')[0].click();})()");
  kontrol("C12 gerekçeli değiştirme kabul edilir", await kosul("[...document.querySelectorAll('.puan-karti')][1].textContent.includes('İK nihai puanı: 2/5') && [...document.querySelectorAll('.puan-karti')][1].textContent.includes('Kanıt cevapta yok')"));
  await foto("13_ik_puan_karari");
} catch (e) { kontrol("BETİK HATASI", false, e.message); }
kontrol("Konsolda JS hatası yok", konsolHatalari.length === 0, konsolHatalari.join(" || "));
kontrol("CSP ihlali yok", cspIhlalleri.length === 0, cspIhlalleri.join(" || "));
// denetleyicinin kendisi çalışıyor mu: bilerek ihlal üretilir, yakalanmalı
await git("http://127.0.0.1:8766/");
await ev("document.body.setAttribute('style','color:red')");
await bekle(500);
kontrol("CSP gerçekten uygulanıyor (bilerek üretilen ihlal yakalandı)", cspIhlalleri.length > 0 && await ev("getComputedStyle(document.body).color !== 'rgb(255, 0, 0)'"));
writeFileSync(SONUC, JSON.stringify(sonuclar, null, 1));
edge.kill(); process.exit(0);
