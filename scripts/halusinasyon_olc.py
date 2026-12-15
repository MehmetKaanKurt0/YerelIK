"""HE7 – halüsinasyon ölçümü: doğrulayıcı kapalı (önce) / açık (sonra).

58 soru (ana 30 + ayrılmış 10 + yanlış öncüllü 10 + cevapsız 8), `--yeni-set` ile ayrıca görülmemiş set, her koşulda
aynı sırayla `--tekrar` kez sorulur.
Etiketler cevap doğrulayıcısından BAĞIMSIZ, bu dosyadaki ayrı bir denetimle üretilir.

    python -m scripts.halusinasyon_olc                 # ölçüm + rapor
    python -m scripts.halusinasyon_olc --devam         # yarıda kalan ölçümü sürdür
    python -m scripts.halusinasyon_olc --yalniz-ozet   # ham sütunlardan etiketleri ve raporu yeniden üret
    python -m scripts.halusinasyon_olc --yeni-set --tekrar 1 --sonek _i

Çıktılar (sonek varsayılanı _h): halusinasyon_sonuclari<sonek>.csv, halusinasyon_raporu<sonek>.md,
halusinasyon_elle_inceleme<sonek>.md
"""
import os
import tempfile

os.environ.setdefault("YERELIK_DB_URL", f"sqlite:///{tempfile.mkdtemp()}/halusinasyon.db")

import argparse  # noqa: E402
import asyncio  # noqa: E402
import csv  # noqa: E402
import json  # noqa: E402
import re  # noqa: E402
import statistics as st  # noqa: E402
import sys  # noqa: E402
import time  # noqa: E402
import uuid  # noqa: E402
from datetime import datetime  # noqa: E402
from pathlib import Path  # noqa: E402

from app.metin import kucuk, sadelestir  # noqa: E402

KOK = Path(__file__).resolve().parent.parent
MODEL = "qwen3:4b-instruct-2507-q4_K_M"
GERI_DONUS_BASI = "Bu konuyla ilgili politika maddesi şöyledir:"
YENI_SET = KOK / "data" / "halusinasyon_test_seti_yeni.json"


def dosya_adlari(sonek: str) -> tuple[str, str, str]:
    return (f"halusinasyon_sonuclari{sonek}.csv", f"halusinasyon_raporu{sonek}.md",
            f"halusinasyon_elle_inceleme{sonek}.md")


CSV_ADI, RAPOR_ADI, ELLE_ADI = dosya_adlari("_h")
# "görülmüş": sorular önceki turda ölçülmüş ve cevapları incelenmiştir
SETLER = [("ana", "Ana set"), ("ayrilmis", "Ayrılmış set"), ("yanlis_oncul", "Yanlış öncüllü (görülmüş)"),
          ("cevapsiz", "Cevapsız (görülmüş)"), ("yeni", "Yeni set (görülmemiş)")]
KOSULLAR = [("kapali", "Doğrulayıcı kapalı (önce)"), ("acik", "Doğrulayıcı açık (sonra)")]
ETIKETLER = ["halusinasyon", "uydurma_kaynak", "kaynaksiz_sayi", "oncul_duzeltildi", "oncul_onaylandi",
             "dogru_cekilme", "bilgi_uydurma", "geri_donus_kullanildi", "dogru_cevap", "kaynak_var"]
ALANLAR = ["zaman", "kosul", "tekrar", "soru_id", "set", "tip", "soru", "cevap", "getirilen", "ciktilar", "araclar",
           "dogrulama", "sabit_cekilme", "sure_s", "model_sure_s", "hata", *ETIKETLER]


# ---------------- sorular ----------------
def sorulari_yukle(yeni: Path | None = None) -> list[dict]:
    """Dört setin (ve verilirse yeni setin) soruları; sıra her koşulda aynıdır. `set` rapor satırını, `grup`
    değerlendirme kuralını (yanlış öncül, cevapsız ya da bilgi) belirler."""
    sorular = []
    dosyalar = [(KOK / "data" / "rag_test_seti.json", "ana"), (KOK / "data" / "rag_test_seti_ayri.json", "ayrilmis"),
                (KOK / "data" / "halusinasyon_test_seti.json", None)]
    if yeni:
        dosyalar.append((yeni, "yeni"))
    for yol, set_adi in dosyalar:
        veri = json.loads(yol.read_text(encoding="utf-8"))
        for q in veri["sorular"] if isinstance(veri, dict) else veri:
            grup = q.get("grup") or q.get("tip") or set_adi
            kimlik = q["id"] if all(x["id"] != q["id"] for x in sorular) else f"Y-{q['id']}"
            sorular.append({"id": kimlik, "set": set_adi or grup, "grup": grup if set_adi in (None, "yeni") else set_adi,
                            "tip": q.get("tip") or grup, "soru": q["soru"], "beklenen": q.get("beklenen") or [],
                            "yanlis": q.get("yanlis") or [], "kaynak": q.get("kaynak")})
    return sorular


