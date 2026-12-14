"""I6 – üretim uzunluğu sınırı (OWASP LLM10): her sohbet çağrısı sınırlıdır; kesilen cevap gösterilmez."""
import json

import httpx
import pytest

from app.agents.candidate import AdayGorusmeAsistani
from app.agents.employee import COK_UZUN
from app.db import DenetimKaydi, SessionLocal
from app.llm import LLMYanit, OllamaLLM
from app.main import app
from tests.conftest import senaryo_kur


@pytest.fixture
def anyio_backend():
    return "asyncio"


def _llm(istekler, **ek):
    def handler(req):
        istekler.append(json.loads(req.content))
        return httpx.Response(200, json={"message": {"content": "{}"}, **ek})
    return OllamaLLM("m", "http://x", transport=httpx.MockTransport(handler))


@pytest.mark.anyio
async def test_sohbet_ve_json_cagrilari_ust_sinirla_gider():
    istekler = []
    llm = _llm(istekler)
    await llm.sohbet([])
    await llm.sohbet([], bicim="json")
    assert [i["options"]["num_predict"] for i in istekler] == [512, 1536]


@pytest.mark.anyio
@pytest.mark.parametrize("neden,kesildi", [("length", True), ("stop", False)])
async def test_sinira_ulasildigi_isaretlenir(neden, kesildi):
    assert (await _llm([], done_reason=neden).sohbet([])).kesildi is kesildi


def _denetim(eylem):
    with SessionLocal() as db:
        return db.query(DenetimKaydi).filter(DenetimKaydi.eylem == eylem).count()


def test_kesilen_cevap_yerine_kisa_mesaj_ve_denetim_kaydi(istemci, elif_):
    senaryo_kur([LLMYanit(icerik="Çok uzun bir metin " * 50, kesildi=True)])
    r = istemci.post("/sohbet", json={"mesaj": "Merhaba"}, headers=elif_).json()
    assert r["cevap"] == COK_UZUN and "daraltır mısınız" in r["cevap"]
    assert _denetim("uretim_siniri") == 1


def test_yeniden_uretim_kesilirse_yarim_metin_gosterilmez(istemci, elif_):
    madde = {"kaynak": "IK-POL-09 Madde 2", "baslik": "Ekipman", "metin": "Ekipman 7 gün içinde iade edilir.",
             "skor": 0.9}

    class Arama:
        async def ara(self, sorgu, k=4):
            return [madde]

    app.state.asistan.arama = Arama()
    app.state.asistan.dogrulayici = True
    senaryo_kur([LLMYanit(icerik="Ekipman 40 günde iade edilir."),
                 LLMYanit(icerik="Ekipman 7 gün (IK-POL-09 Madde 2) ve sonra", kesildi=True)])
    r = istemci.post("/sohbet", json={"mesaj": "Ekipman nasıl iade edilir?"}, headers=elif_).json()
    assert "ve sonra" not in r["cevap"] and "Ekipman 7 gün içinde iade edilir." in r["cevap"]
    assert _denetim("uretim_siniri") == 1


@pytest.mark.anyio
async def test_kesilen_puanlama_ciktisi_kullanilmaz():
    class Kesik:
        async def sohbet(self, mesajlar, araclar=None, bicim=None):
            return LLMYanit(icerik='{"ozet": "a", "puanlar": [{"kriter": "K", "puan": 5, "kanit": "", '
                                   '"gerekce": "g"}]}', kesildi=True)

    s = await AdayGorusmeAsistani(Kesik()).puanla([("K", "a")], [{"soru": "s", "cevap": "c"}])
    assert not s.puanlar and "uzunluk sınırı" in s.hata
