"""HE5 – İK'ya gösterilen aday özetindeki sayı ve alıntılar adayın cevaplarında geçmeli; geçmeyen cümle işaretlenir."""
import json

import pytest

from app.agents.candidate import AdayGorusmeAsistani
from app.dogrulayici import DOGRULANAMADI, cumle_isaretle
from app.llm import LLMYanit, SahteLLM

CEVAPLAR = ["Üç yıl boyunca Python ile küçük projeler yaptım.", 'Hatayı "günlük kayıtlarına bakarak" buldum.']


def test_uydurma_yil_ve_sayi_iceren_cumle_isaretlenir():
    ozet = "Aday 5 yıllık deneyime sahip. Hata ayıklamayı biliyor. Ekipte 12 kişiyi yönetmiş."
    sonuc = cumle_isaretle(ozet, CEVAPLAR)
    assert sonuc == (f"Aday 5 yıllık deneyime sahip. {DOGRULANAMADI} Hata ayıklamayı biliyor. "
                     f"Ekipte 12 kişiyi yönetmiş. {DOGRULANAMADI}")


@pytest.mark.parametrize("ozet", ["Aday 3 yıl deneyimli.", "Aday üç yıl Python kullanmış.",
                                  'Aday "günlük kayıtlarına bakarak" hata bulmuş.', "Aday açık anlatıyor."])
def test_cevapta_gecen_sayi_ve_alinti_isaretlenmez(ozet):
    assert cumle_isaretle(ozet, CEVAPLAR) == ozet


def test_uydurma_alinti_isaretlenir():
    assert cumle_isaretle('Aday "takım liderliği yaptım" diyor.', CEVAPLAR).endswith(DOGRULANAMADI)


@pytest.mark.anyio
async def test_puanlama_ozeti_isaretli_doner_cumle_silinmez():
    cikti = {"ozet": "Aday 7 yıl çalışmış. Python biliyor.",
             "puanlar": [{"kriter": "Teknik bilgi", "puan": 3, "kanit": "Python ile", "gerekce": "Temel bilgi."}]}
    ajan = AdayGorusmeAsistani(SahteLLM([LLMYanit(icerik=json.dumps(cikti, ensure_ascii=False))]))
    s = await ajan.puanla([("Teknik bilgi", "a")], [{"soru": "s", "cevap": CEVAPLAR[0]}])
    assert s.ozet == f"Aday 7 yıl çalışmış. {DOGRULANAMADI} Python biliyor."


@pytest.fixture
def anyio_backend():
    return "asyncio"
