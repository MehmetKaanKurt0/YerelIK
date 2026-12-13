"""Çalışan girişinde parola deneme sınırı: hesap ve IP bazlı.

Hak, parola doğrulanmadan ÖNCE ayrılır (kilit altında); böylece aynı anda gönderilen istekler sınırı aşamaz.
Başarılı girişte ayrılan hak geri verilir. Durum süreç içidir: yeniden başlatmada sıfırlanır; çok süreçli
kurulumda paylaşımlı bir depoya taşınmalıdır.
"""
import threading
import time
from collections import deque

PENCERE_S = 300  # deneme penceresi ve kilit süresi
HESAP_LIMIT = 5
IP_LIMIT = 20
_BUDAMA_ESIGI = 10_000  # rastgele e-postalarla bellek şişmesine karşı

_kilit = threading.Lock()
_denemeler: dict[tuple[str, str], deque] = {}
_kilitli: dict[tuple[str, str], float] = {}  # anahtar -> kilidin bitiş anı


def _simdi() -> float:
    return time.monotonic()


def ip_maskele(ip: str) -> str:
    """Denetim kaydı için: IP adresinin son bloğu gizlenir."""
    for ayrac in (".", ":"):
        if ayrac in ip:
            return ip.rsplit(ayrac, 1)[0] + ayrac + "x"
    return ip


def sifirla() -> None:
    with _kilit:
        _denemeler.clear()
        _kilitli.clear()


def _temizle(simdi: float) -> None:
    for a in [a for a, b in _kilitli.items() if b <= simdi]:
        del _kilitli[a]
        _denemeler.pop(a, None)
    if len(_denemeler) > _BUDAMA_ESIGI:
        for a in [a for a, q in _denemeler.items() if a not in _kilitli and (not q or simdi - q[-1] > PENCERE_S)]:
            del _denemeler[a]


def dene(eposta: str, ip: str) -> dict | None:
    """Bir giriş denemesi için hak ayırır. Kilitliyse None; aksi halde {"kilitledi": bool, ...} döner."""
    anahtarlar = ((("hesap", eposta), HESAP_LIMIT), (("ip", ip), IP_LIMIT))
    with _kilit:
        simdi = _simdi()
        _temizle(simdi)
        if any(a in _kilitli for a, _ in anahtarlar):
            return None
        kilitlenen = []
        for a, limit in anahtarlar:
            q = _denemeler.setdefault(a, deque())
            while q and simdi - q[0] > PENCERE_S:
                q.popleft()
            q.append(simdi)
            if len(q) >= limit:
                _kilitli[a] = simdi + PENCERE_S
                kilitlenen.append(a)
        return {"kilitledi": bool(kilitlenen), "kilitlenen": kilitlenen, "an": simdi}


def basarili(eposta: str, ip: str, deneme: dict) -> None:
    """Başarılı giriş: hesap sayacı sıfırlanır, IP sayacından yalnız bu deneme düşülür."""
    with _kilit:
        _denemeler.pop(("hesap", eposta), None)
        _kilitli.pop(("hesap", eposta), None)
        ip_a = ("ip", ip)
        q = _denemeler.get(ip_a)
        if q and deneme["an"] in q:
            q.remove(deneme["an"])
        if ip_a in deneme["kilitlenen"]:
            _kilitli.pop(ip_a, None)
