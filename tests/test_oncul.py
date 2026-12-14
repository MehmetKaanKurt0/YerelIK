"""I4 – sorudaki dokümanda olmayan sayı onaylanmaz; kaynakta olmayan form adı kullanıcıya ulaşmaz."""
import pytest

from app.dogrulayici import dogrula, oncul_onayi, supheli_oncul, uydurma_form
from app.llm import LLMYanit
from app.main import app
from tests.conftest import senaryo_kur

DEPO = {"kaynak": "IK-POL-09 Madde 2", "baslik": "Ekipman", "skor": 0.8,
        "metin": "Zimmetli ekipman ayrılıştan itibaren 7 gün içinde iade edilir. Kayıp ekipman bedelinin %50'si "
                 "çalışandan tahsil edilir. İade için Zimmet Teslim Formu doldurulur."}


@pytest.mark.parametrize("soru,beklenen", [
    ("Ekipmanı 30 gün içinde iade edebiliyoruz, doğru mu?", {"30"}),
    ("Kayıp ekipmanın %100'ü mü kesiliyor?", {"%100"}),
    ("Ekipman iadesi otuz gün mü?", {"30"}),
    ("Ekipman 7 gün içinde mi iade edilir?", set()),
    ("12 yıldır çalışıyorum, ekipmanı ne zaman iade ederim?", set()),
    ("3 yıllık çalışanım, zimmet kuralı nedir?", set()),
    ("29 yaşındayım, zimmet alabilir miyim?", set()),
    ("18 Mart'ta ayrılıyorum, ekipmanı ne zaman veririm?", set()),
    ("Geçen ay 4 gün raporluydum, ekipman süresi uzar mı?", set()),
])
def test_supheli_oncul_sayilari(soru, beklenen):
    assert supheli_oncul(soru, [DEPO]) == beklenen


@pytest.mark.parametrize("cevap,onay", [
    ("Evet, ekipmanı 30 gün içinde iade edebilirsiniz.", True),
    ("Doğru. Süre 7 gündür.", True),
    ("**Evet**, öyle.", True),
    ("Ekipman iadesi için 30 gün süreniz var.", True),
    ("Hayır, süre 30 gün değil; 7 gündür.", False),
    ("30 gün bilgisi yanlış. Ekipman 7 gün içinde iade edilir.", False),
    ("Ekipman 7 gün içinde iade edilir.", False),
    ("Dokümanda otuz günlük bir süre yok; süre 7 gündür.", False),
])
def test_oncul_onayi(cevap, onay):
    assert oncul_onayi(cevap, {"30"}) is onay


def test_supheli_sayi_yoksa_evet_serbest():
    assert oncul_onayi("Evet, 7 gün içinde iade edilir.", set()) is False


@pytest.mark.parametrize("cevap,uydurma", [
    ("İade için Zimmet Teslim Formu doldurulur.", False),
    ("Zimmet teslim formu doldurmanız yeterli.", False),
    ("Bir form doldurmanız gerekir.", False),
    ("Bu formu yöneticinize verin.", False),
    ("Lütfen İK-09-İADE-BAŞVURU formunu doldurun.", True),
    ("Ekipman İade Formu'nu İK'ya iletin.", True),
    ('"Cihaz Devir" formu gereklidir.', True),
])
def test_uydurma_form_adi(cevap, uydurma):
    assert uydurma_form(cevap, [DEPO], [], "Ekipmanı nasıl iade ederim?") is uydurma


def test_dogrula_iki_yeni_hata_turunu_bildirir():
    soru = "Ekipman iadesi 30 gün mü?"
    hatalar = dogrula("Evet, 30 gün (IK-POL-09 Madde 2). Ekipman İade Formu gerekir.", [DEPO], [], soru,
                      kaynak_zorunlu=True)
    assert {"yanlis_oncul", "uydurma_belge"} <= set(hatalar)


def test_modele_uyari_gider_ve_onaylayan_cevap_gosterilmez(istemci, elif_):
    class Arama:
        async def ara(self, sorgu, k=4):
            return [DEPO]

    app.state.asistan.arama = Arama()
    app.state.asistan.dogrulayici = True
    onay = LLMYanit(icerik="Evet, 30 gün içinde iade edebilirsiniz. (IK-POL-09 Madde 2)")
    llm = senaryo_kur([onay, onay])
    r = istemci.post("/sohbet", json={"mesaj": "Ekipmanı 30 gün içinde iade ediyoruz, değil mi?"},
                     headers=elif_).json()
    sistem = llm.gorulen[0][0]["content"]
    assert "30 değeri dokümanlarda geçmiyor" in sistem and "onaylama" in sistem
    assert "Evet" not in r["cevap"] and "7 gün içinde" in r["cevap"]  # madde metnine geri dönüş
    assert len(llm.gorulen) == 2
