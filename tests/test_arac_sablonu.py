"""HE4 – bakiye, hak, iş günü ve taslak tarihleri modelden değil araç çıktısından yazılır."""
from datetime import date, timedelta

from app.llm import LLMYanit
from app.main import app
from tests.conftest import senaryo_kur

BAKIYE = LLMYanit(icerik="", arac_cagrilari=[{"name": "izin_bakiyesi_sorgula", "arguments": {}}])


def _pazartesi():
    b = date.today()
    return b + timedelta(days=(7 - b.weekday()) or 7)


def _talep(bas, gun=3, tur="yillik"):
    return LLMYanit(icerik="", arac_cagrilari=[{"name": "izin_talebi_hazirla", "arguments": {
        "tur": tur, "baslangic": bas.isoformat(), "bitis": (bas + timedelta(days=gun - 1)).isoformat()}}])


def _sor(istemci, basliklar, senaryo, mesaj="Kaç gün iznim kaldı?", dogrulayici=True):
    llm = senaryo_kur(senaryo)
    app.state.asistan.dogrulayici = dogrulayici
    return llm, istemci.post("/sohbet", json={"mesaj": mesaj}, headers=basliklar).json()


def test_model_yanlis_bakiye_yazsa_da_arac_degeri_gorunur(istemci, elif_):
    llm, r = _sor(istemci, elif_, [BAKIYE, LLMYanit(icerik="Kalan izniniz 12 gün. İyi tatiller dilerim.")])
    assert "Kalan yıllık izniniz: 8 gün (hak 14, kullanılan 6, onay bekleyen 0)" in r["cevap"]
    assert "Kalan mazeret izniniz: 3 gün" in r["cevap"]
    assert "12" not in r["cevap"] and "İyi tatiller dilerim." in r["cevap"]  # yalnız uydurma sayılı cümle atılır
    assert len(llm.gorulen) == 2  # veri cevabında yeniden üretim / madde geri dönüşü yok


def test_dogrulayici_kapaliyken_de_sablon_gosterilir(istemci, elif_):
    _, r = _sor(istemci, elif_, [BAKIYE, LLMYanit(icerik="Kalan izniniz 12 gün.")], dogrulayici=False)
    assert "Kalan yıllık izniniz: 8 gün" in r["cevap"] and "Kalan izniniz 12 gün." in r["cevap"]


def test_taslak_tarihleri_ve_is_gunu_arac_ciktisindan(istemci, elif_):
    bas = _pazartesi()
    _, r = _sor(istemci, elif_, [_talep(bas), LLMYanit(icerik="Taslak 37 iş günü olarak hazırlandı. "
                                                             "Lütfen onaylayın.")],
                mesaj="Gelecek pazartesiden itibaren 3 gün izin istiyorum")
    bit = bas + timedelta(days=2)
    assert f"{bas:%d.%m.%Y} – {bit:%d.%m.%Y}, {r['taslak_talep']['is_gunu']:g} iş günü" in r["cevap"]
    assert "37" not in r["cevap"] and "Lütfen onaylayın." in r["cevap"]
    assert "Onayla" in r["cevap"]


def test_taslak_hatasi_arac_iletisiyle_gosterilir(istemci, elif_):
    _, r = _sor(istemci, elif_, [_talep(_pazartesi(), gun=14, tur="mazeret"),
                                 LLMYanit(icerik="Taslağınız hazır, 41 gün.")], mesaj="2 hafta mazeret izni istiyorum")
    assert r["cevap"].startswith("Taslak oluşturulamadı: Yetersiz bakiye")
    assert "41" not in r["cevap"]


def test_talep_listesi_sablonla(istemci, elif_):
    bas = _pazartesi()
    _sor(istemci, elif_, [_talep(bas), LLMYanit(icerik="Hazır.")], mesaj="3 gün izin istiyorum")
    _, r = _sor(istemci, elif_, [LLMYanit(icerik="", arac_cagrilari=[{"name": "izin_taleplerimi_listele",
                                                                     "arguments": {}}]),
                                 LLMYanit(icerik="Toplam 57 talebiniz var.")], mesaj="İzin taleplerimi listele")
    assert f"Yıllık izin, {bas:%d.%m.%Y} – " in r["cevap"] and "taslak" in r["cevap"] and "57 talebiniz" not in r["cevap"]


def test_model_bos_cumle_verirse_yalniz_sablon(istemci, elif_):
    _, r = _sor(istemci, elif_, [BAKIYE, LLMYanit(icerik="")])
    assert r["cevap"].startswith("Kalan yıllık izniniz: 8 gün") and "cevap oluşturamadım" not in r["cevap"]


def test_arac_adimlari_tukense_de_veri_gosterilir(istemci, elif_):
    _, r = _sor(istemci, elif_, [BAKIYE] * 6)
    assert "Kalan yıllık izniniz: 8 gün" in r["cevap"]
