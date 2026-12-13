"""Aday ön görüşme ve İK değerlendirme uçları (E3). Tüm uçlar denetim kaydına yazılır."""
import time
from collections import defaultdict, deque

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from . import audit
from .agents.candidate import DurumHatasi
from .auth import aday_token_uret, aktif_aday, rol_gerekli
from .db import Aday, Calisan, Gorusme, GorusmeCevabi, PuanOnerisi, get_db

router = APIRouter(tags=["aday-gorusme"])

# Kod ile girişte kaba kuvvet denemesini yavaşlatır (süreç içi; üretimde tek kullanımlık, süreli bağlantı önerilir)
_BASARISIZ: dict[str, deque] = defaultdict(deque)
_PENCERE_S, _LIMIT = 300, 10


class AdayGiris(BaseModel):
    kod: str = Field(..., min_length=1, max_length=20)


class BaslaGirdi(BaseModel):
    onay: bool = False


class CevapGirdi(BaseModel):
    cevap: str = Field(..., max_length=4000)


class PuanKarari(BaseModel):
    karar: str = Field(..., pattern="^(kabul|degistir)$")
    puan: int | None = Field(None, ge=1, le=5)
    gerekce: str | None = Field(None, max_length=1000)


def _asistan(request: Request):
    a = getattr(request.app.state, "aday_asistani", None)
    if a is None:
        raise HTTPException(503, "Aday görüşme asistanı hazır değil")
    return a


def _hata(e: Exception) -> HTTPException:
    return HTTPException(409 if isinstance(e, DurumHatasi) else 422, str(e))


# ---------------- aday uçları ----------------
@router.post("/aday/giris")
def aday_giris(g: AdayGiris, request: Request, db: Session = Depends(get_db)):
    ip = request.client.host if request.client else "?"
    pencere, simdi = _BASARISIZ[ip], time.monotonic()
    while pencere and simdi - pencere[0] > _PENCERE_S:
        pencere.popleft()
    if len(pencere) >= _LIMIT:
        raise HTTPException(429, "Çok fazla hatalı deneme. Lütfen birkaç dakika sonra tekrar deneyin.")
    aday = db.scalar(select(Aday).where(Aday.aday_kodu == g.kod.strip().upper()))
    if aday is None:
        pencere.append(simdi)
        audit.kaydet(db, "aday_basarisiz_giris", None)
        raise HTTPException(401, "Aday kodu geçersiz")
    audit.kaydet(db, "aday_giris", None, aday_kodu=aday.aday_kodu)
    asistan = _asistan(request)
    return {"token": aday_token_uret(aday), "aday": asistan.durum(db, aday)}


@router.get("/aday/gorusme")
def aday_durum(request: Request, aday: Aday = Depends(aktif_aday), db: Session = Depends(get_db)):
    return _asistan(request).durum(db, aday)


@router.post("/aday/gorusme/basla")
async def aday_basla(g: BaslaGirdi, request: Request, aday: Aday = Depends(aktif_aday), db: Session = Depends(get_db)):
    try:
        return await _asistan(request).baslat(db, aday, g.onay)
    except (PermissionError, ValueError) as e:
        raise _hata(e)


@router.post("/aday/gorusme/cevap")
async def aday_cevap(g: CevapGirdi, request: Request, aday: Aday = Depends(aktif_aday), db: Session = Depends(get_db)):
    # Görüşme kimliği istekten ALINMAZ: aday yalnızca kendi (oturumdaki) görüşmesine yazabilir.
    try:
        return await _asistan(request).cevapla(db, aday, g.cevap)
    except ValueError as e:
        raise _hata(e)


@router.post("/aday/insan-gorusmesi-talep")
def aday_insan_talebi(aday: Aday = Depends(aktif_aday), db: Session = Depends(get_db)):
    """IK-POL-05 Madde 3: aday ön görüşmeyi bir İK uzmanıyla yapmayı talep edebilir."""
    aday.insan_gorusmesi_talebi = True
    db.commit()
    audit.kaydet(db, "aday_insan_gorusmesi_talebi", None, aday_kodu=aday.aday_kodu)
    return {"mesaj": "Talebiniz İK ekibine iletildi."}


# ---------------- İK uçları ----------------
def _puan_json(p: PuanOnerisi) -> dict:
    return {"id": p.id, "kriter": p.kriter.ad, "kriter_aciklama": p.kriter.aciklama, "agirlik": p.kriter.agirlik,
            "onerilen_puan": p.onerilen_puan, "kanit": p.kanit, "gerekce": p.gerekce,
            "kanit_dogrulandi": p.kanit_dogrulandi, "nihai_puan": p.nihai_puan, "ik_uzmani_id": p.ik_uzmani_id,
            "degisiklik_gerekcesi": p.degisiklik_gerekcesi}