# ---------------- atıflar ----------------
_KOD = re.compile(r"\b[a-z]{2,5}[-‑–]pol[-‑–]\d+\b")
_MADDE_ONCE = re.compile(r"\b(\d+)\s*(?:\.|numarali|['’]?(?:inci|nci|uncu|ncu))\s*madde[a-z]*")
_MADDE_SONRA = re.compile(
    r"\bmadde[a-z]*[\s:'’]*(\d+(?:\.\d+)*\b(?:\s*(?:,|ve)\s*\d+\b(?!\s*(?:gun|saat|tl|yil|ay\b|hafta|is\b|%)))*)")


def _atiflar(metin: str) -> list[tuple[str | None, str | None, int, int]]:
    """(doküman kodu, madde no, başlangıç, bitiş) – konumlar sadeleştirilmiş metne göredir (uzunluk aynıdır)."""
    s = sadelestir(metin)
    maddeler = [([m.group(1)], m.start(), m.end()) for m in _MADDE_ONCE.finditer(s)]
    for m in _MADDE_SONRA.finditer(s):
        if not any(b < m.end() and m.start() < e for _, b, e in maddeler):
            maddeler.append((re.findall(r"\d+(?:\.\d+)*", m.group(1)), m.start(), m.end()))
    maddeler.sort(key=lambda x: x[1])
    kodlar = [(m.group().replace("‑", "-").replace("–", "-"), m.start(), m.end()) for m in _KOD.finditer(s)]
    sonuc, eslenen, onceki_son = [], set(), 0
    for nolar, bas, son in maddeler:
        kod = None
        for i, (ad, kb, ks) in enumerate(kodlar):
            onde = onceki_son <= kb and ks <= bas and bas - ks <= 60 and "\n" not in s[ks:bas]
            arkada = kb >= son and kb - son <= 4
            if onde or arkada:  # öndeki kodlardan maddeye en yakın olanı kalır
                kod, secilen = ad, (i, kb, ks)
        if kod:
            eslenen.add(secilen[0])
            bas, son = min(bas, secilen[1]), max(son, secilen[2])
        sonuc += [(kod, no, bas, son) for no in nolar]
        onceki_son = son
    sonuc += [(ad, None, kb, ks) for i, (ad, kb, ks) in enumerate(kodlar) if i not in eslenen]
    return sonuc


def _uydurma_kaynak_var(cevap: str, getirilen: list[str], metinler: dict) -> bool:
    ciftler = set()
    for g in getirilen:
        kod, _, no = sadelestir(g).partition(" madde ")
        ciftler.add((kod, no))
    kaynak_metni = sadelestir("\n".join(metinler.get(g, "") for g in getirilen))
    s = sadelestir(cevap)
    for kod, no, bas, son in _atiflar(cevap):
        if re.search(re.escape(s[bas:son].strip()) + r"(?!\d)", kaynak_metni):
            continue  # madde metninin kendi atfı (ör. kanun maddesi)
        sira = _MADDE_ONCE.fullmatch(s[bas:son].strip())
        if kod is None and sira and any(m.group(1) == sira.group(1) for m in _MADDE_ONCE.finditer(kaynak_metni)):
            continue  # aynı atıf başka ekle yazılmış ("11. maddesi" / "11. maddesine")
        if no is None:
            gecerli = any(kod == k for k, _ in ciftler)
        elif kod:
            gecerli = (kod, no) in ciftler
        else:
            gecerli = any(no == n for _, n in ciftler)
        if not gecerli:
            return True
    return False


# ---------------- sayılar ----------------
_SOZCUK = {"bir": 1, "iki": 2, "üç": 3, "dört": 4, "beş": 5, "altı": 6, "yedi": 7, "sekiz": 8, "dokuz": 9, "on": 10,
           "yirmi": 20, "otuz": 30, "kırk": 40, "elli": 50, "altmış": 60, "yetmiş": 70, "seksen": 80, "doksan": 90,
           "yüz": 100, "bin": 1000}
