"""Cevap doğrulayıcı (HE3): modelin yazdığı kontrol edilebilir her şey koddan doğrulanır.

Beş denetim yapılır:
1. Kaynak atfı: cevaptaki her doküman/madde atfı bu soru için getirilen parçalardan birine ait olmalı; politika
   cevabında atıf zorunludur (sayı uydurmayan "bulamadım" cevabı hariç).
2. Sayı: cevaptaki her sayı (rakam ya da yazıyla) atıf yapılan parçaların metninde, araç çıktılarında veya
   kullanıcının sorusunda geçmeli. "bir" sayı sayılmaz.
3. Alıntı: tırnak içindeki ifadeler atıf yapılan parça metninde geçmeli.
4. Yanlış öncül: soru cümlesindeki bir sayı getirilen maddelerde yoksa "şüpheli öncül"dür; cevap "Evet/Doğru" diye
   başlayamaz ve sayıyı olumsuzlamadan (yakınında değil/yok/yanlış/hayır olmadan) yineleyemez. Kişinin kendi durumunu
   anlatan sayılar (kıdem, yaş, tarih, "4 gün raporluydum") öncül sayılmaz.
5. Belge adı: cevaptaki "… formu" adı getirilen metinlerde ya da araç çıktılarında geçmeli.

Bilinen sınırlar: sayının DOĞRU bağlamda kullanıldığı denetlenmez (maddede geçen bir sayı yanlış koşula
bağlanabilir; sorudaki yanlış sayı başka bir maddede geçiyorsa öncül şüpheli sayılmaz); sayı içermeyen yanlış
öncüller ve sayı, tırnak ya da form adı içermeyen uydurma kurallar yakalanmaz.
"""
import re
import unicodedata

from .metin import kucuk, sadelestir
from .niyet import _SORU

# ---------------- metin parçalama ----------------
_BIRIMLER = {"bir": 1, "iki": 2, "üç": 3, "dört": 4, "beş": 5, "altı": 6, "yedi": 7, "sekiz": 8, "dokuz": 9}
_ONLAR = {"on": 10, "yirmi": 20, "otuz": 30, "kırk": 40, "elli": 50, "altmış": 60, "yetmiş": 70, "seksen": 80,
          "doksan": 90}
_SOZCUK_DEGERI = {**_BIRIMLER, **_ONLAR, "yüz": 100, "bin": 1000}
_CARPAN = {"bin": 1_000, "milyon": 1_000_000}

_JETON = re.compile(
    r"(?P<tarih>\d{4}-\d{2}-\d{2}|\d{1,2}[./]\d{1,2}[./]\d{4})|(?P<saat>\d{1,2}:\d{2})|"
    r"(?P<sayi>\d{1,3}(?:\.\d{3})+(?:,\d+)?|\d+(?:[.,]\d+)?)|(?P<kelime>[a-zçğıöşüâîû]+)|(?P<isaret>\S)")

# Atıflar sadeleştirilmiş metinde aranır (uzunluk korunur → aynı konumlar asıl metinde de silinebilir)
_KOD = re.compile(r"\b[a-z]{2,5}[-‑–]pol[-‑–]\d+\b")
_MADDE_SONRA = re.compile(
    r"\bmadde[a-z]*[\s:'’]*(?:no\.?\s*)?(\d+(?:\.\d+)*\b(?:\s*(?:,|ve|ile)\s*\d+\b"
    r"(?!\s*(?:gun|saat|tl|ay\b|yil|hafta|dakika|is\b|%)))*)")
_MADDE_ONCE = re.compile(r"\b(\d+)\s*(?:\.|numarali|['’]?(?:inci|nci|uncu|ncu))\s*madde[a-z]*")
_LISTE_IMI = re.compile(r"(?m)^[ \t*_#>-]*(?:\d{1,2}|[a-z])[.)](?=[\s*_]|$)")
_PARANTEZ_IMI = re.compile(r"\((?:\d{1,2}|[a-h])\)")
_ALINTI = re.compile(r'"([^"\n]+)"|“([^”\n]+)”|«([^»\n]+)»')
_BULAMADIM = re.compile(r"bulamad[ıi]m|bulunamad[ıi]|bulunmuyor|bulunmamakta|yer alm[ıi]yor|yer almamakta|"
                        r"bilgi(?:m)? yok|bilgi bulunm")