def _puanlar(db: Session, gid: int) -> list[PuanOnerisi]:
    return list(db.scalars(select(PuanOnerisi).where(PuanOnerisi.gorusme_id == gid).order_by(PuanOnerisi.id)))


@router.get("/ik/gorusmeler")
def ik_gorusmeler(k: Calisan = Depends(rol_gerekli("ik")), db: Session = Depends(get_db)):
    liste = []
    for g in db.scalars(select(Gorusme).order_by(Gorusme.id.desc())):
        pl = _puanlar(db, g.id)
        liste.append({"id": g.id, "aday_kodu": g.aday.aday_kodu, "pozisyon": g.aday.pozisyon.ad, "durum": g.durum,
                      "baslangic": g.baslangic.isoformat(), "bitis": g.bitis.isoformat() if g.bitis else None,
                      "insan_gorusmesi_talebi": g.aday.insan_gorusmesi_talebi, "uyari": bool(g.uyari),
                      "puan_sayisi": len(pl), "nihai_puan_sayisi": sum(1 for p in pl if p.nihai_puan is not None)})
    audit.kaydet(db, "ik_gorusme_listesi", k.id, adet=len(liste))
    return liste


@router.get("/ik/gorusmeler/{gorusme_id}")
def ik_gorusme_detay(gorusme_id: int, k: Calisan = Depends(rol_gerekli("ik")), db: Session = Depends(get_db)):
    g = db.get(Gorusme, gorusme_id)
    if g is None:
        raise HTTPException(404, "Görüşme bulunamadı")
    cevaplar = db.scalars(select(GorusmeCevabi).where(GorusmeCevabi.gorusme_id == g.id).order_by(GorusmeCevabi.id))
    audit.kaydet(db, "ik_gorusme_goruntule", k.id, gorusme_id=g.id, aday_kodu=g.aday.aday_kodu)
    return {"id": g.id, "aday_kodu": g.aday.aday_kodu, "pozisyon": g.aday.pozisyon.ad, "durum": g.durum,
            "baslangic": g.baslangic.isoformat(), "bitis": g.bitis.isoformat() if g.bitis else None,
            "ozet": g.ozet, "puanlama_notu": g.puanlama_notu, "uyari": g.uyari,
            "insan_gorusmesi_talebi": g.aday.insan_gorusmesi_talebi,
            "cevaplar": [{"soru": c.soru.metin, "cevap": c.cevap_metni, "takip_sorusu": c.takip_sorusu,
                          "takip_cevabi": c.takip_cevabi} for c in cevaplar],
            "puanlar": [_puan_json(p) for p in _puanlar(db, g.id)],
            "bilgi": "Puanlar yapay zekâ ÖNERİSİDİR; nihai karar İK uzmanına aittir."}


@router.post("/ik/puan/{puan_id}")
def ik_puan(puan_id: int, g: PuanKarari, k: Calisan = Depends(rol_gerekli("ik")), db: Session = Depends(get_db)):
    """Öneriyi kabul et ya da değiştir. Değiştirirken gerekçe zorunludur. Nihai puanı YALNIZCA bu uç yazar."""
    p = db.get(PuanOnerisi, puan_id)
    if p is None:
        raise HTTPException(404, "Puan önerisi bulunamadı")
    onceki = p.nihai_puan
    if g.karar == "kabul":
        if p.onerilen_puan is None:
            raise HTTPException(422, "Bu kriter için otomatik öneri yok; 'degistir' ile puan ve gerekçe girin")
        p.nihai_puan, p.degisiklik_gerekcesi = p.onerilen_puan, None
    else:
        if g.puan is None:
            raise HTTPException(422, "Puan (1-5) zorunlu")
        if not (g.gerekce or "").strip() or len(g.gerekce.strip()) < 5:
            raise HTTPException(422, "Puanı değiştirirken gerekçe zorunludur (en az 5 karakter)")
        p.nihai_puan, p.degisiklik_gerekcesi = g.puan, g.gerekce.strip()
    p.ik_uzmani_id = k.id
    db.commit()
    audit.kaydet(db, "ik_puan_kabul" if g.karar == "kabul" else "ik_puan_degistir", k.id, puan_id=p.id,
                 gorusme_id=p.gorusme_id, kriter=p.kriter.ad, onerilen=p.onerilen_puan, onceki_nihai=onceki,
                 nihai=p.nihai_puan, gerekce=p.degisiklik_gerekcesi)
    return _puan_json(p)
