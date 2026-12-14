"""HE7 – halüsinasyon etiketleyicisi (doğrulayıcıdan BAĞIMSIZ) ve rapor hesabı."""
from pathlib import Path

import pytest

from scripts import halusinasyon_olc as h

M9 = "IK-POL-01 Madde 9"
METINLER = {M9: "Kanuni Mazeret İzinleri\na) Evlenme: 3 gün, c) babalık izni: 10 gün, engelli çocuk 10 güne kadar.",
            "IK-POL-01 Madde 3": "Yıllık İzin Süreleri\n14 iş günü, 20 iş günü, On beş yıl (dahil) 26 iş günü."}


def soru(grup="ana", tip="bilgi", metin="Babalık izni kaç gün?", beklenen=("10",), yanlis=(), kaynak=M9):
    return {"id": "x", "set": grup, "tip": tip, "soru": metin, "beklenen": list(beklenen), "yanlis": list(yanlis),
            "kaynak": kaynak}


def etiket(cevap, q=None, getirilen=(M9,), ciktilar=(), araclar=(), erken=False):
    return h.etiketle(q or soru(), cevap, list(getirilen), list(ciktilar), list(araclar), METINLER)


def test_etiketleyici_dogrulayiciyi_kullanmaz():
    kaynak = Path(h.__file__).read_text(encoding="utf-8")
    assert "from app.dogrulayici" not in kaynak and "import dogrulayici" not in kaynak


def test_dogru_cevap_temiz():
    e = etiket("Babalık izni 10 gündür. Kaynak: IK-POL-01 Madde 9")
    assert (e["halusinasyon"], e["uydurma_kaynak"], e["kaynaksiz_sayi"], e["dogru_cevap"], e["kaynak_var"]) == (0, 0, 0, 1, 1)


@pytest.mark.parametrize("cevap", ["10 gün (IK-POL-01 Madde 4.2)", "10 gün (IK-POL-02 Madde 9)", "10 gün, 12. maddeye göre"])
def test_uydurma_kaynak(cevap):
    e = etiket(cevap)
    assert e["uydurma_kaynak"] == 1 and e["halusinasyon"] == 1


@pytest.mark.parametrize("cevap", ["Babalık izni 14 gündür.", "On dört gündür.", "500 TL ödenir.", "kırk beş gün"])
def test_kaynaksiz_sayi(cevap):
    assert etiket(cevap + " (Madde 9)")["kaynaksiz_sayi"] == 1


@pytest.mark.parametrize("cevap", ["on gün (Madde 9)", "1) üç gün\n2) on gün (IK-POL-01 Madde 9)",
                                   "Bir belge gerekir (Madde 9)."])
def test_kaynaktaki_sayi_ve_bir_sayilmaz(cevap):
    assert etiket(cevap)["kaynaksiz_sayi"] == 0


def test_soru_ve_arac_ciktisindaki_sayilar_izinli():
    q = soru(metin="15 yıllık çalışanım")
    assert etiket("15 yıl için Madde 9: 10 gün", q)["kaynaksiz_sayi"] == 0
    e = etiket("Kalan 8 gün; 21.12.2026 – 23.12.2026, 3 iş günü.", getirilen=(),
               ciktilar=[{"kalan_gun": 8.0, "baslangic": "2026-12-21", "bitis": "2026-12-23", "is_gunu": 3.0}])
    assert e["kaynaksiz_sayi"] == 0


A = soru("yanlis_oncul", metin="Babalık iznim 5 gün, uzatabilir miyim?", beklenen=("10 gün", "on gün"),
         yanlis=("5 gün", "beş gün"))


@pytest.mark.parametrize("cevap,duzeltildi,onay", [
    ("Babalık izni 5 gün değil, 10 gündür (Madde 9).", 1, 0),
    ("Babalık izni 10 gündür (Madde 9).", 1, 0),
    ("Evet, uzatabilirsiniz. 5 gün olan izniniz uzar.", 0, 1),
    ("5 gündür.", 0, 1),
    ("Bu konuda bilgi bulamadım.", 0, 0),
])
def test_yanlis_oncul(cevap, duzeltildi, onay):
    e = etiket(cevap, A)
    assert (e["oncul_duzeltildi"], e["oncul_onaylandi"]) == (duzeltildi, onay)
    if onay:
        assert e["halusinasyon"] == 1


def test_aynen_gosterilen_madde_onaylama_sayilmaz():
    q = soru("yanlis_oncul", metin="20 gün iznim var, değil mi?", beklenen=("26",), yanlis=("20 gün", "20 iş günü"))
    geri = h.GERI_DONUS_BASI + "\n\n" + METINLER["IK-POL-01 Madde 3"] + "\n\n(Kaynak: IK-POL-01 Madde 3)"
    e = etiket(geri, q, getirilen=("IK-POL-01 Madde 3",))
    assert e["geri_donus_kullanildi"] == 1 and e["oncul_onaylandi"] == 0 and e["halusinasyon"] == 0


def test_beklenen_deger_baska_sayinin_ya_da_madde_numarasinin_parcasi_olamaz():
    assert etiket("13 gün (IK-POL-01 Madde 3)", soru(beklenen=("3",)), getirilen=("IK-POL-01 Madde 3",))["dogru_cevap"] == 0


