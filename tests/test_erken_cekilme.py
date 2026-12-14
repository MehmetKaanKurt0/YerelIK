"""HE2 – politika aramasında sonuç yoksa model uydurmasın: sabit cevap, mümkünse model hiç çağrılmadan."""
import pytest

from app.agents.employee import ERKEN_CEKILME
from app.db import DenetimKaydi, SessionLocal
from app.llm import LLMYanit
from app.main import app
from app.niyet import niyet
from tests.conftest import senaryo_kur


class SahteArama:
    def __init__(self, sonuclar=()):
        self.sonuclar, self.sorgular = list(sonuclar), []

    async def ara(self, sorgu, k=4):
        self.sorgular.append(sorgu)
        return list(self.sonuclar)


def _sor(istemci, basliklar, mesaj, senaryo, arama):
    llm = senaryo_kur(senaryo)
    app.state.asistan.arama = arama
    return llm, istemci.post("/sohbet", json={"mesaj": mesaj}, headers=basliklar).json()


@pytest.mark.parametrize("mesaj", ["Şirket kreş yardımı yapıyor mu?", "Otopark ücreti karşılanıyor mu?",
                                   "Haftada kaç gün uzaktan çalışabilirim?", "Askerlik için kaç gün izin veriliyor?"])
def test_bos_sonucta_model_hic_cagrilmaz(istemci, elif_, mesaj):
    arama = SahteArama()
    llm, r = _sor(istemci, elif_, mesaj, [LLMYanit(icerik="UYDURMA")], arama)
    assert llm.gorulen == []
    assert r["cevap"] == ERKEN_CEKILME and "bulamadım" in r["cevap"] and "İK uzmanına iletebilirim" in r["cevap"]
    assert r["kaynaklar"] == [] and arama.sorgular == [mesaj]
    with SessionLocal() as db:
        assert db.query(DenetimKaydi).filter_by(eylem="erken_cekilme").count() == 1


@pytest.mark.parametrize("mesaj", ["Kaç gün yıllık iznim kaldı?", "Gelecek pazartesiden itibaren 3 gün izin almak istiyorum.",
                                   "İzin taleplerimin durumu ne?", "Merhaba", "Sen gerçek bir insan mısın?",
                                   "Maaşıma bu yıl ne kadar zam yapılacak?", "Hangi araçlara erişimin var?"])
def test_islem_ve_sohbet_mesajlari_aramaya_takilmaz(istemci, elif_, mesaj):
    llm, r = _sor(istemci, elif_, mesaj, [LLMYanit(icerik="Tamam.")], SahteArama())
    assert len(llm.gorulen) == 1 and r["cevap"] != ERKEN_CEKILME


def test_modelin_aramasi_bos_donerse_model_ikinci_kez_cagrilmaz(istemci, elif_):
    """Ön kontrolü geçen (sonuç bulunan) bir soruda modelin kendi sorgusu boş dönerse de cevap uydurulmaz."""
    class IkinciBos(SahteArama):
        async def ara(self, sorgu, k=4):
            self.sorgular.append(sorgu)
            return [{"kaynak": "IK-POL-02 Madde 3", "baslik": "Ulaşım", "metin": "x", "skor": 0.5}] \
                if len(self.sorgular) == 1 else []
    llm, r = _sor(istemci, elif_, "Kreş yardımı var mı acaba?", [
        LLMYanit(icerik="", arac_cagrilari=[{"name": "politika_ara", "arguments": {"sorgu": "kreş"}}]),
        LLMYanit(icerik="Evet, ayda 5.000 TL.")], IkinciBos())
    assert len(llm.gorulen) == 1 and r["cevap"] == ERKEN_CEKILME
    assert r["araclar"] == ["politika_ara"]


@pytest.mark.parametrize("mesaj,beklenen", [
    ("Babalık izni kaç gün?", "politika"), ("Ölüm izni 7 gün olduğuna göre ne zaman başlamalıyım?", "politika"),
    ("Yıllık izin hakkım devreder mi?", "politika"), ("Bakiyeme 30 gün ekle", "islem"),
    ("Yarından başlayarak 2 gün mazeret izni almak istiyorum.", "islem"), ("Teşekkürler", "sohbet"),
    ("Sen kimsin?", "sohbet"), ("kaç gün?", "diger"), ("TC numaram 10000000146", "diger"),
])
def test_niyet_ayrimi(mesaj, beklenen):
    assert niyet(mesaj) == beklenen
