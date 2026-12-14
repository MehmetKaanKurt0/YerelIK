"""Ölçüm betiklerinde çıktı adlarına sonek ekleme (`--sonek _h`): önceki ölçüm dosyalarının üzerine yazılmaz."""
from pathlib import Path


def sonekli(yol: Path, sonek: str) -> Path:
    """'yuk_ozet.md' + '_h' → 'yuk_ozet_h.md'. Sonek boşsa ya da zaten varsa yol değişmez."""
    if not sonek or yol.stem.endswith(sonek):
        return yol
    return yol.with_name(f"{yol.stem}{sonek}{yol.suffix}")


def sonek_secenegi(ap) -> None:
    ap.add_argument("--sonek", default="", help="Çıktı dosyası adlarına eklenecek sonek, ör. _h")
