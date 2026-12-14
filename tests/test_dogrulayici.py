"""HE3 – cevap doğrulayıcı: uydurma kaynak, kaynakta olmayan sayı ve alıntı kullanıcıya ulaşmaz."""
import pytest

from app.dogrulayici import atif_yapilan, dogrula, sayilar
from app.llm import LLMYanit
from app.db import DenetimKaydi, SessionLocal
from app.main import app
from tests.conftest import senaryo_kur

M9 = {"kaynak": "IK-POL-01 Madde 9", "baslik": "Kanuni Mazeret İzinleri", "skor": 0.71,
      "metin": "Aşağıdaki durumlarda çalışana ücretli mazeret izni verilir:\na) Evlenme veya evlat edinme: 3 gün,\n"
               "c) Eşinin doğum yapması (babalık izni): 10 gün,\nd) yılda toptan veya bölümler halinde 10 güne kadar."}
M11 = {"kaynak": "IK-POL-01 Madde 11", "baslik": "Süt İzni", "skor": 0.55,
       "metin": "Kadın çalışanlara bir yaşından küçük çocukları için günde toplam bir buçuk saat süt izni verilir."}


def hatalar(cevap, parcalar=(M9,), arac=(), soru="Babalık izni kaç gün?", zorunlu=True, yonlendirdi=False):
    return dogrula(cevap, list(parcalar), list(arac), soru, kaynak_zorunlu=zorunlu, yonlendirdi=yonlendirdi)


def test_dogru_cevap_gecer():
    assert hatalar("Babalık izni 10 gündür.\nKaynak: IK-POL-01 Madde 9") == []


@pytest.mark.parametrize("atif", ["IK-POL-01 Madde 4.2", "IK-POL-01 Madde 12", "IK-POL-02 Madde 9", "Madde 7",
                                  "12. maddeye göre", "IK-POL-07"])
def test_uydurma_veya_getirilmeyen_madde_yakalanir(atif):
    assert "uydurma_kaynak" in hatalar(f"Babalık izni 10 gündür ({atif}).")


@pytest.mark.parametrize("atif", ["IK-POL-01 Madde 9", "İK-POL-01, 9. maddesi", "Madde 9'a göre", "IK-POL-01 madde 9/c"])
def test_gecerli_atif_bicimleri_kabul_edilir(atif):
    assert hatalar(f"Babalık izni 10 gündür ({atif}).") == []


def test_kaynaksiz_politika_cevabi_hatadir_sayisiz_bulamadim_degil():
    assert "kaynak_yok" in hatalar("Babalık izni 10 gündür.")
    assert hatalar("Bu konuda dokümanlarda net bilgi bulamadım. İK uzmanına iletebilirim.") == []
    assert hatalar("Sorunuzu İK uzmanına ilettim.", yonlendirdi=True) == []
    assert "kaynak_yok" in hatalar("Evet, kreş yardımı vardır. İK uzmanına iletebilirim.")  # "bulamadım" demiyor
    assert hatalar("Merhaba, nasıl yardımcı olabilirim?", parcalar=(), zorunlu=False) == []


@pytest.mark.parametrize("cevap", ["Babalık izni 14 gündür.", "Babalık izni on dört gündür.", "Babalık izni %10'dur.",
                                   "Babalık izni 10 gün, saat 09:00'da başlar.", "Babalık izni 1.500 gündür."])
def test_kaynakta_olmayan_sayi_yakalanir(cevap):
    assert "kaynaksiz_sayi" in hatalar(cevap + " (IK-POL-01 Madde 9)")


@pytest.mark.parametrize("cevap", ["Babalık izni on gündür.", "Babalık izni 10'ar gün değil, toplam 10 gündür.",
                                   "1) Evlenme: üç gün\n2) Babalık: on gün", "Toplam 3 gün ve 10 gün."])
def test_kaynakta_olan_sayi_gecer(cevap):
    assert hatalar(cevap + "\n(IK-POL-01 Madde 9)") == []


def test_sorudaki_ve_arac_ciktisindaki_sayi_gecer():
    assert hatalar("15 yıl için bilgi: babalık izni 10 gün (Madde 9).", soru="15 yıllık çalışanım") == []
    arac = [{"kalan_gun": 8.0, "baslangic": "2026-12-21", "is_gunu": 3.0}]
    assert hatalar("8 gün kaldı; 21 Aralık 2026 (21.12.2026), 3 iş günü.", parcalar=(), arac=arac, zorunlu=False) == []


