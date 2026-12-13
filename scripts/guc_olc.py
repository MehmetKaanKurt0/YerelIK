"""Belirli süre nvidia-smi güç/VRAM kaydı alır ve özetler (boşta ölçümü için).

    python -m scripts.guc_olc --sure 60 --cikti olcumler/guc_bosta.csv
"""
import argparse
import sys
import time
from pathlib import Path

from scripts import guc


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--sure", type=int, default=60)
    ap.add_argument("--cikti", default="olcumler/guc_bosta.csv")
    a = ap.parse_args(argv)
    with guc.GucKaydedici(Path(a.cikti)) as k:
        if not k.calisiyor:
            print("nvidia-smi çalıştırılamadı; ölçülemedi.", file=sys.stderr)
            return 2
        time.sleep(a.sure)
    o = guc.ozetle(guc.oku(Path(a.cikti)))
    if not o:
        print("Güç sütunu okunamadı; ölçülemedi.", file=sys.stderr)
        return 2
    print(f"örnek={o['ornek']} süre={o['sure_s']:.0f}s ort={o['ort_w']:.2f}W maks={o['maks_w']:.2f}W min={o['min_w']:.2f}W "
          f"enerji={o['wh']:.3f}Wh maksVRAM={o['maks_vram_mib']:.0f}MiB ortKullanım={o['ort_util']:.1f}%")
    return 0


if __name__ == "__main__":
    sys.exit(main())