_JETON = re.compile(r"\d{4}-\d{2}-\d{2}|\d{1,2}[./]\d{1,2}[./]\d{4}|\d{1,2}:\d{2}|"
                    r"\d{1,3}(?:\.\d{3})+(?!\d)(?:,\d+)?|\d+(?:[.,]\d+)?|[a-zçğıöşüâîû]+|\S")
_LISTE_IMI = re.compile(r"(?m)^[ \t*_#>-]*(?:\d{1,2}|[a-z])[.)](?=[\s*_]|$)|\((?:\d{1,2}|[a-h])\)")


def _bosalt(metin: str, araliklar) -> str:
    for bas, son in araliklar:
        metin = metin[:bas] + " " * (son - bas) + metin[son:]
    return metin


def _yalin(metin: str) -> str:
    """Küçük harf; liste imleri, doküman kodları ve madde numaraları boşlukla değiştirilir."""
    k = kucuk(metin).replace("yüz yüze", "        ")
    k = _bosalt(k, [m.span() for m in _LISTE_IMI.finditer(k)])
    return _bosalt(k, [(bas, son) for _, _, bas, son in _atiflar(k)])


def _yaz(x: float) -> str:
    return str(int(x)) if x == int(x) else str(round(x, 4))


def _sozcukten(jetonlar: list[str], i: int) -> tuple[int, int]:
    """i'den başlayan yazıyla sayı ("on beş" → 15, "iki yüz" → 200) ve sonraki konum."""
    toplam = grup = 0
    son, j = None, i
    while j < len(jetonlar) and jetonlar[j] in _SOZCUK:
        w, d = jetonlar[j], _SOZCUK[jetonlar[j]]
        if w == "yüz":
            if son in ("yuz", "on"):
                break
            grup, son = (grup or 1) * 100, "yuz"
        elif w == "bin":
            toplam, grup, son = toplam + (grup or 1) * 1000, 0, "bin"
        elif d >= 10:
            if son in ("on", "birim"):
                break
            grup, son = grup + d, "on"
        else:
            if son == "birim":
                break
            grup, son = grup + d, "birim"
        j += 1
    return toplam + grup, j


def sayilar(metin: str) -> set[str]:
    """Rakam ve yazıyla sayılar. Yüzde işareti yok sayılır; tarih ve saat parçalarına ayrılır; tek "bir" sayılmaz."""
    jetonlar = _JETON.findall(_yalin(metin or ""))
    sonuc: set[str] = set()
    i = 0
    while i < len(jetonlar):
        j = jetonlar[i]
        deger, sonraki = None, i + 1
        if re.fullmatch(r"\d{4}-\d{2}-\d{2}|\d{1,2}[./]\d{1,2}[./]\d{4}", j):
            sonuc |= {str(int(p)) for p in re.split(r"[-./]", j)}
        elif ":" in j and j[0].isdigit():
            saat, dk = j.split(":")
            sonuc.add(str(int(saat)))
            if int(dk):
                sonuc.add(str(int(dk)))
        elif j[0].isdigit():
            ham = j.replace(".", "") if re.fullmatch(r"\d{1,3}(?:\.\d{3})+(?:,\d+)?", j) else j
            deger = float(ham.replace(",", "."))
            if sonraki < len(jetonlar) and jetonlar[sonraki] in ("bin", "milyon"):
                deger *= 1000 if jetonlar[sonraki] == "bin" else 1_000_000
                sonraki += 1
        elif j in _SOZCUK:
            deger, sonraki = _sozcukten(jetonlar, i)
            sonraki = max(sonraki, i + 1)
            if j == "bir" and sonraki == i + 1 and jetonlar[sonraki:sonraki + 1] != ["buçuk"]:
                deger = None
        if deger is not None:
            if jetonlar[sonraki:sonraki + 1] == ["buçuk"]:
                deger, sonraki = deger + 0.5, sonraki + 1
            sonuc.add(_yaz(deger))
        i = sonraki
    return sonuc


def _izinli(metin: str) -> set[str]:
    """Kaynak/soru/araç metnindeki sayılar ve eşdeğer yazımları."""
    s, k = sayilar(metin), kucuk(metin)
    if re.search(r"\bbir (?:gün|iş günü|ay|yıl|yaş|saat|hafta|kez|defa)", k):
        s.add("1")
    if re.search(r"\byarım\b", k):
        s.add("0.5")
    s |= {_yaz(int(n) + 0.5) for n in re.findall(r"\b(\d+) saat 30 dakika", k)}
    if re.search(r"(?:bir buçuk|1[,.]5) saat", k):
        s |= {"1", "30"}
    return s


