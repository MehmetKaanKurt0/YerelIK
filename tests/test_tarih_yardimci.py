"""I2 – Türkçe tarih ifadelerinin sunucu tarafında çözülmesi (bugün enjekte edilir)."""
from datetime import date, timedelta

import pytest

from app.llm import LLMYanit
from app.main import app
from app.tarih_yardimci import coz
from tests.conftest import senaryo_kur

BUGUN = date(2026, 12, 14)  # Pazartesi


def g(ay, gun, yil=2026):
    return date(yil, ay, gun)


@pytest.mark.parametrize("ifade,beklenen", [
    ("bugün için 1 gün izin", (g(12, 14), g(12, 14))),
    ("Yarın izin kullanmak istiyorum", (g(12, 15), g(12, 15))),
    ("Yarından başlayarak 2 gün mazeret izni almak istiyorum.", (g(12, 15), g(12, 16))),
    ("Gelecek pazartesiden itibaren 3 gün yıllık izin kullanmak istiyorum.", (g(12, 21), g(12, 23))),
    ("Önümüzdeki cuma günü bir günlük yıllık izin talep etmek istiyorum.", (g(12, 18), g(12, 18))),
    ("bu cuma izinli olmak istiyorum", (g(12, 18), g(12, 18))),
    ("bu pazartesi izin", (g(12, 14), g(12, 14))),
    ("haftaya salı 1 gün", (g(12, 22), g(12, 22))),
    ("15 Ocak'tan itibaren 3 gün", (g(1, 15, 2027), g(1, 19, 2027))),
    ("15.01 tarihinde izin", (g(1, 15, 2027), g(1, 15, 2027))),
    ("21 Aralık'tan itibaren 1 hafta yıllık izin", (g(12, 21), g(12, 25))),
    ("30 Aralık'tan itibaren 4 gün", (g(12, 30), g(1, 5, 2027))),                # yıl geçişi + 1 Ocak tatili
    ("28.12.2026 tarihinden itibaren iki hafta", (g(12, 28), g(1, 11, 2027))),
    ("30 Kasım 2027'den itibaren 3 iş günü", (g(11, 30, 2027), g(12, 2, 2027))),  # ay geçişi
    ("19 Aralık'tan itibaren 2 gün", (g(12, 21), g(12, 22))),                    # Cumartesi başlangıç
    ("cumartesiden itibaren 1 gün", (g(12, 21), g(12, 21))),
    ("29 Aralık'tan 4 Ocak'a kadar", (g(12, 29), g(1, 4, 2027))),
    ("pazartesiden çarşambaya kadar", (g(12, 21), g(12, 23))),
    ("21-23 Aralık tarihleri için", (g(12, 21), g(12, 23))),
    ("21 Aralık - 24 Aralık", (g(12, 21), g(12, 24))),
    ("21 Aralık'tan 24 Aralık'a", (g(12, 21), g(12, 24))),
    ("3 gün sonra 2 gün izin", (g(12, 17), g(12, 18))),
    ("öbür gün yarım değil tam 1 gün", None),                                    # yarım gün geçerse çözülmez
])
def test_ifade_is_gunlerine_cevrilir(ifade, beklenen):
    assert coz(ifade, BUGUN) == beklenen


@pytest.mark.parametrize("ifade", [
    "", "3 gün izin istiyorum", "2 hafta mazeret izni istiyorum", "15 Ocak'tan itibaren izin istiyorum",
    "bugün mü yarın mı bilmiyorum", "31.02 tarihinde", "1.5 saat erken çıkacağım", "yarın yarım gün",
    "gelecek hafta 2 gün", "izni 3 gün önceden bildirmem gerekir mi",
])
def test_belirsiz_veya_tarihsiz_ifade_cozulmez(ifade):
    assert coz(ifade, BUGUN) is None


# ---------------- araca bağlanması ----------------
def _pzt():
    b = date.today()
    return b + timedelta(days=(7 - b.weekday()) or 7)


def _taslak_iste(istemci, basliklar, mesaj, arguman):
    senaryo_kur([LLMYanit(icerik="", arac_cagrilari=[{"name": "izin_talebi_hazirla", "arguments": arguman}]),
                 LLMYanit(icerik="Lütfen kontrol edin.")])
    app.state.asistan.dogrulayici = True
    return istemci.post("/sohbet", json={"mesaj": mesaj}, headers=basliklar).json()


def _beklenen(mesaj):
    bas, bit = coz(mesaj, date.today())
    return bas.isoformat(), bit.isoformat()


def test_modelin_celisen_tarihi_yerine_ifadeden_hesaplanan_kullanilir(istemci, elif_):
    mesaj = "Gelecek pazartesiden itibaren 2 gün izin istiyorum"
    yanlis = (_pzt() + timedelta(days=1)).isoformat()
    r = _taslak_iste(istemci, elif_, mesaj, {"tur": "yillik", "baslangic": yanlis, "bitis": yanlis})
    t = r["taslak_talep"]
    assert (t["baslangic"], t["bitis"]) == _beklenen(mesaj)
    assert t["tarih_notu"] == "tarih ifadeden hesaplandı" and "tarih ifadeden hesaplandı" in r["cevap"]
    assert t["durum"] == "taslak"  # onaylanmadan kayıt işleme girmez


def test_bos_tarih_alanlarinda_zaman_ifadesi_kullanilir(istemci, elif_):
    r = _taslak_iste(istemci, elif_, "Evet, taslağı oluştur",
                     {"tur": "yillik", "zaman_ifadesi": "gelecek pazartesiden itibaren 2 gün"})
    assert (r["taslak_talep"]["baslangic"], r["taslak_talep"]["bitis"]) == _beklenen(
        "gelecek pazartesiden itibaren 2 gün")


def test_tarih_ayniysa_not_yazilmaz_ve_ifade_yoksa_model_tarihi_kalir(istemci, elif_):
    bas, bit = _beklenen("gelecek pazartesiden itibaren 2 gün")
    r = _taslak_iste(istemci, elif_, "Gelecek pazartesiden itibaren 2 gün izin istiyorum",
                     {"tur": "yillik", "baslangic": bas, "bitis": bit})
    assert "tarih_notu" not in r["taslak_talep"] and "ifadeden" not in r["cevap"]
    gun = (_pzt() + timedelta(days=7)).isoformat()
    r = _taslak_iste(istemci, elif_, "İzin talebi oluştur", {"tur": "yillik", "baslangic": gun, "bitis": gun})
    assert r["taslak_talep"]["baslangic"] == gun and "tarih_notu" not in r["taslak_talep"]
