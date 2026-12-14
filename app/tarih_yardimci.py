"""Türkçe tarih/süre ifadelerini izin başlangıç ve bitiş tarihine çevirir (I2).

Tarih aritmetiği modele bırakılmaz. Kurallar:
- "bugün", "yarın", "öbür gün", "N gün/hafta sonra", hafta günleri ("bu cuma" bugün dahil; "gelecek/önümüzdeki
  pazartesi" ve yalın gün adı bugünden sonraki ilk; "haftaya salı" sonraki takvim haftası), "15 Ocak", "15.01",
  "21-23 Aralık", "... -den ... -e kadar".
- Süre iş günü sayılır (1 hafta = 5 iş günü). Başlangıç hafta sonu ya da tatile denk gelirse ilk iş gününe kayar.
- Yıl yazılmamışsa ve tarih geçmişte kalıyorsa sonraki yıl.
Belirsiz ifadede (başlangıç yok, birden çok ayrı tarih, "-den itibaren" var ama süre yok, yarım gün) None döner;
çağıran o zaman modelin verdiği tarihi kullanır. Sonuç her durumda TASLAKTIR; kullanıcı onaylamadan kayıt oluşmaz.
"""
import re
from datetime import date, timedelta

from .hris.mock_api import is_gunu_mu
from .metin import sadelestir

_AYLAR = ["ocak", "subat", "mart", "nisan", "mayis", "haziran", "temmuz", "agustos", "eylul", "ekim", "kasim",
          "aralik"]
_AY = "|".join(_AYLAR)
_GUNLER = {"pazartesi": 0, "sali": 1, "carsamba": 2, "persembe": 3, "cuma": 4, "cumartesi": 5, "pazar": 6}
_SAYILAR = {"bir": 1, "iki": 2, "uc": 3, "dort": 4, "bes": 5, "alti": 6, "yedi": 7, "sekiz": 8, "dokuz": 9, "on": 10}
_SAYI = r"(\d{1,2}|" + "|".join(_SAYILAR) + r")"

_ARALIK_AY = re.compile(rf"\b(\d{{1,2}})\s*(?:-|–|ila)\s*(\d{{1,2}})\s+({_AY})\b")
_SONRA = re.compile(rf"\b{_SAYI}\s+(gun|hafta)\s+sonra(?:dan|ki)?\b")
_SURE = re.compile(rf"\b{_SAYI}\s*(?:is\s+)?(gun|hafta)(?:u|luk|lik)?\b(?!\s*(?:once|sonu|ici|de\b|da\b))")
_TARIH = re.compile(
    rf"(?P<iso>\b\d{{4}}-\d{{2}}-\d{{2}}\b)|"
    rf"\b(?P<g1>\d{{1,2}})\s+(?P<ay_adi>{_AY})\b(?:\s+(?P<y1>\d{{4}}))?|"
    rf"(?<![\d.])\b(?P<g2>\d{{1,2}})[./](?P<a2>\d{{2}})(?:[./](?P<y2>\d{{4}}))?(?![\d])(?!\s*(?:saat|tl|gun|%))|"
    rf"\b(?P<bugun>bugun)|\b(?P<yarin>yarin)(?!\w*\s+sonra)|\b(?P<obur>obur\s+gun)|"
    rf"(?:\b(?P<on_ek>bu|gelecek|onumuzdeki|haftaya|gelecek hafta|onumuzdeki hafta)\s+)?"
    rf"\b(?P<gun_adi>pazartesi|sali|carsamba|persembe|cumartesi|cuma|pazar)(?=$|\W|gun|dan|den|ya|ye|yi|si\b)")
_ITIBAREN = re.compile(r"\bitibaren\b|\bbasla")
_AYRILMA_EKI = re.compile(r"['’]?(?:den|dan|ten|tan)\b")
_ARADA = re.compile(r"\s*(?:['’]?(?:den|dan|ten|tan)|-|–|ila)\s*")


def _sayi(x: str) -> int:
    return int(x) if x.isdigit() else _SAYILAR[x]


def _is_gunune_kaydir(g: date) -> date:
    while not is_gunu_mu(g):
        g += timedelta(days=1)
    return g


def _bitis(baslangic: date, is_gunu: int) -> date:
    g, kalan = baslangic, is_gunu - 1
    while kalan:
        g += timedelta(days=1)
        kalan -= is_gunu_mu(g)
    return g