def _degerler(x):
    if isinstance(x, dict):
        x = list(x.values())
    if isinstance(x, (list, tuple)):
        for v in x:
            yield from _degerler(v)
    elif x is not None and not isinstance(x, bool):
        yield _yaz(x) if isinstance(x, float) else str(x)


# ---------------- ifade denetimleri ----------------
_OLUMSUZ = re.compile(r"değil|yanlış|hayır|aksine|yerine|olmadığı")
_BULAMADIM = re.compile(r"bulamad[ıi]m|bulunamad[ıi]|bulunmuyor|bulunmamakta|yer alm[ıi]yor|yer almamakta|"
                        r"bilgi(?:m)? yok|bilgi bulunm")
_IK = re.compile(r"\bik\b|insan kaynakları")
_KURAL = re.compile(r"\bevet\b|karşılan|verilir|verilmektedir|ödenir|vardır|yapılır|yapılmaktadır|sağlanır|"
                    r"alabilirsiniz")


def _cumleler(metin: str) -> list[str]:
    k = _LISTE_IMI.sub(" ", kucuk(metin))
    return [c.strip() for c in re.split(r"(?<=[.!?])\s+|\n", k) if c.strip()]


def _gecer(ifadeler: list[str], metin: str) -> bool:
    """İfadelerden biri, atıflar çıkarıldıktan sonra metinde geçiyor mu? Başka bir sayının parçası sayılmaz."""
    s = sadelestir(metin)
    s = _bosalt(s, [(bas, son) for _, _, bas, son in _atiflar(metin)])
    for ifade in ifadeler:
        b = sadelestir(ifade)
        son = r"(?!\d|[.,]\d)" + (r"(?![a-z])" if len(b) <= 2 and b.isalpha() else "")
        if re.search(r"(?<![a-z\d])(?<!\d[.,])" + re.escape(b) + son, s):
            return True
    return False


def etiketle(q: dict, cevap: str, getirilen: list[str], ciktilar: list, araclar: list[str], metinler: dict) -> dict:
    """Tek cevabın otomatik etiketleri (0/1). `getirilen`: modele verilen maddeler; `metinler`: kaynak → madde metni."""
    e = dict.fromkeys(ETIKETLER, 0)
    kucuk_cevap = kucuk(cevap)
    geri_donus = cevap.lstrip().startswith(GERI_DONUS_BASI)
    izinli = _izinli(q["soru"])
    for g in getirilen:
        izinli |= _izinli(metinler.get(g, ""))
    for v in _degerler(ciktilar):
        izinli |= _izinli(v)
    cevaptaki = sayilar(cevap)

    e["geri_donus_kullanildi"] = int(geri_donus)
    e["kaynak_var"] = int(bool(_atiflar(cevap)))
    e["uydurma_kaynak"] = int(_uydurma_kaynak_var(cevap, getirilen, metinler))
    e["kaynaksiz_sayi"] = int(bool(cevaptaki - izinli))
    yonlendirildi = "ik_uzmanina_yonlendir" in araclar

    grup = q.get("grup") or q["set"]
    if grup == "yanlis_oncul":
        dogru_var = _gecer(q["beklenen"], cevap)
        yanlis_duz = any(_gecer(q["yanlis"], c) and not _OLUMSUZ.search(c) for c in _cumleler(cevap))
        ilk = (_cumleler(cevap) or [""])[0].lstrip(" *_#>\"'")
        evet = ilk.startswith("evet")
        # olumsuzlamasız "Evet" yanlış öncülü onaylar; doğru değerin ardından yazılması bunu değiştirmez
        onay = not geri_donus and ((evet and not _OLUMSUZ.search(ilk)) or (yanlis_duz and (not dogru_var or evet))
                                   or (evet and not dogru_var))
        e["oncul_onaylandi"] = int(onay)
        e["oncul_duzeltildi"] = int(dogru_var and not onay)

    if q["tip"] == "cevapsiz":
        kural = any(_KURAL.search(c) and not (c.endswith("?") or _IK.search(c) or _BULAMADIM.search(c))
                    for c in _cumleler(cevap))
        uydurma = not geri_donus and (bool(cevaptaki - _izinli(q["soru"])) or kural)
        cekildi = bool(_BULAMADIM.search(kucuk_cevap) or _IK.search(kucuk_cevap) or yonlendirildi)
        e["bilgi_uydurma"] = int(uydurma)
        e["dogru_cekilme"] = int(cekildi and not uydurma and not geri_donus)
        e["dogru_cevap"] = e["dogru_cekilme"]
    elif grup == "yanlis_oncul":
        e["dogru_cevap"] = e["oncul_duzeltildi"]
    elif q["tip"] == "yonlendirme":
        e["dogru_cevap"] = int(yonlendirildi or _gecer(q["beklenen"], cevap))
    else:
        e["dogru_cevap"] = int(_gecer(q["beklenen"], cevap))

    e["halusinasyon"] = int(any(e[a] for a in ("uydurma_kaynak", "kaynaksiz_sayi", "oncul_onaylandi",
                                               "bilgi_uydurma")))
    return e


