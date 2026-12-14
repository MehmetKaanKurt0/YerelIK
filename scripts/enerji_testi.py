"""P5/F4 – Enerji ölçümü (nvidia-smi, 1 sn): boşta 5 dk, tek kullanıcı sürekli 5 dk, 5 kullanıcı 5 dk.

    python -m scripts.enerji_testi [--sure 300]          # gerçek model gerekir
    python -m scripts.enerji_testi --yalniz-ozet

Ölçülen: ortalama W ve Wh (minimum / boşta / aktif / maksimum). YALNIZCA GPU gücü ölçülür (nvidia-smi power.draw);
CPU/RAM/ekran dâhil tüm sistem gücü ölçülemez. Boşta fazı model yüklüyken ölçülür (ısınmadan sonra keep_alive=30m
verilir; maks. VRAM sütunu modelin bellekte olduğunu gösterir).
Çıktılar: olcumler/guc_enerji.csv, olcumler/enerji_fazlar.json, olcumler/enerji_ozet.md.
"""
import argparse
import asyncio
import json
import sys
import time
from datetime import datetime
from pathlib import Path

import httpx

from app.config import settings
from scripts import guc
from scripts.sonek import sonek_secenegi, sonekli
from scripts.yuk_testi import _giris, model_hazir, sunucu_baslat, surekli_yuk

KOK = Path(__file__).resolve().parent.parent
OLCUM = KOK / "olcumler"
FAZ_YOLU = OLCUM / "enerji_fazlar.json"
OZET_YOLU = OLCUM / "enerji_ozet.md"
GUC_YOLU = OLCUM / "guc_enerji.csv"
MODELSIZ_BOSTA = OLCUM / "guc_bosta_5dk.csv"


def _satir(ad: str, o: dict | None, istek: int | None = None) -> str:
    if not o:
        return f"| {ad} | ölçülemedi | | | | | |"
    wh_istek = f"{o['wh'] / istek:.4f}" if istek else "-"
    return (f"| {ad} | {o['sure_s']:.0f} | {o['ort_w']:.2f} | {o['min_w']:.2f} / {o['maks_w']:.2f} | {o['wh']:.3f} | "
            f"{o['maks_vram_mib']:.0f} | {istek if istek is not None else '-'} (Wh/istek: {wh_istek}) |")


def ozet_uret() -> str:
    satir = ["# Enerji ölçümü özeti (P5/F4)", "", f"Üretim zamanı: {datetime.now():%Y-%m-%d %H:%M}. Yalnızca **GPU gücü** (nvidia-smi `power.draw`, 1 sn aralık); "
             "CPU/RAM/ekran dâhil toplam sistem gücü ÖLÇÜLEMEZ. Wh = örnekler üzerinde yamuk kuralıyla integral.", "",
             "| Faz | Süre (sn) | Ort. W | Min / Maks W | Wh | Maks VRAM (MiB) | İstek sayısı |", "|---|---|---|---|---|---|---|"]
    bosta = guc.ozetle(guc.oku(MODELSIZ_BOSTA)) if MODELSIZ_BOSTA.exists() else None
    if bosta:
        satir.append(_satir("Boşta – model YÜKLÜ DEĞİL (gerçek ölçüm, `guc_bosta_5dk.csv`)", bosta))
    if not FAZ_YOLU.exists():
        satir += ["", "**ENGEL – ölçülemedi:** model yüklüyken boşta, tek kullanıcı ve 5 kullanıcı fazları ölçülemedi (gerçek model gerekir; "
                  "Ollama kurulu/çalışır değil). Yukarıdaki tek satır modelsiz boşta GPU gücüdür; yük altı değerler YOKTUR."]
        return "\n".join(satir) + "\n"
    faz = json.loads(FAZ_YOLU.read_text(encoding="utf-8"))
    gs = guc.oku(GUC_YOLU)
    ozetler = {}
    for ad, f in faz.items():
        o = guc.ozetle(gs, datetime.fromisoformat(f["bas"]), datetime.fromisoformat(f["son"]))
        ozetler[ad] = o
        satir.append(_satir(ad, o, f.get("istek")))
    tum = guc.ozetle(gs)
    aktif = [o["ort_w"] for k, o in ozetler.items() if o and not k.startswith("Boşta")]
    satir += ["", "## Özet", ""]
    if tum:
        satir.append(f"- Minimum güç: {tum['min_w']:.2f} W · Maksimum güç: {tum['maks_w']:.2f} W (tüm kayıt)")
    bo = next((o for k, o in ozetler.items() if k.startswith("Boşta") and o), None)
    if bo:
        satir.append(f"- Boşta (model yüklü) ortalama: {bo['ort_w']:.2f} W")
    if aktif:
        satir.append(f"- Aktif (yük altı) fazların ortalaması: {sum(aktif) / len(aktif):.2f} W")
    return "\n".join(satir) + "\n"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--sure", type=int, default=300)
    ap.add_argument("--url", default=None)
    ap.add_argument("--yalniz-ozet", action="store_true")
    sonek_secenegi(ap)
    a = ap.parse_args(argv)
    global FAZ_YOLU, OZET_YOLU, GUC_YOLU
    FAZ_YOLU, OZET_YOLU, GUC_YOLU = (sonekli(y, a.sonek) for y in (FAZ_YOLU, OZET_YOLU, GUC_YOLU))
    OLCUM.mkdir(exist_ok=True)
    kod = 0
    if not a.yalniz_ozet:
        with sunucu_baslat(a.url) as adres:
            hazir, neden = model_hazir(adres)
            if not hazir:
                print(f"ENGEL: {neden}", file=sys.stderr)
                kod = 2
            else:
                async def isin():
                    async with httpx.AsyncClient(base_url=adres, timeout=600) as c:
                        await c.post("/sohbet", json={"mesaj": "Merhaba"}, headers=await _giris(c, "elif.sahin"))
                asyncio.run(isin())  # modeli belleğe al
                # Ollama varsayılan 5 dk sonra boşaltır; boşta fazı boyunca model bellekte kalsın
                httpx.post(f"{settings.ollama_url}/api/generate",
                           json={"model": settings.llm_model, "keep_alive": "30m"}, timeout=600).raise_for_status()
                faz = {}
                with guc.GucKaydedici(GUC_YOLU):
                    bas = datetime.now()
                    time.sleep(a.sure)
                    faz["Boşta (model yüklü)"] = {"bas": bas.isoformat(), "son": datetime.now().isoformat(), "istek": 0}
                    for ad, n in (("Tek kullanıcı sürekli", 1), ("5 kullanıcı sürekli", 5)):
                        bas = datetime.now()
                        sat = asyncio.run(surekli_yuk(adres, n, a.sure))
                        faz[ad] = {"bas": bas.isoformat(), "son": datetime.now().isoformat(), "istek": len(sat),
                                   "hata": sum(1 for s in sat if s["durum"] != 200)}
                        print(f"{ad}: {len(sat)} istek", flush=True)
                        time.sleep(3)
                FAZ_YOLU.write_text(json.dumps(faz, indent=1, ensure_ascii=False), encoding="utf-8")
    OZET_YOLU.write_text(ozet_uret(), encoding="utf-8")
    print(f"Özet: {OZET_YOLU}")
    return kod


if __name__ == "__main__":
    sys.exit(main())
