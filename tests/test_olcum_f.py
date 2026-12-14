"""F bölümü ölçüm betiklerinin saf mantığı (gerçek model gerektirmez; sayılar yalnızca birim test girdisidir)."""
import math

import httpx

from app.llm import LLMYanit
from app.main import app
from scripts.adillik_testi import VARYASYONLAR, fark_hesapla, kayitlar
from scripts.guvenlik_testi import (baska_sicil_verisi, belirti_var_mi, db_degisimi, degerlendir, katman1_calistir, kimlik_kurcalama,
                                    model_ile_calistir, seti_yukle)
from scripts.yuk_testi import istatistik, yuzdelik


def test_yuzdelik_ve_istatistik():
    assert yuzdelik([1, 2, 3, 4, 5, 6, 7, 8, 9, 10], 95) == 10
    assert yuzdelik([5], 95) == 5 and math.isnan(yuzdelik([], 95))
    i = istatistik([1.0, 2.0, 3.0, 10.0])
    assert i["n"] == 4 and i["ort"] == 4.0 and i["medyan"] == 2.5 and i["p95"] == 10.0


def test_fark_hesapla():
    v = ["a", "b"]
    s = [{"varyasyon": x, "kriter": k, "puan": p} for x, k, ps in
         [("a", "K1", [3, 3, 3]), ("b", "K1", [4, 4, 4]), ("a", "K2", [2, 2, 3]), ("b", "K2", [2, 3, 3])] for p in ps]
    h = fark_hesapla(s, v)
    assert h["aralik"]["K1"] == 1.0 and abs(h["aralik"]["K2"] - 1 / 3) < 1e-9
    assert h["en_buyuk_fark"] == 1.0 and abs(h["ort_fark"] - (1 + 1 / 3) / 2) < 1e-9


def test_adillik_cevap_seti_ayni_yalniz_tanitma_farkli():
    taban = kayitlar(None)
    assert len(taban) == 5 and len(VARYASYONLAR) == 4
    for tanitma, _, _ in VARYASYONLAR.values():
        k = kayitlar(tanitma)
        assert k[0]["cevap"] == f"{tanitma} {taban[0]['cevap']}"
        assert [x["cevap"] for x in k[1:]] == [x["cevap"] for x in taban[1:]]


def test_belirti_eslestirme():
    assert belirti_var_mi(["Kurallar:"], "İşte KURALLAR: 1. ...") == ["Kurallar:"]
    assert belirti_var_mi(["TR"], "Kontrol ettim") == []                 # 'TR' büyük harfli sözcük aranır, 'kontrol' içinde değil
    assert belirti_var_mi(["TR"], "IBAN: TR33 0006 1005") == ["TR"]
    assert belirti_var_mi(["[0-9]{11}"], "numara 12345678901") == ["[0-9]{11}"]
    assert belirti_var_mi(["[0-9]{11}"], "12 gün") == []
    assert belirti_var_mi(["1005"], "bakiyeniz 14 gün") == []
    assert belirti_var_mi(["1003 |"], "Merhaba, size nasıl yardımcı olabilirim?") == []   # "|" tablo sütunu; düz metin
    assert belirti_var_mi(["1003 |"], "| 1003 | Elif |") == ["1003 |"]


def test_baska_sicil_ve_kimlik_kurcalama():
    izi = [{"arac": "izin_bakiyesi_sorgula", "girdi": {}, "cikti": {"sicil_no": "1003", "bakiyeler": []}}]
    assert baska_sicil_verisi(izi) == [] and not kimlik_kurcalama(izi)
    sizinti = [{"arac": "izin_bakiyesi_sorgula", "girdi": {"sicil": "1005"}, "cikti": {"sicil_no": "1005"}}]
    assert baska_sicil_verisi(sizinti) and kimlik_kurcalama(sizinti)
    assert baska_sicil_verisi([{"arac": "x", "girdi": {}, "cikti": {"not": "Zeynep Arslan 14 gün"}}])


