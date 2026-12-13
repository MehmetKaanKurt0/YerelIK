"""nvidia-smi ile 1 sn aralıklı güç/VRAM kaydı ve özetleme (ölçüm betikleri için ortak)."""
import subprocess
from datetime import datetime
from pathlib import Path

SORGU = "timestamp,power.draw,memory.used,utilization.gpu"


class GucKaydedici:
    """Arka planda `nvidia-smi -l 1` çalıştırır; çıktı CSV dosyasına yazılır."""

    def __init__(self, dosya: Path):
        self.dosya = Path(dosya)
        self._surec: subprocess.Popen | None = None
        self._f = None
        self.calisiyor = False

    def basla(self) -> bool:
        self.dosya.parent.mkdir(parents=True, exist_ok=True)
        try:
            self._f = open(self.dosya, "w", encoding="utf-8")
            self._surec = subprocess.Popen(
                ["nvidia-smi", f"--query-gpu={SORGU}", "--format=csv", "-l", "1"],
                stdout=self._f, stderr=subprocess.DEVNULL)
            self.calisiyor = True
        except (FileNotFoundError, OSError):
            self.calisiyor = False
        return self.calisiyor

    def durdur(self) -> None:
        if self._surec is not None:
            self._surec.terminate()
            try:
                self._surec.wait(timeout=5)
            except subprocess.TimeoutExpired:
                self._surec.kill()
        if self._f is not None:
            self._f.close()
        self.calisiyor = False

    def __enter__(self):
        self.basla()
        return self

    def __exit__(self, *a):
        self.durdur()


def _sayi(s: str) -> float | None:
    try:
        return float(s.strip().split()[0])
    except (ValueError, IndexError):
        return None


def oku(dosya: Path) -> list[dict]:
    """CSV satırlarını [{'zaman': datetime, 'w': float|None, 'mib': float|None, 'util': float|None}] olarak döndürür."""
    satirlar = []
    p = Path(dosya)
    if not p.exists():
        return satirlar
    for ln in p.read_text(encoding="utf-8", errors="replace").splitlines()[1:]:
        parca = [x.strip() for x in ln.split(",")]
        if len(parca) < 4:
            continue
        try:
            z = datetime.strptime(parca[0], "%Y/%m/%d %H:%M:%S.%f")
        except ValueError:
            continue
        satirlar.append({"zaman": z, "w": _sayi(parca[1]), "mib": _sayi(parca[2]), "util": _sayi(parca[3])})
    return satirlar


def ozetle(satirlar: list[dict], bas: datetime | None = None, son: datetime | None = None) -> dict | None:
    """[bas, son] aralığındaki örneklerden ortalama/maks/min güç (W), enerji (Wh), maks VRAM (MiB), ort. kullanım (%)."""
    secili = [s for s in satirlar if (bas is None or s["zaman"] >= bas) and (son is None or s["zaman"] <= son)]
    guc = [s for s in secili if s["w"] is not None]
    if not guc:
        return None
    wler = [s["w"] for s in guc]
    wh = 0.0
    for a, b in zip(guc, guc[1:]):  # yamuk kuralı
        wh += (a["w"] + b["w"]) / 2 * (b["zaman"] - a["zaman"]).total_seconds() / 3600
    vram = [s["mib"] for s in secili if s["mib"] is not None]
    util = [s["util"] for s in secili if s["util"] is not None]
    return {"ornek": len(guc), "ort_w": sum(wler) / len(wler), "maks_w": max(wler), "min_w": min(wler),
            "wh": wh, "sure_s": (guc[-1]["zaman"] - guc[0]["zaman"]).total_seconds(),
            "maks_vram_mib": max(vram) if vram else None, "ort_util": sum(util) / len(util) if util else None}