def test_bir_sayi_sayilmaz():
    assert sayilar("Bir çalışan bir defa bir form doldurur.") == set()
    assert hatalar("Babalık izni için bir belge gerekir (Madde 9).") == []


@pytest.mark.parametrize("a,b", [("1,5 saat", "1.5 saat"), ("bir buçuk saat", "1,5 saat"), ("1.200 TL", "1200 TL"),
                                 ("%50", "yüzde elli"), ("kırk beş saat", "45 saat"), ("on bir", "11"),
                                 ("10 bin TL", "10.000 TL"), ("iki yüz yetmiş", "270"), ("09:00", "9:00")])
def test_sayi_yazimlari_eslesir(a, b):
    assert sayilar(a) == sayilar(b) != set()


def test_ayri_sayilar_toplanmaz_ve_yuz_yuze_sayi_degil():
    assert sayilar("iki üç gün") == {"2", "3"}
    assert sayilar("yüz yüze görüşme") == set()


def test_bir_bucuk_kaynakla_eslesir():
    assert hatalar("Günde 1,5 saat süt izni verilir (IK-POL-01 Madde 11).", parcalar=(M11,), soru="süt izni") == []


def test_alinti_kontrolu():
    assert hatalar('Metinde "toptan veya bölümler halinde" denir (Madde 9).') == []
    assert "alinti_yok" in hatalar('Metinde "istenildiği kadar uzatılır" denir (Madde 9).')
    assert hatalar('Onaylamak için "Onayla" düğmesine basın.', parcalar=(), zorunlu=False) == []


def test_sayi_yalniz_atif_yapilan_parcadan_kabul_edilir():
    """Getirilen ama atıf yapılmayan maddedeki sayı, atıf yapılan maddeye mal edilemez."""
    assert "kaynaksiz_sayi" in hatalar("10 yaşından küçükler için süt izni (IK-POL-01 Madde 11).", parcalar=(M9, M11),
                                       soru="süt izni")
    assert [p["kaynak"] for p in atif_yapilan("IK-POL-01 Madde 11", [M9, M11])] == ["IK-POL-01 Madde 11"]


# ---------------- asistan akışı ----------------
class Arama:
    async def ara(self, sorgu, k=4):
        return [dict(M9), dict(M11)]


ARA = LLMYanit(icerik="", arac_cagrilari=[{"name": "politika_ara", "arguments": {"sorgu": "babalık izni"}}])


def _sor(istemci, basliklar, senaryo, dogrulayici=True, mesaj="Babalık izni kaç gün?"):
    llm = senaryo_kur(senaryo)
    app.state.asistan.arama, app.state.asistan.dogrulayici = Arama(), dogrulayici
    return llm, istemci.post("/sohbet", json={"mesaj": mesaj}, headers=basliklar).json()


def _denetim():
    with SessionLocal() as db:
        return [k.detay for k in db.query(DenetimKaydi).filter_by(eylem="dogrulama")]


def test_gecerli_cevap_oldugu_gibi_gider(istemci, elif_):
    llm, r = _sor(istemci, elif_, [ARA, LLMYanit(icerik="10 gündür (IK-POL-01 Madde 9).")])
    assert r["cevap"] == "10 gündür (IK-POL-01 Madde 9)." and len(llm.gorulen) == 2
    assert '"sonuc": "gecti"' in _denetim()[0]


def test_hatada_bir_kez_yeniden_uretilir(istemci, elif_):
    llm, r = _sor(istemci, elif_, [ARA, LLMYanit(icerik="14 gündür (Madde 4.2)."),
                                   LLMYanit(icerik="10 gündür (IK-POL-01 Madde 9).")])
    assert r["cevap"] == "10 gündür (IK-POL-01 Madde 9)." and len(llm.gorulen) == 3
    assert "sayı uydurma" in llm.gorulen[2][0]["content"]  # uyarı sistem istemine eklenir
    assert '"sonuc": "yeniden_deneme_gecti"' in _denetim()[0]


