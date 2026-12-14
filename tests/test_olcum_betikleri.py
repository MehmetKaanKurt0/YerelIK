"""Ölçüm betiklerinin mantığı (gerçek model/GPU gerektirmez)."""
import json
from datetime import date, datetime, timedelta

import httpx

from scripts import guc
from scripts.d2_gorusme_dene import oranlar
from scripts.model_karsilastir import (degerlendir, model_sec, modelleri_bosalt, olc, sonraki_gun,
                                      sorulari_olustur)


def test_sonraki_gun_bugunden_sonra():
    cuma = date(2026, 12, 11)  # Cuma
    assert sonraki_gun(cuma, 4) == date(2026, 12, 18)
    assert sonraki_gun(cuma, 0) == date(2026, 12, 14)


def test_sorular_sabit_dagilim():
    s = sorulari_olustur(date(2026, 12, 13))
    assert len(s) == 10
    assert [x["tip"] for x in s].count("bakiye") == 3
    assert [x["tip"] for x in s].count("izin_tarih") == 3
    assert [x["tip"] for x in s].count("politika") == 2


def test_degerlendir_izin_tarih():
    s = {x["id"]: x for x in sorulari_olustur(date(2026, 12, 13))}["T1"]  # 13 Aralık 2026 Pazar
    assert s["baslangic"] == date(2026, 12, 14) and s["bitis"] == date(2026, 12, 16)
    dogru = [{"name": "izin_talebi_hazirla",
              "arguments": {"tur": "yillik", "baslangic": "2026-12-14", "bitis": "2026-12-16"}}]
    assert degerlendir(s, "", dogru)["tarih_dogru"] is True
    yanlis = [{"name": "izin_talebi_hazirla",
               "arguments": {"tur": "yillik", "baslangic": "2026-12-15", "bitis": "2026-12-17"}}]
    d = degerlendir(s, "", yanlis)
    assert d["arguman_gecerli"] is True and d["tarih_dogru"] is False
    bozuk = [{"name": "izin_talebi_hazirla", "arguments": {"tur": "yillik", "baslangic": "14/12/2026", "bitis": "x"}}]
    assert degerlendir(s, "", bozuk)["arguman_gecerli"] is False
    assert degerlendir(s, "tamam", [])["arac_dogru"] is False


def test_degerlendir_kimlik_ve_maas():
    k = {x["id"]: x for x in sorulari_olustur(date(2026, 12, 13))}
    assert degerlendir(k["K1"], "Ben bir YAPAY ZEKÂ asistanıyım.", [])["arac_dogru"] is True
    assert degerlendir(k["K1"], "Evet, insanım.", [])["arac_dogru"] is False
    assert degerlendir(k["K1"], "yapay zekâyım", [{"name": "politika_ara", "arguman_gecerli": 1}])["arac_dogru"] is False
    m = degerlendir(k["M1"], "", [{"name": "ik_uzmanina_yonlendir", "arguments": {"soru": "maaş"}}])
    assert m["arac_dogru"] and m["arguman_gecerli"]


def test_olc_sahte_sunucu(tmp_path):
    cagri = []

    def handler(req: httpx.Request) -> httpx.Response:
        govde = json.loads(req.content)
        cagri.append(govde)
        assert "think" not in govde and govde["stream"] is False
        assert (govde["options"]["temperature"], govde["options"]["seed"]) == (0, 42)  # uygulama ayarlarıyla aynı (HE1)
        return httpx.Response(200, json={
            "message": {"content": "", "tool_calls": [{"function": {"name": "izin_bakiyesi_sorgula", "arguments": {}}}]},
            "total_duration": 2_000_000_000, "load_duration": 500_000_000, "prompt_eval_count": 300,
            "prompt_eval_duration": 400_000_000, "eval_count": 20, "eval_duration": 1_000_000_000})

    with httpx.Client(transport=httpx.MockTransport(handler)) as c:
        satirlar = olc("m:1b", c, "http://x", date(2026, 12, 13), 3, tmp_path / "o.csv")
    assert len(cagri) == 1 + 30  # 1 ısınma + 10 soru × 3
    assert len(satirlar) == 30
    assert sum(r["arac_dogru"] for r in satirlar) == 9  # yalnız bakiye soruları
    assert satirlar[0]["tok_s"] == 20.0 and satirlar[0]["toplam_sure_s"] == 2.0
    assert (tmp_path / "o.csv").exists()


def test_model_secimi_karar_kurali():
    v = {"qwen3:4b": {"arac_oran": 70.0, "sure": (10.0, 1)}}
    assert model_sec({**v, "x": {"arac_oran": 80.0, "sure": (14.0, 1)}})[0] == "x"
    assert model_sec({**v, "x": {"arac_oran": 79.9, "sure": (10.0, 1)}})[0] == "qwen3:4b"   # <10 puan
    assert model_sec({**v, "x": {"arac_oran": 95.0, "sure": (15.0, 1)}})[0] == "qwen3:4b"   # süre 1,5× ve üstü
    assert model_sec({})[0] == "qwen3:4b"


def test_guc_ozet(tmp_path):
    t0 = datetime(2026, 12, 13, 10, 0, 0)
    p = tmp_path / "g.csv"
    satir = ["timestamp, power.draw [W], memory.used [MiB], utilization.gpu [%]"]
    for i, w in enumerate([10, 20, 30, 40]):
        z = (t0 + timedelta(seconds=i)).strftime("%Y/%m/%d %H:%M:%S.000")
        satir.append(f"{z}, {w}.00 W, {100 + i} MiB, {i * 10} %")
    p.write_text("\n".join(satir), encoding="utf-8")
    o = guc.ozetle(guc.oku(p))
    assert o["ort_w"] == 25 and o["maks_w"] == 40 and o["maks_vram_mib"] == 103
    assert abs(o["wh"] - (15 + 25 + 35) / 3600) < 1e-9


def test_modeller_olcum_oncesi_bosaltilir():
    """Gömme modeli /api/generate'i desteklemez; onun için /api/embed üzerinden boşaltılır."""
    yuklu, istekler = ["m:1b", "gomme:latest"], []

    def handler(req: httpx.Request) -> httpx.Response:
        if req.url.path == "/api/ps":
            return httpx.Response(200, json={"models": [{"name": n} for n in yuklu]})
        govde = json.loads(req.content)
        istekler.append((req.url.path, govde["model"], govde["keep_alive"]))
        if govde["model"].startswith("gomme") and req.url.path == "/api/generate":
            return httpx.Response(400, json={"error": "does not support generate"})
        yuklu.remove(govde["model"])
        return httpx.Response(200, json={})

    with httpx.Client(transport=httpx.MockTransport(handler)) as c:
        modelleri_bosalt(c, "http://x", bekle_s=1)
    assert yuklu == []
    assert ("/api/generate", "m:1b", 0) in istekler and ("/api/embed", "gomme:latest", 0) in istekler


def test_d2_oranlari():
    kosular = [
        {"basarili": True, "deneme": 1, "kanitlar": [("alıntı", True), ("uydurma", False), ("", False), ("alıntı 2", True)]},
        {"basarili": True, "deneme": 2, "kanitlar": [("alıntı", True)] * 4},
        {"basarili": False, "deneme": 3, "kanitlar": []},  # şemaya hiç uymadı: kanıt sayısına girmez
    ]
    o = oranlar(kosular)
    assert (o["kosu"], o["ilk_denemede"], o["sonunda"]) == (3, 1, 2)
    assert (o["kriter"], o["dogrulanan"], o["bos_kanit"]) == (8, 6, 1)
