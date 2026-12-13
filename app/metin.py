"""Türkçe metin yardımcıları: I/ı ve İ/i dönüşümüne dikkat eden küçük harfe çevirme ve sadeleştirme."""
import re
import unicodedata

_ASCII = str.maketrans({"ı": "i", "ş": "s", "ğ": "g", "ü": "u", "ö": "o", "ç": "c", "â": "a", "î": "i", "û": "u"})
_KELIME = re.compile(r"[a-z0-9]+")


def kucuk(metin: str) -> str:
    """Türkçe kurallarıyla küçük harf: I→ı, İ→i (Python'un varsayılan lower() 'İ'yi bozar)."""
    metin = unicodedata.normalize("NFC", metin or "")
    return metin.replace("İ", "i").replace("I", "ı").lower()


def sadelestir(metin: str) -> str:
    """Küçük harf + aksan/Türkçe karakter sadeleştirme (arama ve karşılaştırma için)."""
    return kucuk(metin).translate(_ASCII)


def kelimeler(metin: str) -> list[str]:
    return _KELIME.findall(sadelestir(metin))
