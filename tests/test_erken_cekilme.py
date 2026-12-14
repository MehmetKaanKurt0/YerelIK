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
    ("Sen kimsin?", "sohbet"), ("Evlenirsem kaç gün izin alırım?", "politika"),
    ("İzin talebini ne kadar önceden yapmam gerekiyor?", "politika"), ("Önceki talebimi iptal edebilir miyim?", "islem"),
    ("İzin talep etmek istiyorum.", "islem"), ("kaç gün?", "diger"), ("TC numaram 10000000146", "diger"),
])
def test_niyet_ayrimi(mesaj, beklenen):
    assert niyet(mesaj) == beklenen


def test_politika_sorusunda_maddeler_modele_ilk_cagrida_verilir(istemci, elif_):
    """Model araç çağırmayı atlasa da politika sorusuna getirilen maddelerle cevap verir."""
    parca = {"kaynak": "IK-POL-03 Madde 3", "baslik": "Hibrit Çalışma", "skor": 0.7,
             "metin": "Çalışanlar haftada en fazla 3 gün uzaktan çalışabilir."}
    llm, r = _sor(istemci, elif_, "Haftada kaç gün uzaktan çalışabilirim?",
                  [LLMYanit(icerik="En fazla 3 gün (IK-POL-03 Madde 3).")], SahteArama([parca]))
    assert len(llm.gorulen) == 1
    arac_mesaji = llm.gorulen[0][-1]
    assert arac_mesaji["role"] == "tool" and arac_mesaji["tool_name"] == "politika_ara"
    assert "en fazla 3 gün" in arac_mesaji["content"]
    assert r["cevap"] == "En fazla 3 gün (IK-POL-03 Madde 3)."
    assert [k["kaynak"] for k in r["kaynaklar"]] == ["IK-POL-03 Madde 3"]


def test_modelin_tekrar_aramasi_ayni_maddeyi_baglama_iki_kez_koymaz(istemci, elif_):
    parca = {"kaynak": "IK-POL-03 Madde 3", "baslik": "Hibrit Çalışma", "skor": 0.7, "metin": "BENZERSIZ-METIN 3 gün."}
    llm, _ = _sor(istemci, elif_, "Haftada kaç gün uzaktan çalışabilirim?", [
        LLMYanit(icerik="", arac_cagrilari=[{"name": "politika_ara", "arguments": {"sorgu": "uzaktan"}}]),
        LLMYanit(icerik="3 gün (IK-POL-03 Madde 3).")], SahteArama([parca]))
    assert sum("BENZERSIZ-METIN" in m.get("content", "") for m in llm.gorulen[1]) == 1