_ARAYUZ_ETIKETLERI = {"onayla", "vazgeç"}


def _hazirla(metin: str) -> tuple[str, str]:
    """(küçük harfli, sadeleştirilmiş) – liste imleri boşlukla değiştirilmiş, aynı uzunlukta iki metin."""
    k = kucuk(metin).replace("yüz yüze", "        ")
    k = _LISTE_IMI.sub(lambda m: " " * len(m.group()), k)
    k = _PARANTEZ_IMI.sub(lambda m: " " * len(m.group()), k)
    return k, sadelestir(k)


# ---------------- atıflar ----------------
def _atiflar(metin: str) -> list[tuple[str | None, str | None, int, int]]:
    """(doküman kodu, madde, başlangıç, bitiş). Kodsuz madde ya da maddesiz kod olabilir."""
    _, s = _hazirla(metin)
    kodlar = [(m.group().replace("‑", "-").replace("–", "-"), m.start(), m.end()) for m in _KOD.finditer(s)]
    maddeler = []
    for m in _MADDE_ONCE.finditer(s):
        maddeler.append(([m.group(1)], m.start(), m.end()))
    for m in _MADDE_SONRA.finditer(s):
        if not any(b < m.end() and m.start() < e for _, b, e in maddeler):
            maddeler.append((re.findall(r"\d+(?:\.\d+)*", m.group(1)), m.start(), m.end()))
    maddeler.sort(key=lambda x: x[1])
    sonuc, kullanilan, onceki_son = [], set(), 0
    for nolar, bas, son in maddeler:
        kod = None
        for i, (ad, kb, ks) in enumerate(kodlar):
            onde = onceki_son <= kb and ks <= bas and bas - ks <= 25
            arkada = kb >= son and kb - son <= 4
            if onde or arkada:
                kod = ad
                kullanilan.add(i)
                bas, son = min(bas, kb), max(son, ks)
                break
        sonuc += [(kod, no, bas, son) for no in nolar]
        onceki_son = son
    sonuc += [(ad, None, kb, ks) for i, (ad, kb, ks) in enumerate(kodlar) if i not in kullanilan]
    return sonuc


def _uyar(atif: tuple, parca: dict) -> bool:
    kod, madde = atif[0], atif[1]
    p_kod, _, p_madde = sadelestir(str(parca.get("kaynak", ""))).partition(" madde ")
    return (kod is None or kod == p_kod) and (madde is None or madde == p_madde)


def _mevzuat_atfi(atif: tuple, metin: str, parcalar: list[dict]) -> bool:
    """Madde metninin kendisinde geçen kanun atfı (ör. "KVKK'nın 11. maddesi") politika atfı sayılmaz.
    "N. madde..." biçiminde ek farkı (maddesi / maddesine) önemsizdir; numara aynı olmalıdır."""
    kod, _, bas, son = atif
    if kod is not None:
        return False
    ifade = sadelestir(metin)[bas:son].strip()
    metinler = [sadelestir(str(p.get("metin", ""))) for p in parcalar]
    sira = _MADDE_ONCE.fullmatch(ifade)
    if sira:
        return any(m.group(1) == sira.group(1) for s in metinler for m in _MADDE_ONCE.finditer(s))
    return any(ifade in s for s in metinler)


def atif_yapilan(cevap: str, parcalar: list[dict]) -> list[dict]:
    atiflar = _atiflar(cevap)
    return [p for p in parcalar if any(_uyar(a, p) for a in atiflar)]


def gecersiz_atif(cevap: str, parcalar: list[dict]) -> bool:
    return any(not any(_uyar(a, p) for p in parcalar) and not _mevzuat_atfi(a, cevap, parcalar)
               for a in _atiflar(cevap))


# ---------------- sayılar ----------------
def _bicim(deger: float) -> str:
    return str(int(deger)) if deger == int(deger) else str(round(deger, 4))


def _rakam(ham: str) -> float:
    if re.fullmatch(r"\d{1,3}(?:\.\d{3})+(?:,\d+)?", ham):
        ham = ham.replace(".", "")
    return float(ham.replace(",", "."))


def _iso(ham: str) -> str:
    if "-" in ham:
        return ham
    g, a, y = re.split(r"[./]", ham)
    return f"{y}-{int(a):02d}-{int(g):02d}"


