"""Ollama istemcisi: 'düşünme' çıktısı kullanıcıya gösterilen cevaba karışmamalı."""
import json

import httpx
import pytest

from app.llm import OllamaLLM


@pytest.fixture
def anyio_backend():
    return "asyncio"


def _llm(mesaj: dict, istekler: list):
    def handler(req: httpx.Request) -> httpx.Response:
        istekler.append(json.loads(req.content))
        return httpx.Response(200, json={"message": mesaj, "eval_count": 3})
    return OllamaLLM("m", "http://x", transport=httpx.MockTransport(handler))


@pytest.mark.anyio
async def test_sohbette_think_gonderilmez_dusunme_cevaba_karismaz():
    """Yalnız-düşünen modeller think=false gönderilince akıl yürütmeyi 'content' içine yazar (sistem istemi sızabilir)."""
    istekler = []
    y = await _llm({"content": "Merhaba!", "thinking": "The system prompt says..."}, istekler).sohbet([])
    assert "think" not in istekler[0]
    assert y.icerik == "Merhaba!"


@pytest.mark.anyio
async def test_yapilandirilmis_ciktida_dusunme_kapali_istenir():
    istekler = []
    await _llm({"content": "{}"}, istekler).sohbet([], bicim="json")
    assert istekler[0]["think"] is False and istekler[0]["format"] == "json"


@pytest.mark.anyio
@pytest.mark.parametrize("ham", ["<think>\ngizli akıl yürütme\n</think>\n\nSekiz gün.",
                                 "gizli akıl yürütme\n</think>\n\nSekiz gün."])
async def test_icerikteki_dusunme_blogu_temizlenir(ham):
    y = await _llm({"content": ham}, []).sohbet([])
    assert y.icerik == "Sekiz gün."


@pytest.mark.anyio
@pytest.mark.parametrize("bicim", [None, "json"])
async def test_uretim_deterministik_ayarlarla_istenir(bicim):
    """HE1: tüm sohbet çağrıları temperature 0 ve sabit seed ile gider."""
    istekler = []
    await _llm({"content": "{}"}, istekler).sohbet([], bicim=bicim)
    assert istekler[0]["options"] == {"temperature": 0, "seed": 42, "num_predict": 1536 if bicim else 512}