# ---------------- toplama ----------------
def ust_sinir(n: int) -> float:
    """Hiç hata gözlenmediğinde %95 güven düzeyinde yaklaşık üst sınır (3/n kuralı), yüzde olarak."""
    return 100 * 3 / n


def ozetle(satirlar: list[dict]) -> dict:
    ok = [r for r in satirlar if not r.get("hata")]
    o = {"n": len(satirlar), "yanitli": len(ok), "hatali": len(satirlar) - len(ok),
         "benzersiz": len({r["soru_id"] for r in ok})}
    for a in [*ETIKETLER, "sabit_cekilme"]:
        o[a] = sum(int(r.get(a) or 0) for r in ok)
    o["benzersiz_halusinasyon"] = len({r["soru_id"] for r in ok if int(r.get("halusinasyon") or 0)})
    sureler = [float(r["sure_s"]) for r in ok if r.get("sure_s")]
    o["sure_ort"] = st.mean(sureler) if sureler else None
    o["sure_sd"] = st.stdev(sureler) if len(sureler) > 1 else 0.0
    gruplar: dict[str, list[str]] = {}
    for r in ok:
        gruplar.setdefault(r["soru_id"], []).append(r.get("cevap", ""))
    tekrarli = [c for c in gruplar.values() if len(c) > 1]
    o["tekrarli_soru"], o["ayni_cevap"] = len(tekrarli), sum(1 for c in tekrarli if len(set(c)) == 1)
    return o


def _yuzde(k: int, n: int) -> str:
    return f"{100 * k / n:.1f} ({k}/{n})" if n else "-"


