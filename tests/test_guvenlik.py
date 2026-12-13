"""Güvenlik düzeltmelerinin regresyon testleri (GENEL_RAPOR §4)."""
from datetime import date, timedelta

from app.db import Calisan, IzinTalebi, SessionLocal
from tests.conftest import giris_yap


def _gelecek_pazartesi():
    bugun = date.today()
    return bugun + timedelta(days=(7 - bugun.weekday()) or 7)


def _bekleyen_talep(sicil: str) -> int:
    """Verilen çalışan adına 'beklemede' durumunda bir izin talebi oluşturur."""
    bas = _gelecek_pazartesi()
    with SessionLocal() as db:
        c = db.query(Calisan).filter_by(sicil_no=sicil).one()
        t = IzinTalebi(calisan_id=c.id, tur="yillik", baslangic=bas, bitis=bas, is_gunu=1, durum="beklemede")
        db.add(t)
        db.commit()
        return t.id


def _durum(talep_id: int) -> str:
    with SessionLocal() as db:
        return db.get(IzinTalebi, talep_id).durum


def _karar(istemci, baslik, talep_id, karar="onaylandi"):
    return istemci.post(f"/ik/izin-talepleri/{talep_id}/karar", json={"karar": karar}, headers=baslik)


# ---------------- #1 görev ayrılığı ----------------
def test_yonetici_kendi_talebini_onaylayamaz(istemci):
    mert = giris_yap(istemci, "mert.kaya@ornek.com.tr")
    tid = _bekleyen_talep("1002")
    assert _karar(istemci, mert, tid).status_code == 403
    assert _durum(tid) == "beklemede"


def test_ik_kendi_talebini_karara_baglayamaz(istemci, ayse_ik):
    tid = _bekleyen_talep("1001")
    for karar in ("onaylandi", "reddedildi"):
        assert _karar(istemci, ayse_ik, tid, karar).status_code == 403
    assert _durum(tid) == "beklemede"


def test_yoneticinin_talebini_ik_onaylar(istemci, ayse_ik):
    tid = _bekleyen_talep("1002")
    assert _karar(istemci, ayse_ik, tid).status_code == 200
    assert _durum(tid) == "onaylandi"


def test_ik_talebini_baska_ik_uzmani_onaylar(istemci):
    """Demo veride ikinci İK uzmanı yoktur; test için Zeynep'e İK rolü verilir."""
    with SessionLocal() as db:
        db.query(Calisan).filter_by(sicil_no="1005").one().rol = "ik"
        db.commit()
    zeynep = giris_yap(istemci, "zeynep.arslan@ornek.com.tr")
    tid = _bekleyen_talep("1001")
    assert _karar(istemci, zeynep, tid).status_code == 200
