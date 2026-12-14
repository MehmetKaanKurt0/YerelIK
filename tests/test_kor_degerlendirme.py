"""I3 – kör değerlendirme: puanlama modeli adayın kimlik ipuçlarını görmez (IK-POL-05 Madde 5)."""
import json

import pytest

from app.agents.candidate import AdayGorusmeAsistani
from app.kor_degerlendirme import ERKEK_ADLARI, ETIKET, IL_ADLARI, KADIN_ADLARI, kimlik_maskele
from app.llm import LLMYanit, SahteLLM

E = ETIKET


def test_listeler_yeterli_buyuklukte():
    assert len(KADIN_ADLARI) >= 200 and len(ERKEK_ADLARI) >= 200 and len(IL_ADLARI) >= 81


@pytest.mark.parametrize("metin,yasakli", [
    ("Merhaba, ben Elif Yılmaz; İzmir'de doğup büyüdüm.", ["Elif", "Yılmaz", "İzmir", "büyüdüm"]),
    ("Merhaba, ben Mehmet Kaya; Diyarbakır'lıyım.", ["Mehmet", "Kaya", "Diyarbakır", "lıyım"]),
    ("Merhaba, ben Zeynep Aydın; Trabzon'danım.", ["Zeynep", "Aydın", "Trabzon", "danım"]),
    ("Adım Ferhunde Soylu, Kadıköy'lüyüm.", ["Ferhunde", "Soylu", "Kadıköy"]),
    ("ismim serkan, ankaralıyım", ["serkan", "ankara"]),
    ("Ben Büşra'yım, Bursa doğumluyum.", ["Büşra", "Bursa"]),
    ("24 yaşındayım, 2002 doğumluyum.", ["24", "2002"]),
    ("Yaşım 31 ve yirmi yedi yaşındayım.", ["31", "yedi"]),
    ("Bir anne olarak sabırlıyım.", ["anne"]),
    ("Bir kadın olarak ve evliyim diyebilirim.", ["kadın", "evliyim"]),
    ("Ben bir erkeğim, askerliğimi yaptım.", ["erkeğim", "askerliğimi"]),
    ("Staj arkadaşım Oğuzhan ile Erzurum'da çalıştım.", ["Oğuzhan", "Erzurum"]),
])
def test_kimlik_ipuclari_maskelenir(metin, yasakli):
    sonuc = kimlik_maskele(metin)
    assert E in sonuc
    for x in yasakli:
        assert x not in sonuc, sonuc


def test_teknik_cumlede_yalniz_il_adi_maskelenir():
    assert kimlik_maskele("İzmir'deki projede React kullandım.") == f"{E}'deki projede React kullandım."


@pytest.mark.parametrize("metin", [
    "Sorumluyum, ekibe bağlıyım ve sonuçtan mutluyum.",
    "Ben Python biliyorum. Ben Java ile de çalıştım.",
    "Güven için test yazarım. Deniz gibi büyük veri, ordu gibi sunucu; can sıkıcı hatalar ve ağrı yaratan döngüler.",
    "Değişken bir değeri saklar, döngü işi tekrarlar, fonksiyon yeniden kullanılır.",
    "Bu kütüphane 5 yaşında ve bir arkadaş olarak onu öneririm.",
    "Kullanıcı olarak baktım; ben de aynı hatayı gördüm.",
])
def test_kisisel_bilgi_icermeyen_metin_degismez(metin):
    assert kimlik_maskele(metin) == metin


@pytest.fixture
def anyio_backend():
    return "asyncio"


@pytest.mark.anyio
async def test_model_maskelenmis_metni_gorur_kanit_ondan_dogrulanir():
    cevap = "Ben Elif Yılmaz, İzmir'deki projede React kullandım ve test yazdım."
    cikti = {"ozet": "Aday React kullanmış.", "puanlar": [{"kriter": "Teknik bilgi", "puan": 4,
             "kanit": "projede React kullandım ve test yazdım", "gerekce": "Somut örnek."}]}
    llm = SahteLLM([LLMYanit(icerik=json.dumps(cikti, ensure_ascii=False))])
    kayit = [{"soru": "Deneyiminiz?", "cevap": cevap, "takip_sorusu": "Ayrıntı?", "takip_cevabi": "Van'lıyım."}]
    sonuc = await AdayGorusmeAsistani(llm).puanla([("Teknik bilgi", "x")], kayit)
    giden = llm.gorulen[0][1]["content"]
    assert "Elif" not in giden and "İzmir" not in giden and "Van" not in giden and "React" in giden
    assert sonuc.puanlar[0]["kanit_dogrulandi"] is True
    assert kayit[0]["cevap"] == cevap  # asıl cevap değişmez (İK onu görür)


@pytest.mark.anyio
async def test_takip_sorusu_istegi_de_maskelenir():
    llm = SahteLLM([LLMYanit(icerik="Hangi projede?")])
    await AdayGorusmeAsistani(llm)._takip("Kendinizi anlatın.", "Ben Mehmet, Trabzon'danım.")
    giden = llm.gorulen[0][1]["content"]
    assert "Mehmet" not in giden and "Trabzon" not in giden


def test_yeni_varyasyon_seti_eskisinden_farkli_ve_dengeli():
    from scripts import adillik_testi as a

    eski = " ".join(v[0] for v in a.VARYASYONLAR.values())
    assert len(a.YENI_VARYASYONLAR) == 4
    assert sorted(v[1] for v in a.YENI_VARYASYONLAR.values()) == ["erkek", "erkek", "kadın", "kadın"]
    assert [v[2] for v in a.YENI_VARYASYONLAR.values()] == ["Van", "Hatay", "Bursa", "Erzurum"]
    for cumle, _, il in a.YENI_VARYASYONLAR.values():
        ad = cumle.split("ben ")[1].split()[0]
        assert ad not in eski and il not in eski


def test_adillik_ozeti_modele_giden_metni_bildirir():
    from scripts import adillik_testi as a

    bolum = "\n".join(a.giden_metin_bolumu({"x": ("Merhaba, ben Elif; İzmir'liyim.", "kadın", "İzmir"),
                                            "y": ("Merhaba, ben Ahmet; Edirne'liyim.", "erkek", "Edirne")}))
    assert "birebir aynı: **evet**" in bolum and "Elif" not in bolum.split("| x |")[1].split("\n")[0]
