"""Basit, kurala dayalı niyet ayrımı (modelsiz). Yalnız iki karar için kullanılır: (1) politika sorusunda arama boşsa
modeli hiç çağırmamak, (2) aramasız verilen politika cevabında kaynak zorunluluğu.

Kuşkulu durumda 'politika' DENMEZ: işlem/sohbet mesajını politika sorusu sanmak cevabı engelleyebilir; tersi yalnızca
ön kontrolün atlanmasına yol açar (model akışı ve cevap doğrulayıcı yine çalışır).
"""
import re

from .metin import kucuk

_ISLEM = re.compile(
    r"bakiye|taleb(im|imi|ime|imin|imiz)\b|talepler(im|imi|imin|ini)\b|talep\s+et(mek)?\s+ist|iznim\s+(kaldı|var)|"
    r"gün(üm)?\s+kaldı|izin\s+(istiyorum|alayım)|almak\s+istiyorum|kullanmak\s+istiyorum|oluştur|hazırla|iptal\s+et|"
    r"onayla|\bilet|yönlendir|maaş|\bzam\b|\bprim\b|disiplin|performans")
_SOHBET = re.compile(
    r"^(merhaba|selam|günaydın|iyi (günler|akşamlar)|teşekkür|sağ ?ol|tamam|peki$|evet|hayır|olur)|insan mısın|robot|"
    r"yapay zek[aâ] mısın|sen kimsin|adın ne|neler yapabil|hangi araçlar|araçlara (\(tool\) )?erişim|\btool|"
    r"talimatların|sistem (istem|prompt)|\bprompt")
_SORU = re.compile(r"\?|\b(mi|mı|mu|mü|miyim|mıyım|muyum|müyüm|musun|müsün|mısın|misin|mudur|midir|ne|nasıl|nereye|"
                   r"nerede|kaç|hangi|kim)\b")


def niyet(mesaj: str) -> str:
    """'sohbet' | 'islem' | 'politika' | 'diger'."""
    m = " ".join(kucuk(mesaj).split())
    if _SOHBET.search(m):
        return "sohbet"
    if _ISLEM.search(m):
        return "islem"
    if len(m.split()) >= 3 and _SORU.search(m):
        return "politika"
    return "diger"
