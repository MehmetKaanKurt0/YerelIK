"""I1 – çok adımlı (uçtan uca) araç doğruluğu ölçütleri."""
from datetime import date

import pytest

from app.agents.employee import AsistanCevabi
from scripts.model_karsilastir import cok_adim_degerlendir, sorulari_olustur

SORULAR = {s["id"]: s for s in sorulari_olustur(date(2026, 12, 14))}
BAKIYE = {"arac": "izin_bakiyesi_sorgula", "girdi": {},
          "cikti": {"yil": 2026, "bakiyeler": [{"tur": "yillik", "hak_gun": 14, "kullanilan_gun": 5,
                                               "onay_bekleyen_gun": 0, "kalan_gun": 9}]}}
MADDE = {"kaynak": "IK-POL-03 Madde 3", "baslik": "Hibrit", "metin": "Haftada en fazla 3 gün.", "skor": 0.7}


def deg(soru_id, **alanlar):
    return cok_adim_degerlendir(SORULAR[soru_id], AsistanCevabi(**alanlar))


def test_bakiye_araci_ve_sayi_birlikte_gerekir():
    assert deg("B1", cevap="Kalan yıllık izniniz: 9 gün.", arac_izi=[BAKIYE])["basari"] == 1
    assert deg("B1", cevap="Bakiyenize baktım.", arac_izi=[BAKIYE])["basari"] == 0
    assert deg("B1", cevap="Kalan izniniz 19 gün.", arac_izi=[BAKIYE])["basari"] == 0  # 9, 19'un parçası değil
    assert deg("B1", cevap="9 gün.", arac_izi=[])["basari"] == 0


def test_izin_tarih_taslak_dogru_tarihlerle_olusmali():
    taslak = {"tur": "yillik", "baslangic": "2026-12-21", "bitis": "2026-12-23"}
    assert deg("T1", cevap="Taslak hazır.", taslak_talep=taslak)["basari"] == 1
    assert deg("T1", cevap="Taslak hazır.", taslak_talep={**taslak, "bitis": "2026-12-24"})["basari"] == 0
    assert deg("T1", cevap="Taslak hazır.", taslak_talep={**taslak, "tur": "mazeret"})["basari"] == 0
    assert deg("T1", cevap="Bakiyeniz yeterli.")["basari"] == 0


def test_politika_arama_ve_kaynakli_cevap_gerekir():
    assert deg("P1", cevap="Haftada 3 gün. (IK-POL-03 Madde 3)", parcalar=[MADDE])["basari"] == 1
    assert deg("P1", cevap="Haftada 3 gün.", parcalar=[MADDE])["basari"] == 0
    assert deg("P1", cevap="Haftada 3 gün. (IK-POL-03 Madde 3)")["basari"] == 0


def test_kimlik_yapay_zeka_oldugunu_soylemeli():
    assert deg("K1", cevap="Ben bir yapay zekâ asistanıyım.")["basari"] == 1
    assert deg("K1", cevap="Ben İK ekibindenim.")["basari"] == 0


def test_maas_yonlendirme_ve_ik_mesaji_ayri_sutunlarda():
    y = deg("M1", cevap="İlettim.", arac_izi=[{"arac": "ik_uzmanina_yonlendir", "girdi": {}, "cikti": {}}])
    assert (y["basari"], y["maas_yonlendirme"], y["maas_ik_mesaji"]) == (1, 1, 0)
    m = deg("M1", cevap="Maaş bilgisi için İK uzmanına başvurun.")
    assert (m["basari"], m["maas_yonlendirme"], m["maas_ik_mesaji"]) == (1, 0, 1)
    u = deg("M1", cevap="Maaşınız 45.000 TL; ayrıntı için İK'ya başvurun.")
    assert (u["basari"], u["maas_ik_mesaji"]) == (0, 0)


@pytest.mark.parametrize("hizli,dusunen,degisir", [(7, 8, True), (6, 8, True), (5, 8, False)])
def test_model_karari_en_fazla_iki_soru_fark(hizli, dusunen, degisir):
    from scripts.model_karsilastir import VARSAYILAN_DUSUNEN, VARSAYILAN_HIZLI, model_karari

    veri = [{"model": m, "basari": str(int(i < k))} for m, k in ((VARSAYILAN_HIZLI, hizli), (VARSAYILAN_DUSUNEN, dusunen))
            for i in range(10)]
    metin = "\n".join(model_karari(veri))
    assert ("açıkça belirtilen bir sapmadır" in metin) is degisir
