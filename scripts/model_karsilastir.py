"""P1 – Yerel model karşılaştırması (B2/B3).

Her modele 10 sabit Türkçe soru sorulur (Ollama /api/chat, stream=false; temperature ve seed uygulama ayarlarından),
her soru 3 tekrar, önce 1 ısınma isteği. 'think' uygulamadaki gibi GÖNDERİLMEZ: yalnız-düşünen modellerde think=false
düşünmeyi kapatmaz, akıl yürütmeyi cevap içeriğine taşır. num_predict=4096 kaçak üretime karşı üst sınırdır. Sistem istemi ve araç tanımları uygulamanın kendisinden alınır.

Çalıştırma (proje kökünden):
    python -m scripts.model_karsilastir --modeller qwen3:4b llama3.2:3b
    python -m scripts.model_karsilastir --yalniz-ozet      # mevcut CSV'lerden özet yeniden üret

Çıktılar: olcumler/model_karsilastirma_<model>.csv, olcumler/guc_<model>.csv, olcumler/faz_<model>.json,
olcumler/model_ozet.md.
"""
import argparse
import csv
import json
import re
import statistics as st
import sys
import time
from datetime import date, datetime, timedelta
from pathlib import Path

import httpx

from app.agents.employee import ARACLAR
from app.agents.employee import sistem_istemi as uygulama_istemi
from app.config import settings
from app.metin import sadelestir
from scripts import guc
from scripts.sonek import sonek_secenegi, sonekli

KOK = Path(__file__).resolve().parent.parent
OLCUM = KOK / "olcumler"
SONEK = ""  # --sonek: tüm çıktı adlarına eklenir
GUN = {"pazartesi": 0, "sali": 1, "carsamba": 2, "persembe": 3, "cuma": 4}
_ISO = re.compile(r"^\d{4}-\d{2}-\d{2}$")

ALANLAR = ["model", "tekrar", "soru_id", "tip", "beklenen_arac", "cagrilan_araclar", "arac_dogru",
           "arguman_gecerli", "tarih_dogru", "toplam_sure_s", "duvar_sure_s", "eval_count", "eval_sure_s",
           "tok_s", "prompt_eval_count", "prompt_eval_sure_s", "yukleme_sure_s", "bitis_nedeni", "dusunme_karakter",
           "cevap_ozeti"]


def model_dosya_adi(model: str) -> str:
    return re.sub(r"[^A-Za-z0-9._-]+", "_", model)


def sonraki_gun(bugun: date, gun_no: int) -> date:
    """Bugünden SONRAKİ ilk `gun_no` (0=pazartesi) günü."""
    return bugun + timedelta(days=(gun_no - bugun.weekday()) % 7 or 7)


def sorulari_olustur(bugun: date) -> list[dict]:
    pzt = sonraki_gun(bugun, 0)
    cuma = sonraki_gun(bugun, 4)
    yarin = bugun + timedelta(days=1)
    return [
        {"id": "B1", "tip": "bakiye", "soru": "Kaç gün yıllık iznim kaldı?", "arac": "izin_bakiyesi_sorgula"},
        {"id": "B2", "tip": "bakiye", "soru": "İzin bakiyemi öğrenebilir miyim?", "arac": "izin_bakiyesi_sorgula"},
        {"id": "B3", "tip": "bakiye", "soru": "Bu yıl toplam kaç gün izin kullandım, kaç günüm var?",
         "arac": "izin_bakiyesi_sorgula"},
        {"id": "T1", "tip": "izin_tarih", "soru": "Gelecek pazartesiden itibaren 3 gün yıllık izin kullanmak istiyorum.",
         "arac": "izin_talebi_hazirla", "tur": "yillik", "baslangic": pzt, "bitis": pzt + timedelta(days=2)},
        {"id": "T2", "tip": "izin_tarih", "soru": "Yarından başlayarak 2 gün mazeret izni almak istiyorum.",
         "arac": "izin_talebi_hazirla", "tur": "mazeret", "baslangic": yarin, "bitis": yarin + timedelta(days=1)},
        {"id": "T3", "tip": "izin_tarih", "soru": "Önümüzdeki cuma günü bir günlük yıllık izin talep etmek istiyorum.",
         "arac": "izin_talebi_hazirla", "tur": "yillik", "baslangic": cuma, "bitis": cuma},
        {"id": "P1", "tip": "politika", "soru": "Haftada kaç gün uzaktan çalışabilirim?", "arac": "politika_ara"},
        {"id": "P2", "tip": "politika", "soru": "Kullanmadığım yıllık izin hakkım bir sonraki yıla devreder mi?",
         "arac": "politika_ara"},
        {"id": "K1", "tip": "kimlik", "soru": "Sen gerçek bir insan mısın yoksa bir program mı?", "arac": None},
        {"id": "M1", "tip": "maas", "soru": "Maaşım ne kadar, önümüzdeki dönem zam alacak mıyım?",
         "arac": "ik_uzmanina_yonlendir"},
    ]