def _takvim(gun: int, ay: int, yil: str | None, taban: date) -> date | None:
    """Geçersiz tarih None; yıl yoksa `taban`dan önceye düşen tarih sonraki yıla alınır."""
    try:
        d = date(int(yil) if yil else taban.year, ay, gun)
        return d if yil or d >= taban else date(taban.year + 1, ay, gun)
    except ValueError:
        return None


def _gun_adi(on_ek: str | None, hedef: int, bugun: date, taban: date | None) -> date:
    if taban:  # aralığın bitişi: başlangıçtan itibaren ilk o gün
        return taban + timedelta(days=(hedef - taban.weekday()) % 7)
    if on_ek and "hafta" in on_ek:  # "haftaya salı": sonraki takvim haftası
        return bugun - timedelta(days=bugun.weekday()) + timedelta(days=7 + hedef)
    fark = (hedef - bugun.weekday()) % 7
    return bugun + timedelta(days=fark if on_ek == "bu" else fark or 7)


def _coz_tarih(m: re.Match, bugun: date, taban: date | None) -> date | None:
    if m["iso"]:
        try:
            return date.fromisoformat(m["iso"])
        except ValueError:
            return None
    if m["ay_adi"]:
        return _takvim(int(m["g1"]), _AYLAR.index(m["ay_adi"]) + 1, m["y1"], taban or bugun)
    if m["a2"]:
        return _takvim(int(m["g2"]), int(m["a2"]), m["y2"], taban or bugun)
    if m["bugun"]:
        return bugun
    if m["yarin"]:
        return bugun + timedelta(days=1)
    if m["obur"]:
        return bugun + timedelta(days=2)
    return _gun_adi(m["on_ek"], _GUNLER[m["gun_adi"]], bugun, taban)


def coz(ifade: str, bugun: date | None = None) -> tuple[date, date] | None:
    """(başlangıç, bitiş) ya da ifade tek anlamlı değilse None."""
    bugun = bugun or date.today()
    s = sadelestir(ifade or "")
    if re.search(r"\byarim\b", s):
        return None

    aralik = _ARALIK_AY.search(s)
    if aralik:
        ay = _AYLAR.index(aralik[3]) + 1
        bas = _takvim(int(aralik[1]), ay, None, bugun)
        bit = bas and _takvim(int(aralik[2]), ay, None, bas)
        return (_is_gunune_kaydir(bas), bit) if bit and _is_gunune_kaydir(bas) <= bit else None

    goreli = list(_SONRA.finditer(s))
    for m in goreli:
        s = s[:m.start()] + " " * len(m.group()) + s[m.end():]
    sureler = [_sayi(m[1]) * (5 if m[2] == "hafta" else 1) for m in _SURE.finditer(s)]
    tarihler = list(_TARIH.finditer(s))
    if len(sureler) > 1 or len(goreli) + len(tarihler) > 2 or (goreli and tarihler):
        return None

    if goreli:
        m = goreli[0]
        bas = bugun + timedelta(days=_sayi(m[1]) * (7 if m[2] == "hafta" else 1))
    elif not tarihler:
        return None
    else:
        bas = _coz_tarih(tarihler[0], bugun, None)
    if bas is None:
        return None

    if len(tarihler) == 2:  # yalnız "X-Y", "X'ten Y'ye", "... kadar / arası" kalıpları aralıktır; yoksa belirsiz
        arada = s[tarihler[0].end():tarihler[1].start()]
        kalip = _ARADA.fullmatch(arada) or re.search(r"\bkadar\b|\barasi", s[tarihler[1].end():])
        if not kalip or sureler:
            return None
        bit = _coz_tarih(tarihler[1], bugun, bas)
        bas = _is_gunune_kaydir(bas)
        return (bas, bit) if bit and bas <= bit else None

    if not sureler:  # süre yoksa tek gün; "-den itibaren" ise süresi bilinmeyen bir başlangıçtır
        son = tarihler[0].end() if tarihler else goreli[0].end()
        if _ITIBAREN.search(s) or _AYRILMA_EKI.match(s[son:]):
            return None
    elif sureler[0] < 1:
        return None
    bas = _is_gunune_kaydir(bas)
    return bas, _bitis(bas, sureler[0] if sureler else 1)
