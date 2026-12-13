"""HRIS adaptör katmanı (FR-14).

Asistan şirket İK sistemiyle yalnızca bu arayüz üzerinden konuşur. Farklı bir İK yazılımına
entegrasyon için `HRISAdapter`'dan türeyen yeni bir sınıf yazmak yeterlidir.
"""
from abc import ABC, abstractmethod
from datetime import date

import httpx

from ..config import settings


class HRISHatasi(Exception):
    def __init__(self, mesaj: str, kod: int = 400):
        super().__init__(mesaj)
        self.mesaj, self.kod = mesaj, kod


class HRISAdapter(ABC):
    @abstractmethod
    async def calisan_bilgisi(self, sicil: str) -> dict: ...

    @abstractmethod
    async def izin_bakiyesi(self, sicil: str, yil: int | None = None) -> dict: ...

    @abstractmethod
    async def izin_talebi_olustur(self, sicil: str, tur: str, baslangic: date, bitis: date,
                                  aciklama: str | None = None) -> dict: ...

    @abstractmethod
    async def izin_talepleri(self, sicil: str) -> list[dict]: ...

    @abstractmethod
    async def talebi_gonder(self, sicil: str, talep_id: int) -> dict: ...

    @abstractmethod
    async def bekleyen_talepler(self, goren_sicil: str) -> list[dict]: ...

    @abstractmethod
    async def talep_karar(self, talep_id: int, karar: str, karar_veren_sicil: str) -> dict: ...


class RestHRISAdapter(HRISAdapter):
    """REST tabanlı HRIS (prototipte mock HRIS) için adaptör."""

    def __init__(self, base_url: str | None = None, api_key: str | None = None,
                 transport: httpx.AsyncBaseTransport | None = None):
        self.base_url = base_url or settings.hris_base_url
        self.api_key = api_key or settings.hris_api_key
        self.transport = transport  # testlerde uygulama içi (ASGI) taşıma kullanılır

    async def _istek(self, method: str, yol: str, **kw):
        async with httpx.AsyncClient(base_url=self.base_url, transport=self.transport,
                                     headers={"X-API-Key": self.api_key}, timeout=15) as c:
            r = await c.request(method, yol, **kw)
        if r.status_code >= 400:
            try:
                mesaj = r.json().get("detail", r.text)
            except ValueError:
                mesaj = r.text
            raise HRISHatasi(str(mesaj), r.status_code)
        return r.json()

    async def calisan_bilgisi(self, sicil):
        return await self._istek("GET", f"/calisanlar/{sicil}")

    async def izin_bakiyesi(self, sicil, yil=None):
        return await self._istek("GET", f"/calisanlar/{sicil}/izin-bakiyesi",
                                 params={"yil": yil} if yil else None)

    async def izin_talebi_olustur(self, sicil, tur, baslangic, bitis, aciklama=None):
        return await self._istek("POST", f"/calisanlar/{sicil}/izin-talepleri",
                                 json={"tur": tur, "baslangic": baslangic.isoformat(),
                                       "bitis": bitis.isoformat(), "aciklama": aciklama})

    async def izin_talepleri(self, sicil):
        return await self._istek("GET", f"/calisanlar/{sicil}/izin-talepleri")

    async def talebi_gonder(self, sicil, talep_id):
        return await self._istek("POST", f"/izin-talepleri/{talep_id}/gonder", params={"sicil": sicil})

    async def bekleyen_talepler(self, goren_sicil):
        return await self._istek("GET", "/izin-talepleri", params={"goren_sicil": goren_sicil})

    async def talep_karar(self, talep_id, karar, karar_veren_sicil):
        return await self._istek("POST", f"/izin-talepleri/{talep_id}/karar",
                                 json={"karar": karar, "karar_veren_sicil": karar_veren_sicil})