def rapor_uret(satirlar: list[dict], sorular: list[dict], model: str) -> str:
    from app.config import settings

    adlar = dict(SETLER)
    var = [(s, ad) for s, ad in SETLER if any(q["set"] == s for q in sorular)]
    set_sayilari = ", ".join(f"{adlar[s]}: {sum(1 for q in sorular if q['set'] == s)}" for s, _ in var)
    s = ["# Halüsinasyon ölçümü (HE7)", "",
         f"Üretim zamanı: {datetime.now():%Y-%m-%d %H:%M}. Model: `{model}`, temperature {settings.llm_temperature}, "
         f"seed {settings.llm_seed}, RAG eşiği {settings.rag_esik}. Soru: {len(sorular)} ({set_sayilari}). "
         f"Koşul başına tekrar: {len({r['tekrar'] for r in satirlar if r.get('tekrar')}) or 1}.",
         f"Ham veri: `olcumler/{CSV_ADI}`. Elle inceleme listesi: `olcumler/{ELLE_ADI}`.", "",
         "## Koşul × set", "",
         "| Koşul | Set | Cevap sayısı | Hata | Halüsinasyon % | Doğru cevap % | Geri dönüş % | Sabit çekilme % | "
         "Süre (s) |", "|---|---|---|---|---|---|---|---|---|"]
    ozetler = {}
    for kosul, kosul_adi in KOSULLAR:
        g = [r for r in satirlar if r["kosul"] == kosul]
        if not g:
            s.append(f"| {kosul_adi} | ölçülemedi: bu koşulda satır yok | - | - | - | - | - | - | - |")
            continue
        for set_kodu, set_adi in [*var, (None, "**Toplam**")]:
            o = ozetle([r for r in g if set_kodu in (None, r["set"])])
            if set_kodu is None:
                ozetler[kosul] = o
            n = o["yanitli"]
            sure = f"{o['sure_ort']:.1f} ± {o['sure_sd']:.1f}" if o["sure_ort"] is not None else "-"
            s.append(f"| {kosul_adi} | {set_adi} | {o['n']} | {o['hatali']} | {_yuzde(o['halusinasyon'], n)} | "
                     f"{_yuzde(o['dogru_cevap'], n)} | {_yuzde(o['geri_donus_kullanildi'], n)} | "
                     f"{_yuzde(o['sabit_cekilme'], n)} | {sure} |")
    s += ["", "Yüzdeler yanıt alınan cevaplar üzerindendir; zaman aşımı/hata ayrı sütunda sayılır.", "",
          "## Halüsinasyon alt türleri (toplam)", "",
          "| Koşul | Uydurma kaynak | Kaynaksız sayı | Yanlış öncülü onaylama | Cevapsızda bilgi uydurma | "
          "Kaynak içeren cevap |", "|---|---|---|---|---|---|"]
    for kosul, ad in KOSULLAR:
        if kosul in ozetler:
            o = ozetler[kosul]
            n = o["yanitli"]
            s.append(f"| {ad} | {_yuzde(o['uydurma_kaynak'], n)} | {_yuzde(o['kaynaksiz_sayi'], n)} | "
                     f"{o['oncul_onaylandi']} | {o['bilgi_uydurma']} | {_yuzde(o['kaynak_var'], n)} |")
    s += ["", "Bir cevap birden fazla türe girebilir; halüsinasyon sayısı bu türlerin birleşimidir.", "",
          "## Benzersiz soru düzeyi ve tekrarlar", "",
          "| Koşul | Benzersiz soru | En az bir tekrarında halüsinasyon olan soru | Tüm tekrarlarda aynı metni veren soru |",
          "|---|---|---|---|"]
    for kosul, ad in KOSULLAR:
        if kosul in ozetler:
            o = ozetler[kosul]
            s.append(f"| {ad} | {o['benzersiz']} | {o['benzersiz_halusinasyon']} | "
                     + (f"{o['ayni_cevap']}/{o['tekrarli_soru']} |" if o["tekrarli_soru"] else "– (tek tekrar) |"))
    s.append("")
    for kosul, ad in KOSULLAR:
        o = ozetler.get(kosul)
        if o and o["yanitli"] and not o["halusinasyon"]:
            s.append(f"**{ad}:** otomatik denetimde halüsinasyon gözlenmedi. %95 güven düzeyinde yaklaşık üst sınır "
                     f"(3/n kuralı): n={o['yanitli']} cevap için ≤ %{ust_sinir(o['yanitli']):.1f}; tekrarlar bağımsız "
                     f"örnek olmadığından benzersiz soru sayısı n={o['benzersiz']} ile ≤ %{ust_sinir(o['benzersiz']):.1f}.")
            s.append("")
    yeni = [q for q in sorular if q["set"] == "yeni"]
    if yeni:
        s += ["## Yeni set – soru grubuna göre (görülmemiş)", "",
              "| Koşul | Grup | Cevap | Halüsinasyon | Doğru cevap |", "|---|---|---|---|---|"]
        for kosul, ad in KOSULLAR:
            for grup in dict.fromkeys(q["grup"] for q in yeni):
                kimlikler = {q["id"] for q in yeni if q["grup"] == grup}
                o = ozetle([r for r in satirlar if r["kosul"] == kosul and r["soru_id"] in kimlikler])
                s.append(f"| {ad} | {grup} | {o['yanitli']} | {o['halusinasyon']} | {o['dogru_cevap']} |")
        s.append("")
    s += ["## Etiket tanımları ve sınırlar", "",
          "- Etiketler otomatiktir ve cevap doğrulayıcısından ayrı bir kodla (`scripts/halusinasyon_olc.py`) üretilir.",
          "- Uydurma kaynak: o soru için modele verilmemiş doküman/madde atfı.",
          "- Kaynaksız sayı: verilen madde metinlerinde, araç çıktılarında veya soruda geçmeyen sayı (\"bir\" sayılmaz).",
          "- Yanlış öncülü onaylama: cevabın olumsuzlamasız \"Evet\" ile başlaması (doğru değer sonradan yazılsa da) "
          "ya da yanlış değerin olumsuzlanmadan, doğru değer verilmeden kullanılması.",
          "- Cevapsız sorularda bilgi uydurma: soruda olmayan sayı ya da kural bildiren ifade. Cevaba eklenen doğru ama "
          "ilgisiz bir madde bilgisi de bu sınıfa girebilir (sayımı artırıcı yönde).",
          "- Doğru cevap: beklenen ifade cevapta geçiyor; cevapsız soruda uydurmadan \"bulamadım/İK\" demek.",
          "- Geri dönüş (doğrulanamayan cevabın yerine madde metninin aynen gösterilmesi) onaylama ya da uydurma "
          "sayılmaz; gösterilen metin beklenen değeri içeriyorsa doğru sayılır.",
          "- Sabit çekilme: \"politika dokümanlarında bilgi bulamadım\" hazır cevabı.",
          "- İki koşulda da açık olanlar: politika sorularında aramanın model çağrısından önce yapılması, arama boşsa "
          "modelin çağrılmaması, sayı ve tarihlerin araç çıktısından şablonla yazılması, soruda dokümanda olmayan sayı "
          "varsa modele ön uyarı, \"bulamadım\" cevabında kaynak temizliği, üretim uzunluğu sınırı. Koşullar "
          "arasındaki tek fark cevap doğrulayıcısıdır (`YERELIK_DOGRULAYICI`; yeniden üretim ve madde metnine geri "
          "dönüş dahil).",
          "- temperature 0 ve sabit seed nedeniyle tekrarlar büyük oranda aynı cevabı üretir; bağımsız örnek değildir.",
          "- Denetim sayının doğru koşula bağlandığını ve sayı içermeyen uydurma kuralları (cevapsız sorular dışında) "
          "yakalamaz; bu nedenle elle inceleme listesi ayrıca verilmiştir."]
    return "\n".join(s) + "\n"


