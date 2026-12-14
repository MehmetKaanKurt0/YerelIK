"""Mock HRIS (şirket İK sistemi) REST API'si.

Gerçek kurulumda bu servis şirketin mevcut İK yazılımıdır (ör. SAP SuccessFactors, Logo,
Workday vb.). Asistan bu API'yi yalnızca `adapter.py` üzerinden çağırır; başka bir HRIS'e
geçmek için yalnızca adaptör değiştirilir (FR-14).
Erişim servis anahtarı ile korunur (X-API-Key).
"""
from datetime import date, datetime, timedelta

from fastapi import APIRouter, Depends, Header, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..config import settings
from ..db import Calisan, IzinBakiyesi, IzinTalebi, get_db

router = APIRouter(prefix="/hris/v1", tags=["mock-hris"])

# Sabit tarihli resmî tatiller (dini bayramlar yıla göre değiştiği için ayrıca eklenmeli)
_SABIT_TATILLER = {(1, 1), (4, 23), (5, 1), (5, 19), (7, 15), (8, 30), (10, 29)}
IZIN_TURLERI = {"yillik", "mazeret"}


def is_gunu_mu(gun: date) -> bool:
    """Hafta sonu ve sabit resmî tatil değilse iş günüdür."""
    return gun.weekday() < 5 and (gun.month, gun.day) not in _SABIT_TATILLER


def is_gunu_say(bas: date, bit: date) -> int:
    """Hafta sonu ve sabit resmî tatiller hariç iş günü sayısı."""
    if bit < bas:
        return 0
    gun, n = bas, 0
    while gun <= bit:
        n += is_gunu_mu(gun)
        gun += timedelta(days=1)
    return n


def _servis_anahtari(x_api_key: str = Header(...)):
    if x_api_key != settings.hris_api_key:
        raise HTTPException(401, "Geçersiz servis anahtarı")


def _calisan(db: Session, sicil: str) -> Calisan:
    c = db.scalar(select(Calisan).where(Calisan.sicil_no == sicil))
    if c is None:
        raise HTTPException(404, "Çalışan bulunamadı")
    return c


@router.get("/calisanlar/{sicil}", dependencies=[Depends(_servis_anahtari)])
def calisan_bilgisi(sicil: str, db: Session = Depends(get_db)):
    c = _calisan(db, sicil)
    return {"sicil_no": c.sicil_no, "ad": c.ad, "soyad": c.soyad, "departman": c.departman,
            "unvan": c.unvan, "ise_giris": c.ise_giris.isoformat()}


@router.get("/calisanlar/{sicil}/izin-bakiyesi", dependencies=[Depends(_servis_anahtari)])
def izin_bakiyesi(sicil: str, yil: int | None = None, db: Session = Depends(get_db)):
    c = _calisan(db, sicil)
    yil = yil or date.today().year
    rows = db.scalars(select(IzinBakiyesi).where(IzinBakiyesi.calisan_id == c.id,
                                                 IzinBakiyesi.yil == yil)).all()
    bekleyen = {}
    for t in db.scalars(select(IzinTalebi).where(IzinTalebi.calisan_id == c.id,
                                                 IzinTalebi.durum == "beklemede")).all():
        bekleyen[t.tur] = bekleyen.get(t.tur, 0) + t.is_gunu
    return {"sicil_no": sicil, "yil": yil, "bakiyeler": [
        {"tur": b.tur, "hak_gun": b.hak_gun, "kullanilan_gun": b.kullanilan_gun,
         "onay_bekleyen_gun": bekleyen.get(b.tur, 0),
         "kalan_gun": b.hak_gun - b.kullanilan_gun - bekleyen.get(b.tur, 0)} for b in rows]}


class TalepGirdi(BaseModel):
    tur: str = Field(..., description="yillik | mazeret")
    baslangic: date
    bitis: date
    aciklama: str | None = None


def _yetkili_mi(karar_veren: Calisan, sahip: Calisan) -> bool:
    """İK tüm şirketi görür; yönetici yalnız `yonetici_id` ile kendisine bağlı ekibini."""
    return karar_veren.rol == "ik" or (karar_veren.rol == "yonetici" and sahip.yonetici_id == karar_veren.id)


def _talep_json(t: IzinTalebi) -> dict:
    return {"talep_id": t.id, "tur": t.tur, "baslangic": t.baslangic.isoformat(),
            "bitis": t.bitis.isoformat(), "is_gunu": t.is_gunu, "durum": t.durum,
            "aciklama": t.aciklama}


