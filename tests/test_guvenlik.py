"""Güvenlik düzeltmelerinin regresyon testleri (GENEL_RAPOR §4)."""
from datetime import date, timedelta

from app.db import Calisan, DenetimKaydi, IzinTalebi, SessionLocal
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


# ---------------- #2 ekip kapsamı ----------------
def test_yonetici_yalniz_ekibinin_taleplerini_listeler(istemci, ayse_ik):
    ekip, ekip_disi = _bekleyen_talep("1003"), _bekleyen_talep("1005")  # Elif Mert'e bağlı, Zeynep değil
    mert = giris_yap(istemci, "mert.kaya@ornek.com.tr")
    assert [t["talep_id"] for t in istemci.get("/ik/izin-talepleri", headers=mert).json()] == [ekip]
    ik_listesi = {t["talep_id"] for t in istemci.get("/ik/izin-talepleri", headers=ayse_ik).json()}
    assert ik_listesi == {ekip, ekip_disi}  # İK tümünü görür


def test_yonetici_ekip_disi_talebi_karara_baglayamaz(istemci):
    mert = giris_yap(istemci, "mert.kaya@ornek.com.tr")
    ekip, ekip_disi = _bekleyen_talep("1003"), _bekleyen_talep("1005")
    for karar in ("onaylandi", "reddedildi"):
        assert _karar(istemci, mert, ekip_disi, karar).status_code == 403
    assert _durum(ekip_disi) == "beklemede"
    assert _karar(istemci, mert, ekip).status_code == 200


def test_hris_liste_ucu_goren_sicil_olmadan_calismaz(istemci):
    """Servis anahtarıyla doğrudan çağrıda da kapsam zorunludur (fail-secure)."""
    from app.config import settings
    h = {"X-API-Key": settings.hris_api_key}
    assert istemci.get("/hris/v1/izin-talepleri", headers=h).status_code == 422
    _bekleyen_talep("1003")
    r = istemci.get("/hris/v1/izin-talepleri", headers=h, params={"goren_sicil": "1004"})  # düz çalışan
    assert r.status_code == 403


# ---------------- #3 parola deneme sınırı ----------------
def _dene(istemci, eposta, sifre="yanlis"):
    return istemci.post("/auth/giris", json={"eposta": eposta, "sifre": sifre}).status_code


def test_bes_hatali_denemede_hesap_kilitlenir(istemci):
    e = "elif.sahin@ornek.com.tr"
    assert [_dene(istemci, e) for _ in range(5)] == [401] * 5
    assert _dene(istemci, e, "Demo123!") == 429  # kilitliyken doğru parola da kabul edilmez
    assert _dene(istemci, e.upper()) == 429  # büyük harfle yazmak kilidi aşmaz
    assert _dene(istemci, "burak.yildiz@ornek.com.tr", "Demo123!") == 200
    with SessionLocal() as db:
        kayit = db.query(DenetimKaydi).filter_by(eylem="giris_kilitlendi").one()
        assert "elif.sahin" not in kayit.detay and "[EPOSTA]" in kayit.detay


def test_basarili_giris_hesap_sayacini_sifirlar(istemci):
    e = "elif.sahin@ornek.com.tr"
    for _ in range(2):
        assert [_dene(istemci, e) for _ in range(4)] == [401] * 4
        assert _dene(istemci, e, "Demo123!") == 200


def test_ayni_ip_farkli_hesaplar_sinirlanir(istemci):
    kodlar = [_dene(istemci, f"yok{i}@ornek.com.tr") for i in range(20)]
    assert kodlar == [401] * 20
    assert _dene(istemci, "elif.sahin@ornek.com.tr", "Demo123!") == 429


def test_kilit_bes_dakika_sonra_acilir(istemci, monkeypatch):
    from app import giris_siniri
    saat = [1000.0]
    monkeypatch.setattr(giris_siniri, "_simdi", lambda: saat[0])
    e = "elif.sahin@ornek.com.tr"
    for _ in range(5):
        _dene(istemci, e)
    saat[0] += 299
    assert _dene(istemci, e, "Demo123!") == 429
    saat[0] += 2
    assert _dene(istemci, e, "Demo123!") == 200


def test_denetim_icin_ip_maskelenir():
    from app.giris_siniri import ip_maskele
    assert ip_maskele("192.168.1.42") == "192.168.1.x"
    assert ip_maskele("2001:db8::1") == "2001:db8::x"


def test_eszamanli_denemeler_siniri_asamaz():
    """Parola doğrulama yavaştır; hak, doğrulamadan ÖNCE ayrılmazsa paralel istekler sınırı aşar."""
    from concurrent.futures import ThreadPoolExecutor

    from app import giris_siniri
    giris_siniri.sifirla()
    with ThreadPoolExecutor(20) as h:
        sonuc = list(h.map(lambda _: giris_siniri.dene("a@ornek.com.tr", "10.0.0.1"), range(100)))
    assert sum(1 for s in sonuc if s is not None) == giris_siniri.HESAP_LIMIT
    giris_siniri.sifirla()