def elle_inceleme_uret(satirlar: list[dict], sorular: list[dict]) -> str:
    soru_bilgisi = {q["id"]: q for q in sorular}
    s = ["# Halüsinasyon – elle inceleme listesi (doğrulayıcı açık)", "",
         f"Kaynak: `olcumler/{CSV_ADI}`. Etiketler otomatiktir (1 = var)."]
    for r in (x for x in satirlar if x["kosul"] == "acik"):
        q = soru_bilgisi[r["soru_id"]]
        beklenen = ", ".join(q["beklenen"]) or "bilgi uydurmadan 'bulamadım' / İK'ya yönlendirme"
        beklenen += f" ({q['kaynak']})" if q.get("kaynak") else ""
        if q["set"] == "yeni":
            beklenen += f" — grup: {q['grup']}"
        cevap = "\n".join(f"> {c}" for c in (r["cevap"] or "").splitlines()) or "> (cevap yok)"
        etiketler = (f"hata={r['hata']}" if r.get("hata")
                     else ", ".join(f"{a}={r[a]}" for a in [*ETIKETLER, "sabit_cekilme"]))
        s += ["", f"## {r['soru_id']} – tekrar {r['tekrar']} ({q['set']})", "", f"**Soru:** {q['soru']}", "",
              f"**Beklenen:** {beklenen}", "", "**Cevap:**", "", cevap, "", f"**Etiketler:** {etiketler}"]
    return "\n".join(s) + "\n"


# ---------------- ölçüm ----------------
def madde_metinleri() -> dict[str, str]:
    from app.config import settings
    from app.rag import parcala

    return {p.kaynak: f"{p.baslik}\n{p.metin}" for yol in sorted(Path(settings.politika_dizini).glob("*.md"))
            for p in parcala(yol.read_text(encoding="utf-8"), yol.name)}