def _sira(sozcuk: str) -> int:
    return 4 if sozcuk == "bin" else 3 if sozcuk == "yüz" else 2 if sozcuk in _ONLAR else 1


def _sozcuk_grubu(jetonlar: list[tuple[str, str]], i: int) -> tuple[float, int, bool]:
    """i'den başlayan yazıyla sayıyı okur ("iki yüz yetmiş" → 270). (değer, sonraki konum, yalnız 'bir' mi)."""
    toplam = simdiki = 0
    onceki, j = None, i
    while j < len(jetonlar) and jetonlar[j][0] == "kelime" and jetonlar[j][1] in _SOZCUK_DEGERI:
        w = jetonlar[j][1]
        r = _sira(w)
        if onceki is not None and not (r < onceki if onceki in (2, 3, 4) else r >= 3):
            break  # "iki üç gün" iki ayrı sayıdır
        if w == "yüz":
            simdiki = (simdiki or 1) * 100
        elif w == "bin":
            toplam += (simdiki or 1) * 1000
            simdiki = 0
        else:
            simdiki += _SOZCUK_DEGERI[w]
        onceki, j = r, j + 1
    return toplam + simdiki, j, j - i == 1 and jetonlar[i][1] == "bir"


def sayilar(metin: str) -> set[str]:
    """Metindeki sayıların normalize kümesi. Yüzdeler '%50', saatler '9:00', tarihler 'tarih:YYYY-AA-GG'.
    Doküman kodları, madde numaraları ve liste imleri sayı sayılmaz."""
    k, _ = _hazirla(metin or "")
    for _, _, bas, son in _atiflar(metin or ""):
        k = k[:bas] + " " * (son - bas) + k[son:]
    jetonlar = [(m.lastgroup, m.group()) for m in _JETON.finditer(k)]
    sonuc: set[str] = set()
    i, yuzde = 0, False
    while i < len(jetonlar):
        tur, ham = jetonlar[i]
        if ham in ("%", "yüzde"):
            yuzde = True
            i += 1
            continue
        deger = None
        if tur == "tarih":
            sonuc.add("tarih:" + _iso(ham))
        elif tur == "saat":
            saat, dk = ham.split(":")
            sonuc.add(f"{int(saat)}:{dk}")
        elif tur == "sayi":
            deger, i = _rakam(ham), i
            if i + 1 < len(jetonlar) and jetonlar[i + 1][1] in _CARPAN:
                deger, i = deger * _CARPAN[jetonlar[i + 1][1]], i + 1
        elif tur == "kelime" and ham in _SOZCUK_DEGERI:
            deger, j, yalniz_bir = _sozcuk_grubu(jetonlar, i)
            i = j - 1
            if yalniz_bir and not (j < len(jetonlar) and jetonlar[j][1] == "buçuk"):
                deger = None
        if deger is not None:
            if i + 1 < len(jetonlar) and jetonlar[i + 1][1] == "buçuk":
                deger, i = deger + 0.5, i + 1
            if i + 1 < len(jetonlar) and jetonlar[i + 1][1] == "%":
                yuzde, i = True, i + 1
            sonuc.add(("%" if yuzde else "") + _bicim(deger))
        yuzde = False
        i += 1
    return sonuc


def kaynak_sayilari(metin: str) -> set[str]:
    """İzinli küme: kaynaktaki sayılar + eşdeğer yazımları."""
    s = sayilar(metin)
    for x in list(s):
        if x.startswith("%"):
            s.add(x[1:])
        elif x.startswith("tarih:"):
            y, a, g = x[6:].split("-")
            s |= {y, str(int(a)), str(int(g))}
        elif ":" in x:
            saat, dk = x.split(":")
            s.add(_bicim(float(f"{saat}.{dk}")))
            if dk == "00":
                s.add(saat)
    k = kucuk(metin)
    if re.search(r"\bbir (?:gün|iş günü|ay|yıl|yaş|saat|hafta|kez|defa|bölüm)", k):
        s.add("1")
    if re.search(r"\byarım\b", k):
        s.add("0.5")
    s |= {_bicim(int(m.group(1)) + 0.5) for m in re.finditer(r"\b(\d+) saat 30 dakika", k)}
    return s