@router.post("/calisanlar/{sicil}/izin-talepleri", dependencies=[Depends(_servis_anahtari)])
def talep_olustur(sicil: str, girdi: TalepGirdi, db: Session = Depends(get_db)):
    """Talep TASLAK olarak oluşur; çalışan arayüzden onaylamadan işleme girmez (FR-05)."""
    c = _calisan(db, sicil)
    if girdi.tur not in IZIN_TURLERI:
        raise HTTPException(422, f"Geçersiz izin türü. Geçerli türler: {sorted(IZIN_TURLERI)}")
    if girdi.bitis < girdi.baslangic:
        raise HTTPException(422, "Bitiş tarihi başlangıçtan önce olamaz")
    if girdi.baslangic < date.today():
        raise HTTPException(422, "Geçmiş tarihe izin talebi oluşturulamaz")
    gun = is_gunu_say(girdi.baslangic, girdi.bitis)
    if gun == 0:
        raise HTTPException(422, "Seçilen aralıkta iş günü yok")
    bakiye = izin_bakiyesi(sicil, girdi.baslangic.year, db)
    kalan = next((b["kalan_gun"] for b in bakiye["bakiyeler"] if b["tur"] == girdi.tur), 0)
    if gun > kalan:
        raise HTTPException(422, f"Yetersiz bakiye: talep {gun} iş günü, kalan {kalan} gün")
    cakisma = db.scalar(select(IzinTalebi).where(
        IzinTalebi.calisan_id == c.id, IzinTalebi.durum.in_(["beklemede", "onaylandi"]),
        IzinTalebi.baslangic <= girdi.bitis, IzinTalebi.bitis >= girdi.baslangic))
    if cakisma:
        raise HTTPException(409, f"Bu tarihlerle çakışan bir talep var (#{cakisma.id})")
    t = IzinTalebi(calisan_id=c.id, tur=girdi.tur, baslangic=girdi.baslangic, bitis=girdi.bitis,
                   is_gunu=gun, aciklama=girdi.aciklama, durum="taslak")
    db.add(t)
    db.commit()
    return _talep_json(t)


@router.get("/calisanlar/{sicil}/izin-talepleri", dependencies=[Depends(_servis_anahtari)])
def talepleri_listele(sicil: str, db: Session = Depends(get_db)):
    c = _calisan(db, sicil)
    rows = db.scalars(select(IzinTalebi).where(IzinTalebi.calisan_id == c.id)
                      .order_by(IzinTalebi.olusturma.desc())).all()
    return [_talep_json(t) for t in rows]


@router.post("/izin-talepleri/{talep_id}/gonder", dependencies=[Depends(_servis_anahtari)])
def talebi_gonder(talep_id: int, sicil: str, db: Session = Depends(get_db)):
    c = _calisan(db, sicil)
    t = db.get(IzinTalebi, talep_id)
    if t is None or t.calisan_id != c.id:
        raise HTTPException(404, "Talep bulunamadı")
    if t.durum != "taslak":
        raise HTTPException(409, "Yalnızca taslak talepler gönderilebilir")
    t.durum = "beklemede"
    db.commit()
    return _talep_json(t)


class KararGirdi(BaseModel):
    karar: str = Field(..., pattern="^(onaylandi|reddedildi)$")
    karar_veren_sicil: str


@router.post("/izin-talepleri/{talep_id}/karar", dependencies=[Depends(_servis_anahtari)])
def talep_karar(talep_id: int, girdi: KararGirdi, db: Session = Depends(get_db)):
    t = db.get(IzinTalebi, talep_id)
    if t is None:
        raise HTTPException(404, "Talep bulunamadı")
    karar_veren = _calisan(db, girdi.karar_veren_sicil)
    if t.calisan_id == karar_veren.id:  # görev ayrılığı: talep sahibi karar veremez
        raise HTTPException(403, "Kendi izin talebinizi karara bağlayamazsınız")
    if not _yetkili_mi(karar_veren, t.calisan):
        raise HTTPException(403, "Bu talep sizin ekibinize ait değil")
    if t.durum != "beklemede":
        raise HTTPException(409, "Yalnızca bekleyen talepler karara bağlanabilir")
    t.durum = girdi.karar
    t.karar_veren_id = karar_veren.id
    t.karar_zamani = datetime.now()
    if girdi.karar == "onaylandi":
        b = db.scalar(select(IzinBakiyesi).where(IzinBakiyesi.calisan_id == t.calisan_id,
                                                 IzinBakiyesi.yil == t.baslangic.year,
                                                 IzinBakiyesi.tur == t.tur))
        if b:
            b.kullanilan_gun += t.is_gunu
    db.commit()
    return _talep_json(t)


@router.get("/izin-talepleri", dependencies=[Depends(_servis_anahtari)])
def bekleyen_talepler(goren_sicil: str, durum: str = "beklemede", db: Session = Depends(get_db)):
    """`goren_sicil` zorunludur: liste her zaman isteği yapanın yetki kapsamıyla sınırlanır."""
    goren = _calisan(db, goren_sicil)
    if goren.rol not in ("ik", "yonetici"):
        raise HTTPException(403, "Bu listeyi görme yetkiniz yok")
    rows = [t for t in db.scalars(select(IzinTalebi).where(IzinTalebi.durum == durum)).all()
            if _yetkili_mi(goren, t.calisan)]
    return [{**_talep_json(t), "sicil_no": t.calisan.sicil_no,
             "ad_soyad": f"{t.calisan.ad} {t.calisan.soyad}"} for t in rows]