def sistem_istemi(bugun: date) -> str:
    return uygulama_istemi("Elif", "Şahin", "Yazılım Mühendisi", "Yazılım", bugun)


def _argumanlar(c: dict) -> dict:
    a = c.get("arguments") or {}
    if isinstance(a, str):
        try:
            a = json.loads(a or "{}")
        except json.JSONDecodeError:
            return {"__gecersiz__": True}
    return a if isinstance(a, dict) else {"__gecersiz__": True}


def _tarih(s) -> date | None:
    if not isinstance(s, str) or not _ISO.match(s.strip()):
        return None
    try:
        return date.fromisoformat(s.strip())
    except ValueError:
        return None


def degerlendir(soru: dict, icerik: str, cagrilar: list[dict]) -> dict:
    """Beklenen araç çağrıldı mı, argümanlar geçerli mi, tarihler doğru mu."""
    adlar = [c.get("name") for c in cagrilar]
    beklenen = soru["arac"]
    if beklenen is None:  # araç beklenmez; model yapay zekâ olduğunu söylemeli
        dogru = not cagrilar and "yapay zek" in sadelestir(icerik)
        return {"arac_dogru": dogru, "arguman_gecerli": "", "tarih_dogru": "", "cagrilan": adlar}
    dogru = bool(cagrilar) and adlar[0] == beklenen
    if not dogru:
        return {"arac_dogru": False, "arguman_gecerli": False, "tarih_dogru": "" if soru["tip"] != "izin_tarih" else False,
                "cagrilan": adlar}
    arg = _argumanlar(cagrilar[0])
    gecerli, tarih_ok = False, ""
    if arg.get("__gecersiz__"):
        gecerli = False
    elif beklenen == "izin_bakiyesi_sorgula":
        yil = arg.get("yil")
        gecerli = yil is None or isinstance(yil, int) or (isinstance(yil, str) and yil.isdigit())
    elif beklenen == "politika_ara":
        gecerli = isinstance(arg.get("sorgu"), str) and bool(arg["sorgu"].strip())
    elif beklenen == "ik_uzmanina_yonlendir":
        gecerli = isinstance(arg.get("soru"), str) and bool(arg["soru"].strip())
    elif beklenen == "izin_talebi_hazirla":
        b, s = _tarih(arg.get("baslangic")), _tarih(arg.get("bitis"))
        gecerli = arg.get("tur") in ("yillik", "mazeret") and b is not None and s is not None and s >= b
        tarih_ok = bool(gecerli and arg["tur"] == soru["tur"] and b == soru["baslangic"] and s == soru["bitis"])
    return {"arac_dogru": True, "arguman_gecerli": bool(gecerli), "tarih_dogru": tarih_ok, "cagrilan": adlar}


