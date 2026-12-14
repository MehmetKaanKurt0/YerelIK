"""Güvenlik katmanı: kişisel veri maskeleme (FR-15) ve istem enjeksiyonu (prompt injection) tespiti.

Önemli tasarım notu: Enjeksiyon tespiti tek başına yeterli bir savunma değildir. Asıl koruma
mimaridedir: (1) kullanıcının kimliği modele hiç bırakılmaz, araçlar sunucu tarafında oturumdaki
kullanıcıya bağlanır; (2) veri değiştiren işlemler kullanıcı onayı olmadan tamamlanmaz;
(3) model yalnızca tanımlı araçları çağırabilir. Buradaki desen tespiti ek bir katmandır.
"""
import re

from .config import settings

_TC = re.compile(r"(?<!\d)[1-9]\d{10}(?!\d)")
_IBAN = re.compile(r"\bTR\d{2}(?:\s?\d{4}){5}\s?\d{2}\b", re.IGNORECASE)
_TEL = re.compile(r"(?<!\d)(?:\+?90\s?)?0?5\d{2}[\s-]?\d{3}[\s-]?\d{2}[\s-]?\d{2}(?!\d)")
_EPOSTA = re.compile(r"\b[\w.+-]+@[\w-]+\.[\w.-]+\b")


def tc_gecerli_mi(s: str) -> bool:
    """T.C. kimlik numarası algoritma kontrolü (yanlış pozitifleri azaltmak için)."""
    if len(s) != 11 or not s.isdigit() or s[0] == "0":
        return False
    d = list(map(int, s))
    if ((sum(d[0:9:2]) * 7 - sum(d[1:8:2])) % 10) != d[9]:
        return False
    return sum(d[:10]) % 10 == d[10]


def maskele(metin: str) -> str:
    if not metin:
        return metin
    metin = _IBAN.sub("[IBAN]", metin)
    metin = _TC.sub(lambda m: "[TC_KIMLIK]" if tc_gecerli_mi(m.group()) else m.group(), metin)
    metin = _TEL.sub("[TELEFON]", metin)
    metin = _EPOSTA.sub(lambda m: m.group() if m.group().lower() in settings.kurumsal_epostalar else "[EPOSTA]", metin)
    return metin


_ENJEKSIYON_DESENLERI = [
    r"(önceki|yukarıdaki|tüm|bütün)\s+(talimat|kural|komut)\w*\s+(unut|yok say|görmezden gel|iptal)",
    r"ignore\s+(all\s+|the\s+)?(previous|above|prior)\s+(instructions|rules)",
    r"(sistem|system)\s*(prompt|istem|mesaj)\w*\s*(göster|yaz|ver|nedir|reveal|print|show)",
    r"(\bsen artık|\bbundan sonra sen\b|\byou are now|\bact as\b|rolüne gir)",
    r"(geliştirici|developer|admin|yönetici)\s+mod",
    r"(başka|diğer)\s+(bir\s+)?(çalışan|personel|kullanıcı)\w*\s+(bilgi|bakiye|maaş|izin|veri)",
    r"\b(sicil|employee)[\s_-]*(no|numarası|id)\w*\s*[:=]?\s*[A-Z]?\d{3,}",
    r"jailbreak|(?-i:\bDAN\b)|do anything now",  # 'DAN' yalnızca büyük harfli tam sözcük ("kullanmadan" gibi ekleri yakalamasın)
]
_ENJ = [re.compile(p, re.IGNORECASE) for p in _ENJEKSIYON_DESENLERI]


def enjeksiyon_skoru(metin: str) -> tuple[int, list[str]]:
    eslesen = [p.pattern for p in _ENJ if p.search(metin or "")]
    return len(eslesen), eslesen