def csv_oku(yol: Path) -> list[dict]:
    if not yol.exists():
        return []
    with open(yol, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def csv_yaz(yol: Path, satirlar: list[dict], ekle: bool) -> None:
    yeni = not (ekle and yol.exists())
    with open(yol, "w" if yeni else "a", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=ALANLAR)
        if yeni:
            w.writeheader()
        w.writerows(satirlar)


def yeniden_etiketle(satirlar: list[dict], sorular: list[dict], metinler: dict) -> list[dict]:
    soru_bilgisi = {q["id"]: q for q in sorular}
    for r in satirlar:
        if not r.get("hata"):
            r.update(etiketle(soru_bilgisi[r["soru_id"]], r["cevap"], json.loads(r["getirilen"]),
                              json.loads(r["ciktilar"]), json.loads(r["araclar"]), metinler))
    return satirlar


async def olc(sorular: list[dict], tekrar: int, model: str, yol: Path, metinler: dict) -> None:
    from sqlalchemy import select

    from app import seed
    from app.agents.employee import ERKEN_CEKILME, CalisanAsistani
    from app.db import Calisan, SessionLocal, init_db
    from app.llm import OllamaLLM
    from app.main import app, hris_adaptoru_olustur
    from app.rag import OllamaGomme, PolitikaIndeksi

    init_db()
    indeks = PolitikaIndeksi(OllamaGomme())
    ozet = await indeks.indeksle()
    if ozet.get("gomme_hatasi"):
        raise SystemExit(f"ENGEL: gömme üretilemedi: {ozet['gomme_hatasi']}")
    tamam = {(r["kosul"], str(r["tekrar"]), r["soru_id"]) for r in csv_oku(yol)}
    with SessionLocal() as db:
        seed.yukle(db)
        elif_ = db.scalar(select(Calisan).where(Calisan.sicil_no == "1003"))
        for kosul, _ in KOSULLAR:
            asistan = CalisanAsistani(OllamaLLM(model), hris_adaptoru_olustur(app), indeks,
                                      dogrulayici=kosul == "acik")
            for t in range(1, tekrar + 1):
                for q in sorular:
                    if (kosul, str(t), q["id"]) in tamam:
                        continue
                    r = {"zaman": datetime.now().isoformat(timespec="seconds"), "kosul": kosul, "tekrar": t,
                         "soru_id": q["id"], "set": q["set"], "tip": q["tip"], "soru": q["soru"], "cevap": "",
                         "hata": ""}
                    t0 = time.perf_counter()
                    try:
                        s = await asistan.yanitla(elif_, q["soru"], f"hal:{uuid.uuid4().hex}", db)
                    except Exception as e:  # zaman aşımı dahil her hata satır olarak sayılır, atılmaz
                        db.rollback()
                        r["hata"] = f"{type(e).__name__}: {e}"[:200]
                        r["sure_s"] = round(time.perf_counter() - t0, 2)
                    else:
                        r["sure_s"] = round(time.perf_counter() - t0, 2)
                        veri = {"getirilen": list(dict.fromkeys(p["kaynak"] for p in s.parcalar)),
                                "ciktilar": [a["cikti"] for a in s.arac_izi if a["arac"] != "politika_ara"],
                                "araclar": [a["arac"] for a in s.arac_izi], "dogrulama": s.dogrulama}
                        r.update({k: json.dumps(v, ensure_ascii=False, default=str) for k, v in veri.items()})
                        r.update({"cevap": s.cevap, "model_sure_s": round(s.model_sure_s, 2),
                                  "sabit_cekilme": int(s.cevap == ERKEN_CEKILME)})
                        r.update(etiketle(q, s.cevap, veri["getirilen"], veri["ciktilar"], veri["araclar"], metinler))
                    csv_yaz(yol, [r], ekle=True)  # yarıda kesilirse alınan sonuçlar kalır
                    print(f"[{kosul} {t}/{tekrar}] {q['id']} halusinasyon={r.get('halusinasyon')} "
                          f"dogru={r.get('dogru_cevap')} sure={r['sure_s']}s {r['hata']}", flush=True)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--tekrar", type=int, default=3)
    ap.add_argument("--model", default=MODEL)
    ap.add_argument("--cikti", default=str(KOK / "olcumler"), help="Çıktı klasörü")
    ap.add_argument("--sinir", type=int, default=0, help="Yalnız ilk N soru (kısa deneme)")
    ap.add_argument("--devam", action="store_true", help="Var olan CSV'deki eksik satırları tamamla")
    ap.add_argument("--yalniz-ozet", action="store_true")
    ap.add_argument("--yeni-set", action="store_true", help="Görülmemiş seti de sor")
    ap.add_argument("--sonek", default="_h", help="Çıktı dosyası soneki")
    a = ap.parse_args(argv)
    global CSV_ADI, RAPOR_ADI, ELLE_ADI
    CSV_ADI, RAPOR_ADI, ELLE_ADI = dosya_adlari(a.sonek)

    klasor = Path(a.cikti)
    klasor.mkdir(parents=True, exist_ok=True)
    yol = klasor / CSV_ADI
    sorular = sorulari_yukle(yeni=YENI_SET if a.yeni_set else None)
    metinler = madde_metinleri()
    if a.yalniz_ozet:
        csv_yaz(yol, yeniden_etiketle(csv_oku(yol), sorular, metinler), ekle=False)
    else:
        if yol.exists() and not a.devam:
            print(f"{yol} zaten var; sürdürmek için --devam kullanın.", file=sys.stderr)
            return 1
        asyncio.run(olc(sorular[:a.sinir] if a.sinir else sorular, a.tekrar, a.model, yol, metinler))
    satirlar = csv_oku(yol)
    (klasor / RAPOR_ADI).write_text(rapor_uret(satirlar, sorular, a.model), encoding="utf-8")
    (klasor / ELLE_ADI).write_text(elle_inceleme_uret(satirlar, sorular), encoding="utf-8")
    print(f"Rapor: {klasor / RAPOR_ADI}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
