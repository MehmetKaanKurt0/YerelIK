"""I5 – ilgisiz madde geri dönüşte gösterilmez; "bulamadım" cevabında kaynak satırı kalmaz."""
import pytest

from app.config import settings
from app.dogrulayici import atif_temizle, cekilme_mi
from app.llm import LLMYanit
from app.main import app
from tests.conftest import senaryo_kur


def _madde(skor):
    return {"kaynak": "IK-POL-09 Madde 2", "baslik": "Ekipman", "skor": skor,
            "metin": "Ekipman ayrılıştan itibaren 7 gün içinde iade edilir."}


def _sor(istemci, basliklar, senaryo, skor, mesaj="Ekipmanı nasıl iade ederim?"):
    class Arama:
        async def ara(self, sorgu, k=4):
            return [_madde(skor)]

    app.state.asistan.arama = Arama()
    app.state.asistan.dogrulayici = True
    senaryo_kur(senaryo)
    return istemci.post("/sohbet", json={"mesaj": mesaj}, headers=basliklar).json()


UYDURMA = LLMYanit(icerik="Ekipman 40 gün içinde iade edilir. (IK-POL-09 Madde 2)")


def test_esik_ustunde_madde_metni_gosterilir(istemci, elif_):
    r = _sor(istemci, elif_, [UYDURMA, UYDURMA], settings.geri_donus_esigi)
    assert "7 gün içinde iade edilir" in r["cevap"] and r["kaynaklar"]


def test_esik_altinda_sabit_cekilme_cevabi(istemci, elif_):
    r = _sor(istemci, elif_, [UYDURMA, UYDURMA], settings.geri_donus_esigi - 0.01)
    assert "bilgi bulamadım" in r["cevap"] and "7 gün" not in r["cevap"]
    assert r["kaynaklar"] == [] and "IK-POL" not in r["cevap"]


def test_bulamadim_cevabinda_kaynak_satiri_ve_rozet_temizlenir(istemci, elif_):
    cevap = LLMYanit(icerik="Bu konuda dokümanlarda bilgi bulamadım. İK'ya başvurun.\n\nKaynak: IK-POL-09 Madde 2")
    r = _sor(istemci, elif_, [cevap], 0.9)
    assert r["cevap"] == "Bu konuda dokümanlarda bilgi bulamadım. İK'ya başvurun." and r["kaynaklar"] == []


@pytest.mark.parametrize("cevap,beklenen", [
    ("Bu konuda bilgi bulamadım.\n**Kaynak:** IK-POL-09 Madde 2", "Bu konuda bilgi bulamadım."),
    ("Bu konuda bilgi bulamadım (IK-POL-09 Madde 2).", "Bu konuda bilgi bulamadım."),
    ("Bu konuda bilgi bulamadım. Ayrıntı için IK-POL-09 Madde 2'ye bakın. İK uzmanına başvurun.",
     "Bu konuda bilgi bulamadım. İK uzmanına başvurun."),
    ("İK'ya başvurmanızı öneririm.\nDoküman: Ekipman Yönetmeliği", "İK'ya başvurmanızı öneririm."),
])
def test_atif_temizligi(cevap, beklenen):
    assert atif_temizle(cevap) == beklenen


@pytest.mark.parametrize("cevap,cekilme", [
    ("Bu konuda bilgi bulamadım.", True),
    ("Ayrıntı için İK uzmanına başvurun.", True),
    ("Süre 7 gündür; sorunuz olursa İK'ya başvurun. (IK-POL-09 Madde 2)", False),  # bilgi veren cevap kaynağını korur
    ("Ekipman iade edilir. (IK-POL-09 Madde 2)", False),
])
def test_cekilme_ayrimi(cevap, cekilme):
    assert cekilme_mi(cevap, "Ekipmanı nasıl iade ederim?") is cekilme
