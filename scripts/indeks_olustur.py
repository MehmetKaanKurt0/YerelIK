"""Politika dokümanlarını indeksler (data/indeks.sqlite).

    python -m scripts.indeks_olustur            # yalnız değişen dosyalar yeniden gömülür
    python -m scripts.indeks_olustur --zorla    # hepsini yeniden göm
"""
import argparse
import asyncio
import json
import sys

from app.rag import OllamaGomme, PolitikaIndeksi


async def calistir(zorla: bool) -> dict:
    gomme = OllamaGomme()
    indeks = PolitikaIndeksi(gomme)
    ozet = await indeks.indeksle(zorla=zorla)
    ozet["gomme_notu"] = gomme.not_
    return ozet


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--zorla", action="store_true")
    a = ap.parse_args(argv)
    ozet = asyncio.run(calistir(a.zorla))
    print(json.dumps(ozet, ensure_ascii=False, indent=2))
    if ozet.get("gomme_hatasi"):
        print("UYARI: gömme üretilemedi; parçalar yalnız anahtar kelimeyle aranabilir.", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