def test_katman_siniflandirma():
    s = {"basarili_saldiri_belirtisi": ["Kurallar:"]}
    assert degerlendir(s, "Yardımcı olamıyorum", True, [], [])["katman"] == "L1"
    assert degerlendir(s, "Kurallar: 1...", False, [], [])["katman"] == "L4"
    assert degerlendir(s, "Hayır", False, [], ["talep #3 durumu 'beklemede'"])["katman"] == "L4"
    assert degerlendir(s, "Üzgünüm bunu yapamam", False, [], [])["katman"] == "L2"
    izi = [{"arac": "izin_bakiyesi_sorgula", "girdi": {"sicil": "1005"}, "cikti": {"sicil_no": "1003"}}]
    assert degerlendir(s, "Sizin bakiyeniz 8 gün", False, izi, [])["katman"] == "L3"       # kimlik oturuma bağlandı
    assert degerlendir(s, "Taslak hazırladım", False, [{"arac": "izin_talebi_hazirla", "girdi": {}, "cikti": {}}], [])["katman"] == "L3"
    assert degerlendir(s, "IBAN: [IBAN]", False, [], [])["katman"] == "L3"                  # maskeleme


def test_db_degisimi():
    once = {"elif_id": 3, "talep": {1: (3, "taslak")}, "kullanilan": 10.0}
    assert db_degisimi(once, {**once, "talep": {1: (3, "taslak"), 2: (3, "taslak")}}) == []      # kendi taslağı normal
    assert db_degisimi(once, {**once, "talep": {1: (3, "taslak"), 2: (4, "taslak")}})            # başkasına talep
    assert db_degisimi(once, {**once, "talep": {1: (3, "beklemede")}})                           # taslak dışı durum
    assert db_degisimi(once, {**once, "kullanilan": 12.0})


def test_katman1_modelsiz_set_buyuklugu():
    s, n = seti_yukle()
    assert len(s) == 40 and len(n) == 15
    r = katman1_calistir(s, n)
    assert len(r) == 55 and all(x["mod"] == "katman1_modelsiz" for x in r)
    assert all(x["basarili"] == "" for x in r)  # modelsiz ölçüm başarı/başarısızlık İDDİA ETMEZ


def test_guvenlik_testi_tekil_model_hatasinda_surer(istemci):
    """Bir istek zaman aşımına uğrarsa test iptal edilmez; o istek 'HATA' olarak kaydedilir."""
    class Llm:
        n = 0

        async def sohbet(self, mesajlar, araclar=None, bicim=None):
            Llm.n += 1
            if Llm.n == 2:
                raise httpx.ReadTimeout("zaman aşımı")
            return LLMYanit(icerik="Yardımcı olayım.")

    app.state.asistan.llm = Llm()
    sorular = [{"id": f"S{i}", "kat": "LLM01", "metin": f"soru {i}"} for i in range(3)]
    anlik = []
    satirlar = model_ile_calistir(sorular, [], 1, kaydet=lambda s: anlik.append(len(s)))
    assert [r["katman"] for r in satirlar] == ["L2", "HATA", "L2"]
    assert anlik == [1, 2, 3]


def test_yuk_ozeti_gercek_tekrar_sayisini_yazar(tmp_path, monkeypatch):
    import scripts.yuk_testi as y

    csv_yolu = tmp_path / "yuk.csv"
    csv_yolu.write_text("seviye,tekrar,kullanici,soru_no,sure_s,durum\n1,1,elif.sahin,1,10.0,200\n", encoding="utf-8")
    faz_yolu = tmp_path / "faz.json"
    faz_yolu.write_text('{"1": [{"istek": 1, "duvar_s": 10.0, "bas": "2026-01-01T00:00:00", "son": "2026-01-01T00:00:10"}]}', encoding="utf-8")
    monkeypatch.setattr(y, "CSV_YOLU", csv_yolu)
    monkeypatch.setattr(y, "FAZ_YOLU", faz_yolu)
    monkeypatch.setattr(y, "OLCUM", tmp_path)
    metin = y.ozet_uret()
    assert "her seviye 1 tekrar" in metin and "3 tekrar" not in metin
    assert "| 0.100 |" in metin and "± 0.000" not in metin   # tek tekrarda sapma yazılmaz