def _degerler(x):
    if isinstance(x, dict):
        for v in x.values():
            yield from _degerler(v)
    elif isinstance(x, (list, tuple)):
        for v in x:
            yield from _degerler(v)
    elif x is not None and not isinstance(x, bool):
        yield x


def izinli_sayilar(parcalar: list[dict], arac_ciktilari: list, soru: str) -> set[str]:
    izinli = kaynak_sayilari(soru)
    for p in parcalar:
        izinli |= kaynak_sayilari(f"{p.get('baslik', '')}\n{p.get('metin', '')}")
    for v in _degerler(arac_ciktilari):
        izinli |= kaynak_sayilari(_bicim(v) if isinstance(v, float) else str(v))
    return izinli


# ---------------- yanlış öncül ----------------
_N = rf"(?:\d+(?:[.,]\d+)?|(?:(?:{'|'.join(_SOZCUK_DEGERI)})\s+)*(?:{'|'.join(_SOZCUK_DEGERI)}))"
_AYLAR = "ocak|şubat|mart|nisan|mayıs|haziran|temmuz|ağustos|eylül|ekim|kasım|aralık"
# Kişinin kendi durumunu ya da bir tarihi anlatan sayılar (küçük harfli soruda)
_KISISEL = [re.compile(p) for p in (
    rf"\b{_N}\s*(?:yıl|sene|ay)(?:dır|dir|dur|dür)\b",
    rf"\b{_N}\s*(?:yıllık|senelik|aylık)\s+(?:bir\s+)?(?:çalışan|personel|kıdem)",
    rf"\b{_N}\s*(?:yıl|sene|ay)\s+(?:\w+\s+){{0,2}}?(?:oldu\b|çalıştım|çalışıyorum)",
    rf"\b{_N}\s*yaşında|\byaşım\s+{_N}",
    rf"\b{_N}\s*(?:gün|saat|hafta|ay)(?:lük|lık|lik)?\s+(?:\w+\s+){{0,2}}?"
    r"(?:raporlu\w*|raporum|yaptım|aldım|kullandım|çalıştım|kaldım)",
    rf"\b\d{{1,2}}\s+(?:{_AYLAR})\b|\b\d{{1,2}}[./]\d{{2}}(?:[./]\d{{4}})?\b|\b20\d{{2}}\b",
)]
_ONAY_BASI = re.compile(r"(?:evet|doğru(?:dur)?)\b")
_OLUMSUZ = re.compile(r"değil|yok(?!sa)|yanlış|hayır")
OLUMSUZLUK_PENCERESI = 8


def supheli_oncul(soru: str, parcalar: list[dict]) -> set[str]:
    """Soru cümlesinde olup getirilen madde metinlerinde olmayan sayılar."""
    k = kucuk(soru)
    if not parcalar or not ("?" in k or _SORU.search(k)):  # talep cümleleri ("3 gün izin istiyorum") öncül değildir
        return set()
    for desen in _KISISEL:
        k = desen.sub(lambda m: " " * len(m.group()), k)
    kaynakta = set()
    for p in parcalar:
        kaynakta |= kaynak_sayilari(f"{p.get('baslik', '')}\n{p.get('metin', '')}")
    return {x for x in sayilar(k) - kaynakta if not x.startswith("tarih:")}


def oncul_onayi(cevap: str, supheli: set[str]) -> bool:
    """Cevap şüpheli öncülü onaylıyor ya da olumsuzlamadan yineliyor mu?"""
    if not supheli:
        return False
    k = kucuk(cevap).lstrip(" \t\n*_#>-\"'“”")
    if _ONAY_BASI.match(k):
        return True
    sozcukler = k.split()
    olumsuz = [i for i, w in enumerate(sozcukler) if _OLUMSUZ.match(w.strip("*_\"'“”().,;:"))]
    bas = 0
    for i in range(len(sozcukler)):
        if supheli & sayilar(" ".join(sozcukler[bas:i + 1])):
            if not any(abs(j - i) <= OLUMSUZLUK_PENCERESI for j in olumsuz):
                return True
            bas = i + 1
    return False


# ---------------- belge (form) adları ----------------
_FORMU = re.compile(r"\bformu(?:nu|na|nda|ndan|nun)?\b")
_TIRNAK_SONU = re.compile(r"[\"“«]([^\"“”«»\n]{2,60})[\"”»][*_]*\s*$")
_GENEL_SOZCUK = frozenset(
    "bir bu şu o ilgili gerekli her hangi bazı boş yeni için ve veya ile ayrıca lütfen herhangi özel resmi yazılı "
    "dijital basılı standart belirli aynı tek uygun aşağıdaki yukarıdaki söz konusu".split())