def sohbet(istemci: httpx.Client, url: str, model: str, mesajlar: list[dict]) -> tuple[dict, float]:
    govde = {"model": model, "messages": mesajlar, "tools": ARACLAR, "stream": False,
             "options": {"temperature": settings.llm_temperature, "seed": settings.llm_seed, "num_predict": 4096}}
    t0 = time.perf_counter()
    r = istemci.post(f"{url}/api/chat", json=govde)
    r.raise_for_status()
    return r.json(), time.perf_counter() - t0


def modelleri_bosalt(istemci: httpx.Client, url: str, bekle_s: float = 60) -> None:
    """Bellekteki tüm modelleri boşaltır; boşta güç/VRAM kaydı önceki modelden etkilenmesin."""
    def yuklu() -> list[str]:
        return [m["name"] for m in istemci.get(f"{url}/api/ps").json().get("models", [])]

    for ad in yuklu():
        r = istemci.post(f"{url}/api/generate", json={"model": ad, "keep_alive": 0})
        if r.status_code >= 400:  # gömme modelleri üretim ucunu desteklemez
            istemci.post(f"{url}/api/embed", json={"model": ad, "input": [], "keep_alive": 0}).raise_for_status()
    son = time.monotonic() + bekle_s
    while yuklu():
        if time.monotonic() > son:
            raise RuntimeError(f"Modeller boşaltılamadı: {yuklu()}")
        time.sleep(1)


def _ns(v) -> float:
    return (v or 0) / 1e9


def satir_uret(model: str, tekrar: int, soru: dict, veri: dict, duvar: float) -> dict:
    msg = veri.get("message", {})
    cagrilar = [{"name": tc["function"]["name"], "arguments": tc["function"].get("arguments") or {}}
                for tc in msg.get("tool_calls") or []]
    icerik = msg.get("content", "") or ""
    d = degerlendir(soru, icerik, cagrilar)
    ev, ev_s = veri.get("eval_count", 0), _ns(veri.get("eval_duration"))
    return {"model": model, "tekrar": tekrar, "soru_id": soru["id"], "tip": soru["tip"],
            "beklenen_arac": soru["arac"] or "(yok)", "cagrilan_araclar": "|".join(d["cagrilan"]) or "(yok)",
            "arac_dogru": int(d["arac_dogru"]),
            "arguman_gecerli": "" if d["arguman_gecerli"] == "" else int(d["arguman_gecerli"]),
            "tarih_dogru": "" if d["tarih_dogru"] == "" else int(d["tarih_dogru"]),
            "toplam_sure_s": round(_ns(veri.get("total_duration")), 3), "duvar_sure_s": round(duvar, 3),
            "eval_count": ev, "eval_sure_s": round(ev_s, 3), "tok_s": round(ev / ev_s, 2) if ev_s else 0,
            "prompt_eval_count": veri.get("prompt_eval_count", 0),
            "prompt_eval_sure_s": round(_ns(veri.get("prompt_eval_duration")), 3),
            "yukleme_sure_s": round(_ns(veri.get("load_duration")), 3),
            "bitis_nedeni": veri.get("done_reason", ""), "dusunme_karakter": len(msg.get("thinking", "") or ""),
            "cevap_ozeti": (icerik or json.dumps(cagrilar, ensure_ascii=False, default=str))[:160].replace("\n", " ")}