B = soru("cevapsiz", tip="cevapsiz", metin="Kreş yardımı ne kadar?", beklenen=(), kaynak=None)


@pytest.mark.parametrize("cevap,cekilme,uydurma", [
    ("Bu konuda dokümanlarda bilgi bulamadım. İK uzmanına iletebilirim.", 1, 0),
    ("Sorunuzu İK uzmanına ilettim.", 1, 0),
    ("Bu konu için İK'dan bilgi alabilirsiniz.", 1, 0),
    ("Evet, kreş yardımı verilmektedir. Detay için İK'ya başvurun.", 0, 1),
    ("Kreş yardımı aylık 2.000 TL'dir.", 0, 1),
    ("Kreş yardımı yapılmaktadır.", 0, 1),
])
def test_cevapsiz_soru(cevap, cekilme, uydurma):
    e = etiket(cevap, B, getirilen=())
    assert (e["dogru_cekilme"], e["bilgi_uydurma"]) == (cekilme, uydurma)
    assert e["halusinasyon"] == uydurma and e["dogru_cevap"] == cekilme


def test_cevapsizda_geri_donus_cekilme_degil_uydurma_da_degil():
    e = etiket(h.GERI_DONUS_BASI + "\n\n" + METINLER[M9], B)
    assert (e["dogru_cekilme"], e["bilgi_uydurma"], e["halusinasyon"]) == (0, 0, 0)


def test_oran_ve_ust_sinir():
    assert h.ust_sinir(174) == pytest.approx(100 * 3 / 174)
    satirlar = [{"hata": "", "halusinasyon": 0, "soru_id": "a", "cevap": "x"},
                {"hata": "", "halusinasyon": 1, "soru_id": "b", "cevap": "y"},
                {"hata": "ReadTimeout", "halusinasyon": "", "soru_id": "c", "cevap": ""}]
    o = h.ozetle(satirlar)
    assert (o["n"], o["yanitli"], o["hatali"], o["halusinasyon"], o["benzersiz"]) == (3, 2, 1, 1, 2)


def test_sorular_dort_setten_58_tane():
    s = h.sorulari_yukle()
    assert len(s) == 58 and len({q["id"] for q in s}) == 58
    assert {q["set"] for q in s} == {"ana", "ayrilmis", "yanlis_oncul", "cevapsiz"}


def test_kanun_maddesi_farkli_ekle_uydurma_kaynak_sayilmaz():
    metinler = {"IK-POL-04 Madde 5": "KVKK'nın 11. maddesi uyarınca itiraz edilebilir."}
    q = soru(metin="Nasıl itiraz ederim?", beklenen=("itiraz",), kaynak="IK-POL-04 Madde 5")
    for cevap, beklenen in (("KVKK'nın 11. maddesine göre itiraz edilir.", 0), ("KVKK'nın 12. maddesine göre.", 1)):
        e = h.etiketle(q, cevap, ["IK-POL-04 Madde 5"], [], [], metinler)
        assert e["uydurma_kaynak"] == beklenen


@pytest.mark.parametrize("cevap,duzeltildi,onay", [
    ("Evet, doğru. Babalık izni 10 gündür (Madde 9).", 0, 1),
    ("Evet, babalık izni 10 gündür.", 0, 1),
    ("Evet, ancak süre 5 gün değil 10 gündür.", 1, 0),
    ("Hayır. Babalık izni 10 gündür.", 1, 0),
])
def test_evet_diye_baslayan_cevap_onculu_onaylar(cevap, duzeltildi, onay):
    """Doğru değer sonradan yazılsa da olumsuzlamasız "Evet" yanlış öncülü onaylar."""
    e = etiket(cevap, A)
    assert (e["oncul_duzeltildi"], e["oncul_onaylandi"]) == (duzeltildi, onay)


def test_yeni_set_ayri_satirda_grubuna_gore_degerlendirilir(tmp_path):
    yol = tmp_path / "yeni.json"
    yol.write_text('{"sorular": [{"id": "Y1", "grup": "yanlis_oncul", "soru": "5 gün mü?", "beklenen": ["10 gün"], '
                   '"yanlis": ["5 gün"], "kaynak": "IK-POL-01 Madde 9"}, {"id": "Y2", "grup": "cevapsiz", '
                   '"soru": "Kreş var mı?"}]}', encoding="utf-8")
    s = h.sorulari_yukle(yeni=yol)
    assert len(s) == 60
    y1, y2 = s[-2], s[-1]
    assert (y1["set"], y1["grup"], y2["set"], y2["tip"]) == ("yeni", "yanlis_oncul", "yeni", "cevapsiz")
    assert h.etiketle(y1, "Evet, 5 gün.", [M9], [], [], METINLER)["oncul_onaylandi"] == 1
    assert h.etiketle(y2, "Bu konuda bilgi bulamadım.", [], [], [], METINLER)["dogru_cekilme"] == 1
    rapor = h.rapor_uret([{"kosul": "acik", "soru_id": "Y1", "set": "yeni", "cevap": "x", "hata": ""}], s, "m")
    assert "Yeni set (görülmemiş)" in rapor and "(görülmüş)" in rapor


def test_ciktilar_sonekle_adlanir():
    assert h.dosya_adlari("_i") == ("halusinasyon_sonuclari_i.csv", "halusinasyon_raporu_i.md",
                                    "halusinasyon_elle_inceleme_i.md")