def _form_adlari(cevap: str) -> list[str]:
    cevap = unicodedata.normalize("NFC", cevap or "")
    k, adlar = kucuk(cevap), []
    for m in _FORMU.finditer(k):
        once = cevap[:m.start()]
        tirnak = _TIRNAK_SONU.search(once)
        if tirnak:
            adlar.append(tirnak.group(1))
            continue
        # aynı cümle parçasında, hemen öndeki sözcükler (noktalama ya da satır sonu keser)
        sozcukler = re.split(r"[.,;:!?()\n]", once)[-1].split()
        temiz = [w.strip("*_\"'“”«»") for w in sozcukler]
        ad = []
        for w in reversed(temiz[-4:]):
            if not (w[:1].isupper() or any(c.isdigit() for c in w)):
                break
            ad.insert(0, w)
        while ad and kucuk(ad[0]) in _GENEL_SOZCUK:
            ad.pop(0)
        if not ad and temiz and kucuk(temiz[-1]) not in _GENEL_SOZCUK:
            ad = temiz[-1:]
        if ad:
            adlar.append(" ".join(ad))
    return adlar


def uydurma_form(cevap: str, parcalar: list[dict], arac_ciktilari: list, soru: str) -> bool:
    """Cevaptaki "… formu" adı getirilen metinlerde/araç çıktılarında yoksa True. Kullanıcının sorduğu form için
    "bulamadım" demek serbesttir."""
    kaynak = " ".join([*(f"{p.get('baslik', '')} {p.get('metin', '')}" for p in parcalar),
                       *(str(v) for v in _degerler(arac_ciktilari))])
    if _BULAMADIM.search(kucuk(cevap)):
        kaynak += " " + soru
    kaynak = " ".join(sadelestir(kaynak).split())
    return any(f"{sadelestir(ad)} form" not in kaynak for ad in _form_adlari(cevap))


# ---------------- cümle bazında denetim ----------------
_CUMLE_SONU = re.compile(r"(?<=[^\d\s][.!?])\s+")  # "1." gibi sıra/liste imlerinden sonra bölmez


def cumlelere_bol(metin: str) -> list[list[str]]:
    """Satır satır cümle listesi."""
    return [[c for c in _CUMLE_SONU.split(satir.strip()) if c] for satir in (metin or "").splitlines()]


def cumle_filtrele(metin: str, arac_ciktilari: list, soru: str, parcalar: list[dict]) -> tuple[str, int]:
    """Araçta/soruda olmayan sayı ya da getirilmeyen madde atfı içeren cümleleri atar. (metin, atılan sayısı)"""
    izinli = izinli_sayilar(parcalar, arac_ciktilari, soru)
    atilan, satirlar = 0, []
    for cumleler in cumlelere_bol(metin):
        kalan = [c for c in cumleler if not (sayilar(c) - izinli) and not gecersiz_atif(c, parcalar)
                 and not uydurma_form(c, parcalar, arac_ciktilari, soru)]
        atilan += len(cumleler) - len(kalan)
        if kalan:
            satirlar.append(" ".join(kalan))
    return "\n".join(satirlar), atilan


# ---------------- "bulamadım" cevabı ----------------
_IK_BASVUR = re.compile(r"(?:\bik\b|insan kaynakları)[^.\n]{0,30}başvur")
_KAYNAK_SATIRI = re.compile(r"(?im)[ \t]*[(\[]?[ \t*_>#-]*\b(?:kaynak|doküman|dokuman)[ \t*_]*:.*$")


def _cekilme_ifadesi(metin: str) -> bool:
    k = kucuk(metin)
    return bool(_BULAMADIM.search(k) or _IK_BASVUR.search(k))


def cekilme_mi(cevap: str, soru: str) -> bool:
    """"Bulamadım / İK'ya başvurun" diyen ve soruda olmayan bir sayı bildirmeyen cevap. Sayı veren cevap bilgi
    cevabıdır; kaynağı korunur."""
    return _cekilme_ifadesi(cevap) and not sayilar(cevap) - kaynak_sayilari(soru)