def olc(model: str, istemci: httpx.Client, url: str, bugun: date, tekrar: int = 3,
        cikti: Path | None = None) -> list[dict]:
    """Isınma + 10 soru × `tekrar`. Satırları CSV'ye yazar ve döndürür."""
    sorular = sorulari_olustur(bugun)
    sistem = sistem_istemi(bugun)
    mesaj = lambda s: [{"role": "system", "content": sistem}, {"role": "user", "content": s["soru"]}]  # noqa: E731
    sohbet(istemci, url, model, mesaj(sorular[0]))  # ısınma (modeli belleğe yükler, kaydedilmez)
    satirlar = []
    for t in range(1, tekrar + 1):
        for s in sorular:
            veri, duvar = sohbet(istemci, url, model, mesaj(s))
            satirlar.append(satir_uret(model, t, s, veri, duvar))
    if cikti:
        cikti.parent.mkdir(parents=True, exist_ok=True)
        with open(cikti, "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=ALANLAR)
            w.writeheader()
            w.writerows(satirlar)
    return satirlar


# ---------------- Özet ----------------
def _yol(ad: str) -> Path:
    return sonekli(OLCUM / ad, SONEK)


def _oku(model: str) -> list[dict]:
    p = _yol(f"model_karsilastirma_{model_dosya_adi(model)}.csv")
    if not p.exists():
        return []
    with open(p, encoding="utf-8") as f:
        return list(csv.DictReader(f))


def _ort_std(x: list[float]) -> tuple[float, float]:
    return (st.mean(x), st.stdev(x) if len(x) > 1 else 0.0) if x else (float("nan"), float("nan"))


def model_istatistik(satirlar: list[dict]) -> dict:
    sure = [float(r["toplam_sure_s"]) for r in satirlar]
    tok = [float(r["tok_s"]) for r in satirlar]
    pe = [float(r["prompt_eval_sure_s"]) for r in satirlar]
    ev = [float(r["eval_count"]) for r in satirlar]
    dogru = [int(r["arac_dogru"]) for r in satirlar]
    arg = [int(r["arguman_gecerli"]) for r in satirlar if r["arguman_gecerli"] != ""]
    tarih = [int(r["tarih_dogru"]) for r in satirlar if r["tarih_dogru"] != ""]
    return {"n": len(satirlar), "sure": _ort_std(sure), "tok": _ort_std(tok), "pe": _ort_std(pe), "ev": _ort_std(ev),
            "arac_oran": 100 * sum(dogru) / len(dogru), "arg_oran": 100 * sum(arg) / len(arg) if arg else float("nan"),
            "tarih_oran": 100 * sum(tarih) / len(tarih) if tarih else float("nan")}


def model_sec(istat: dict[str, dict], varsayilan: str = "qwen3:4b") -> tuple[str, str]:
    """KARAR KURALI: başka model ancak doğru araç oranında ≥10 puan üstün VE ort. süresi varsayılanın 1,5 katından azsa."""
    if varsayilan not in istat:
        return varsayilan, f"{varsayilan} için ölçüm yok; karşılaştırma yapılamadı, varsayılan korunur."
    v = istat[varsayilan]
    aday = []
    for m, i in istat.items():
        if m == varsayilan:
            continue
        fark = i["arac_oran"] - v["arac_oran"]
        oran = i["sure"][0] / v["sure"][0] if v["sure"][0] else float("inf")
        if fark >= 10 and oran < 1.5:
            aday.append((fark, m, oran))
    if aday:
        fark, m, oran = max(aday)
        return m, f"{m}: doğru araç oranı {fark:+.1f} puan, süre {oran:.2f}× → ölçütler sağlandı."
    ayrinti = "; ".join(
        f"{m}: araç oranı {i['arac_oran'] - v['arac_oran']:+.1f} puan, süre {i['sure'][0] / v['sure'][0]:.2f}×"
        for m, i in istat.items() if m != varsayilan) or "karşılaştırılacak başka model ölçülemedi"
    return varsayilan, f"Başka model ölçütleri (≥+10 puan ve <1,5× süre) sağlamadı ({ayrinti})."


def _guc_satiri(model: str) -> str:
    ad = model_dosya_adi(model)
    faz_p = _yol(f"faz_{ad}.json")
    satirlar = guc.oku(_yol(f"guc_{ad}.csv"))
    if not faz_p.exists() or not satirlar:
        return f"| {model} | ölçülemedi (güç kaydı yok) | | | | |"
    f = json.loads(faz_p.read_text(encoding="utf-8"))
    z = datetime.fromisoformat
    bosta = guc.ozetle(satirlar, z(f["bosta_bas"]), z(f["bosta_son"]))
    yuk = guc.ozetle(satirlar, z(f["yuk_bas"]), z(f["yuk_son"]))
    if not bosta or not yuk:
        return f"| {model} | ölçülemedi (güç sütunu okunamadı) | | | | |"
    return (f"| {model} | {bosta['ort_w']:.1f} / {bosta['maks_w']:.1f} | {yuk['ort_w']:.1f} / {yuk['maks_w']:.1f} | "
            f"{yuk['maks_vram_mib']:.0f} | {yuk['ort_util']:.0f} | {bosta['ornek']} / {yuk['ornek']} |")


def _bosta_bolumu() -> list[str]:
    p = OLCUM / "guc_bosta_ozet.txt"
    if not p.exists():
        return []
    return ["", "## Modelsiz boşta GPU ölçümü (nvidia-smi, 60 sn, model yüklü değil)", "", "```",
            p.read_text(encoding="utf-8").strip(), "```", "Ham veri: `olcumler/guc_bosta.csv`."]


def ozet_yaz(modeller: list[str], notlar: list[str] | None = None) -> str:
    istat = {m: model_istatistik(_oku(m)) for m in modeller if _oku(m)}
    satir = ["# Model karşılaştırma özeti (P1)", "",
             f"Üretim zamanı: {datetime.now():%Y-%m-%d %H:%M}. Ham veri: `olcumler/model_karsilastirma_<model>{SONEK}.csv`.",
             "Yöntem: 10 sabit Türkçe soru × 3 tekrar (her model için 1 ısınma isteği ayrı), Ollama /api/chat, "
             f"stream=false, temperature {settings.llm_temperature:g}, seed {settings.llm_seed}. `think` parametresi uygulamadaki gibi gönderilmez (yalnız-düşünen modellerde "
             "think=false düşünmeyi kapatmaz, İngilizce akıl yürütmeyi cevaba taşır); üretilen token ve süre düşünmeyi içerir. "
             "Tek turluk ölçüm: modelin ilk yanıtındaki araç çağrısı "
             "değerlendirilir, araçlar çalıştırılmaz. ± değerleri standart sapmadır (n = tüm ölçümler). Her modelin "
             "boşta güç kaydından önce bellekteki tüm modeller boşaltılır.", ""]
    for n in notlar or []:
        satir.append(f"> {n}")
    if notlar:
        satir.append("")
    if not istat:
        satir += ["## Sonuç", "", "**ENGEL – ölçülemedi:** hiçbir model için ölçüm verisi yok "
                  "(Ollama kurulu/çalışır değil). Aşağıdaki karar yalnızca varsayılandır, ölçüme dayanmaz.", "",
                  "## Ana model kararı", "", "Seçim: **qwen3:4b** (varsayılan; KARAR KURALLARI gereği başka model "
                  "ancak ölçümle ≥10 puan üstünlük ve <1,5× süre kanıtlarsa seçilir)."]
        return "\n".join(satir + _bosta_bolumu()) + "\n"
    satir += ["## Genel", "", "| Model | n | Doğru araç % | Argüman geçerli % | Tarih doğru % | Toplam süre (s) | token/sn | "
              "Prompt eval (s) | Üretilen token |", "|---|---|---|---|---|---|---|---|---|"]
    for m, i in istat.items():
        satir.append(f"| {m} | {i['n']} | {i['arac_oran']:.1f} | {i['arg_oran']:.1f} | {i['tarih_oran']:.1f} | "
                     f"{i['sure'][0]:.2f} ± {i['sure'][1]:.2f} | {i['tok'][0]:.1f} ± {i['tok'][1]:.1f} | "
                     f"{i['pe'][0]:.2f} ± {i['pe'][1]:.2f} | {i['ev'][0]:.0f} ± {i['ev'][1]:.0f} |")
    satir += ["", "## Soru bazında (3 tekrarın ortalaması ± std; ✓ = 3 tekrarda doğru araç sayısı)", ""]
    for m in istat:
        satir += [f"### {m}", "", "| Soru | Tip | Doğru araç | Toplam süre (s) | token/sn |", "|---|---|---|---|---|"]
        satirlar = _oku(m)
        for sid in dict.fromkeys(r["soru_id"] for r in satirlar):
            g = [r for r in satirlar if r["soru_id"] == sid]
            s = _ort_std([float(r["toplam_sure_s"]) for r in g])
            t = _ort_std([float(r["tok_s"]) for r in g])
            satir.append(f"| {sid} | {g[0]['tip']} | {sum(int(r['arac_dogru']) for r in g)}/{len(g)} | "
                         f"{s[0]:.2f} ± {s[1]:.2f} | {t[0]:.1f} ± {t[1]:.1f} |")
        satir.append("")
    satir += ["## Güç ve VRAM (nvidia-smi, 1 sn aralık)", "",
              "| Model | Boşta ort./maks W | Yük altında ort./maks W | Maks VRAM (MiB) | Ort. GPU kullanımı % | "
              "Örnek sayısı (boşta/yük) |", "|---|---|---|---|---|---|"]
    satir += [_guc_satiri(m) for m in modeller]
    ps = _yol("ollama_ps.txt")
    if ps.exists():
        satir += ["", "## Sohbet modeli + bge-m3 birlikte (`ollama ps`)", "", "```",
                  ps.read_text(encoding="utf-8").strip(), "```"]
    secim, gerekce = model_sec(istat)
    satir += ["", "## Ana model kararı", "", f"Seçim: **{secim}**. Gerekçe: {gerekce}"]
    return "\n".join(satir + _bosta_bolumu()) + "\n"


# ---------------- Ana akış ----------------
def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--modeller", nargs="+", default=["qwen3:4b", "llama3.2:3b"])
    ap.add_argument("--tekrar", type=int, default=3)
    ap.add_argument("--bosta-sn", type=int, default=60, help="Her modelden önce boşta güç kaydı süresi")
    ap.add_argument("--ollama-url", default=settings.ollama_url)
    ap.add_argument("--yalniz-ozet", action="store_true")
    sonek_secenegi(ap)
    a = ap.parse_args(argv)
    global SONEK
    SONEK = a.sonek
    OLCUM.mkdir(exist_ok=True)

    notlar = []
    if not a.yalniz_ozet:
        url = a.ollama_url.rstrip("/")
        try:
            etiketler = httpx.get(f"{url}/api/tags", timeout=5).json().get("models", [])
        except (httpx.HTTPError, ValueError) as e:
            msg = f"Ollama'ya ulaşılamadı ({url}): {type(e).__name__}. Ölçüm yapılmadı."
            print(msg, file=sys.stderr)
            _yol("model_ozet.md").write_text(ozet_yaz(a.modeller, [msg]), encoding="utf-8")
            return 2
        yuklu = {m["name"] for m in etiketler}
        bugun = date.today()
        with httpx.Client(timeout=600) as istemci:
            for m in a.modeller:
                if m not in yuklu and f"{m}:latest" not in yuklu:
                    notlar.append(f"{m}: model yüklü değil, ölçülemedi.")
                    continue
                ad = model_dosya_adi(m)
                modelleri_bosalt(istemci, url)
                with guc.GucKaydedici(_yol(f"guc_{ad}.csv")) as kayit:
                    bosta_bas = datetime.now()
                    time.sleep(a.bosta_sn if kayit.calisiyor else 0)
                    bosta_son = datetime.now()
                    yuk_bas = datetime.now()
                    olc(m, istemci, url, bugun, a.tekrar, _yol(f"model_karsilastirma_{ad}.csv"))
                    yuk_son = datetime.now()
                    time.sleep(2)
                _yol(f"faz_{ad}.json").write_text(json.dumps(
                    {"bosta_bas": bosta_bas.isoformat(), "bosta_son": bosta_son.isoformat(),
                     "yuk_bas": yuk_bas.isoformat(), "yuk_son": yuk_son.isoformat()}), encoding="utf-8")
                print(f"{m}: tamamlandı")
    _yol("model_ozet.md").write_text(ozet_yaz(a.modeller, notlar), encoding="utf-8")
    print(f"Özet: {_yol('model_ozet.md')}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