def test_yine_hataliysa_madde_metni_aynen_gosterilir(istemci, elif_):
    _, r = _sor(istemci, elif_, [ARA, LLMYanit(icerik="14 gündür (Madde 4.2)."), LLMYanit(icerik="15 gündür.")])
    assert r["cevap"].startswith("Bu konuyla ilgili politika maddesi şöyledir:")
    assert M9["metin"] in r["cevap"] and "IK-POL-01 Madde 9" in r["cevap"]  # en yüksek skorlu parça
    assert "İK uzmanına iletebilirim" in r["cevap"] and "14 gündür" not in r["cevap"] and "15" not in r["cevap"]
    d = _denetim()[0]
    assert '"sonuc": "geri_donus"' in d and "kaynaksiz_sayi" in d and "14 gündür" not in d


def test_aramadan_uydurulan_cevap_da_yakalanir(istemci, elif_):
    """Model aramayı atlayıp hafızadan cevap verirse ön arama sonuçları uyarıyla birlikte modele verilir."""
    llm, r = _sor(istemci, elif_, [LLMYanit(icerik="5 gündür."), LLMYanit(icerik="Yine 5 gün.")])
    assert M9["metin"] in llm.gorulen[1][0]["content"]
    assert r["cevap"].startswith("Bu konuyla ilgili politika maddesi şöyledir:")
    assert [k["kaynak"] for k in r["kaynaklar"]] == ["IK-POL-01 Madde 9"]


def test_dogrulayici_kapaliyken_cevap_degismez(istemci, elif_):
    llm, r = _sor(istemci, elif_, [ARA, LLMYanit(icerik="14 gündür (Madde 4.2).")], dogrulayici=False)
    assert r["cevap"] == "14 gündür (Madde 4.2)." and len(llm.gorulen) == 2 and _denetim() == []


def test_varsayilan_acik():
    from app.config import settings
    assert settings.dogrulayici is True


def test_sonradan_getirilen_madde_sonuca_yazilir(istemci, elif_):
    """Modelin araması boş kalıp doğrulayıcı sonradan madde getirirse, gösterilen madde sonuçta kayıtlı olmalı."""
    class SorguyaBagli:
        async def ara(self, sorgu, k=4):
            return [] if sorgu == "bos" else [dict(M9)]

    senaryo_kur([LLMYanit(icerik="", arac_cagrilari=[{"name": "politika_ara", "arguments": {"sorgu": "bos"}},
                                                    {"name": "ik_uzmanina_yonlendir", "arguments": {"soru": "x"}}]),
                 LLMYanit(icerik="99 gündür."), LLMYanit(icerik="Yine 99 gün.")])
    asistan = app.state.asistan
    asistan.arama, asistan.dogrulayici = SorguyaBagli(), True
    gorulen, asil = [], asistan.yanitla

    async def izle(*a):
        gorulen.append(await asil(*a))
        return gorulen[-1]

    asistan.yanitla = izle
    r = istemci.post("/sohbet", json={"mesaj": "şu mesele ne olacak"}, headers=elif_).json()
    assert M9["metin"] in r["cevap"]
    assert [p["kaynak"] for p in gorulen[0].parcalar] == ["IK-POL-01 Madde 9"]
    assert [k["kaynak"] for k in r["kaynaklar"]] == ["IK-POL-01 Madde 9"]


MEVZUAT = {"kaynak": "IK-POL-04 Madde 5", "baslik": "İtiraz Hakkı",
           "metin": "KVKK'nın 11. maddesi uyarınca itiraz edilebilir. Başvurular 30 gün içinde sonuçlandırılır."}


def test_kanun_maddesi_farkli_ekle_yazilinca_uydurma_sayilmaz():
    cevap = "KVKK'nın 11. maddesine göre itiraz edebilirsiniz. Kaynak: IK-POL-04 Madde 5"
    assert dogrula(cevap, [MEVZUAT], [], "Nasıl itiraz ederim?", kaynak_zorunlu=True) == []
    yanlis = "KVKK'nın 12. maddesine göre itiraz edebilirsiniz. Kaynak: IK-POL-04 Madde 5"
    assert "uydurma_kaynak" in dogrula(yanlis, [MEVZUAT], [], "Nasıl itiraz ederim?", kaynak_zorunlu=True)


def test_tirnak_icindeki_kaynak_adi_alinti_sayilmaz():
    cevap = 'Bu bilgi "IK-POL-04 Madde 5" metninde yer alır: 30 gün.'
    assert dogrula(cevap, [MEVZUAT], [], "Kaç günde sonuçlanır?", kaynak_zorunlu=True) == []