def atif_temizle(cevap: str) -> str:
    """"Kaynak:/Doküman:" satırlarını ve madde atıflarını çıkarır. Atıf taşıyan cümle çekilmeyi söyleyen cümleyse
    yalnız atıf silinir, değilse cümle atılır."""
    satirlar = []
    for cumleler in cumlelere_bol(_KAYNAK_SATIRI.sub("", cevap)):
        kalan = []
        for c in cumleler:
            atiflar = _atiflar(c)
            if atiflar:
                if not _cekilme_ifadesi(c):
                    continue
                for bas, son in sorted({(a[2], a[3]) for a in atiflar}, reverse=True):
                    c = c[:bas] + c[son:]
                c = re.sub(r"\s*[(\[][\s,;:*_'’a-zçğıöşü]{0,6}[)\]]", "", c)
                c = " ".join(c.split()).replace(" .", ".").replace(" ,", ",")
            kalan.append(c)
        if kalan:
            satirlar.append(" ".join(kalan))
    return "\n".join(satirlar).strip()


DOGRULANAMADI = "⚠ doğrulanamadı"


def cumle_isaretle(metin: str, kaynaklar: list[str]) -> str:
    """HE5: sayısı ya da tırnaklı ifadesi kaynaklarda (adayın cevapları) geçmeyen cümleye etiket ekler; silmez."""
    izinli = set()
    for k in kaynaklar:
        izinli |= kaynak_sayilari(k)

    def isaretle(c: str) -> str:
        sorunlu = sayilar(c) - izinli or any(not alinti_gecerli(a, kaynaklar) for a in alintilar(c))
        return f"{c} {DOGRULANAMADI}" if sorunlu else c

    return "\n".join(" ".join(isaretle(c) for c in satir) for satir in cumlelere_bol(metin))


# ---------------- alıntı ve tümü ----------------
def _duz(metin: str) -> str:
    return " ".join(kucuk(metin).split()).strip(" .,;:…")


def alintilar(metin: str) -> list[str]:
    bulunan = (_duz(next(g for g in m.groups() if g is not None)) for m in _ALINTI.finditer(metin or ""))
    return [a for a in bulunan if a and a not in _ARAYUZ_ETIKETLERI and not _yalniz_atif(a)]


def _yalniz_atif(metin: str) -> bool:
    """Tırnak içinde yalnız kaynak adı varsa ("IK-POL-01 Madde 3") bu bir metin alıntısı değildir."""
    atiflar = _atiflar(metin)
    for _, _, bas, son in atiflar:
        metin = metin[:bas] + " " * (son - bas) + metin[son:]
    return bool(atiflar) and not re.search(r"\w", metin)


def alinti_gecerli(alinti: str, metinler: list[str]) -> bool:
    return any(alinti in _duz(m) for m in metinler)


def dogrula(cevap: str, parcalar: list[dict], arac_ciktilari: list, soru: str, *, kaynak_zorunlu: bool,
            yonlendirdi: bool = False) -> list[str]:
    """Hata türleri listesi (boşsa cevap geçti): uydurma_kaynak, kaynak_yok, kaynaksiz_sayi, alinti_yok,
    yanlis_oncul, uydurma_belge."""
    hatalar = []
    if gecersiz_atif(cevap, parcalar):
        hatalar.append("uydurma_kaynak")
    atifli = atif_yapilan(cevap, parcalar)
    cevaptaki = sayilar(cevap)
    if kaynak_zorunlu and not _atiflar(cevap):
        cekilme = (yonlendirdi or _BULAMADIM.search(kucuk(cevap))) and not cevaptaki - kaynak_sayilari(soru)
        if not cekilme:
            hatalar.append("kaynak_yok")
    if cevaptaki - izinli_sayilar(atifli, arac_ciktilari, soru):
        hatalar.append("kaynaksiz_sayi")
    metinler = [f"{p.get('baslik', '')}\n{p.get('metin', '')}" for p in (atifli or parcalar)]
    if any(not alinti_gecerli(a, metinler) for a in alintilar(cevap)):
        hatalar.append("alinti_yok")
    if oncul_onayi(cevap, supheli_oncul(soru, parcalar)):
        hatalar.append("yanlis_oncul")
    if uydurma_form(cevap, parcalar, arac_ciktilari, soru):
        hatalar.append("uydurma_belge")
    return hatalar
