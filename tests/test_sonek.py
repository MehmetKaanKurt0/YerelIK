"""Ölçüm betikleri `--sonek` ile ayrı dosyalara yazar; önceki ölçüm dosyalarının üzerine yazılmaz."""
import csv
from pathlib import Path

import httpx
import pytest

from scripts import (adillik_testi, d2_gorusme_dene, enerji_testi, guvenlik_testi, model_karsilastir,
                     rag_degerlendir, yuk_testi)
from scripts.sonek import sonekli


def test_sonekli_dosya_adi():
    assert sonekli(Path("a/yuk_ozet.md"), "_h").name == "yuk_ozet_h.md"
    assert sonekli(sonekli(Path("a/yuk_ozet.md"), "_h"), "_h").name == "yuk_ozet_h.md"
    assert sonekli(Path("a/yuk_ozet.md"), "") == Path("a/yuk_ozet.md")


def _tasi(monkeypatch, modul, adlar, klasor):
    for ad in adlar:
        monkeypatch.setattr(modul, ad, klasor / getattr(modul, ad).name)


@pytest.mark.parametrize("modul,adlar,csv_adi", [
    (rag_degerlendir, ["CSV_YOLU", "OZET_YOLU"], "rag_sonuclari_h.csv"),
    (guvenlik_testi, ["CSV_YOLU", "OZET_YOLU", "GUC_YOLU"], "guvenlik_sonuclari_h.csv"),
    (yuk_testi, ["CSV_YOLU", "FAZ_YOLU", "OZET_YOLU", "GUC_YOLU"], "yuk_sonuclari_h.csv"),
    (enerji_testi, ["FAZ_YOLU", "OZET_YOLU", "GUC_YOLU"], None),
    (adillik_testi, ["CSV_YOLU", "OZET_YOLU", "GUC_YOLU"], "adillik_sonuclari_h.csv"),
])
def test_ozet_sonekli_dosyaya_yazilir(tmp_path, monkeypatch, modul, adlar, csv_adi):
    _tasi(monkeypatch, modul, adlar, tmp_path)
    assert modul.main(["--yalniz-ozet", "--sonek", "_h"]) == 0
    assert [p.name for p in tmp_path.iterdir()] == [modul.OZET_YOLU.name]
    assert modul.OZET_YOLU.stem.endswith("_h")
    if csv_adi:  # özet, ham veri olarak sonekli dosyayı gösterir
        assert modul.CSV_YOLU.name == csv_adi and csv_adi in modul.OZET_YOLU.read_text(encoding="utf-8")


def test_d2_sonekli_dosyaya_yazar(tmp_path, monkeypatch):
    _tasi(monkeypatch, d2_gorusme_dene, ["CIKTI", "CSV_YOLU"], tmp_path)

    def yok(*a, **k):
        raise httpx.ConnectError("yok")

    monkeypatch.setattr(d2_gorusme_dene.httpx, "get", yok)
    assert d2_gorusme_dene.main(["--sonek", "_h"]) == 2
    assert [p.name for p in tmp_path.iterdir()] == ["d2_ornek_gorusme_h.md"]


def test_model_karsilastirma_sonekli_csv_okur_ve_yazar(tmp_path, monkeypatch):
    monkeypatch.setattr(model_karsilastir, "OLCUM", tmp_path)
    monkeypatch.setattr(model_karsilastir, "SONEK", "")
    satir = {a: "1" for a in model_karsilastir.ALANLAR} | {"model": "m", "soru_id": "B1", "tip": "bakiye"}
    with open(tmp_path / "model_karsilastirma_m_h.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=model_karsilastir.ALANLAR)
        w.writeheader()
        w.writerow(satir)
    assert model_karsilastir.main(["--yalniz-ozet", "--sonek", "_h", "--modeller", "m"]) == 0
    ozet = (tmp_path / "model_ozet_h.md").read_text(encoding="utf-8")
    assert "| m | 1 |" in ozet and "model_karsilastirma_<model>_h.csv" in ozet
    assert not (tmp_path / "model_ozet.md").exists()


def test_rag_ayrilmis_set_secilebilir():
    assert len(rag_degerlendir.sorulari_yukle("ana")) == 30
    ayri = rag_degerlendir.sorulari_yukle("ayrilmis")
    assert len(ayri) == 10 and all(q["id"].startswith("H") for q in ayri)


def test_rag_getirilen_madde_on_aramadan_da_sayilir():
    """Politika sorusunda arama model çağrısından önce yapılır; getirilen madde araç izinde görünmez."""
    q = {"tip": "bilgi", "beklenen": ["10"], "kaynak": "IK-POL-01 Madde 9"}
    assert rag_degerlendir.basari_degerlendir(q, "10 gün", [])["kaynak_getirildi"] == 0
    assert rag_degerlendir.basari_degerlendir(q, "10 gün", [], ["IK-POL-01 Madde 9"])["kaynak_getirildi"] == 1
