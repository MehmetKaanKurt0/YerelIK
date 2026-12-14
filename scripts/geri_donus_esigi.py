"""I5 – geri dönüş eşiğinin seçimi. YALNIZ ana RAG setinin (30 soru) getirme puanları kullanılır.

Seçim kuralı (ölçümden önce belirlendi): eşik, dokümanda cevabı olmayan ('cevapsiz') 3 sorunun en yüksek getirme
puanının hemen üstündeki 0,01'lik basamaktır. Böylece bu sorularda ilgisiz madde metni gösterilmez.

    python -m scripts.geri_donus_esigi --sonek _i
"""
import argparse
import asyncio
import json
import math
import statistics as st
import sys
from datetime import datetime
from pathlib import Path

from app.config import settings
from app.guard import maskele
from app.rag import OllamaGomme, PolitikaIndeksi
from scripts.sonek import sonek_secenegi, sonekli

KOK = Path(__file__).resolve().parent.parent
SET = KOK / "data" / "rag_test_seti.json"
CIKTI = KOK / "olcumler" / "geri_donus_esigi.md"


def esik_sec(cevapsiz_en_iyi: list[float]) -> float:
    return (math.floor(round(max(cevapsiz_en_iyi) * 100, 6)) + 1) / 100


def rapor(satirlar: list[dict], esik: float) -> str:
    kaynakli = [r for r in satirlar if r["beklenen"]]
    cevapsiz = [r for r in satirlar if r["tip"] == "cevapsiz"]
    dogru = [r["dogru_skor"] for r in kaynakli if r["dogru_skor"] is not None]
    s = ["# Geri dönüş eşiği (I5)", "", f"Üretim zamanı: {datetime.now():%Y-%m-%d %H:%M}. Veri: yalnız "
         f"`data/rag_test_seti.json` ({len(satirlar)} soru), hibrit arama (0,7×kosinüs + 0,3×anahtar kelime), ilk "
         f"{settings.rag_k} sonuç, gömme `{settings.embed_model}`.", "",
         "Seçim kuralı (ölçümden önce): 'cevapsiz' soruların en yüksek puanının hemen üstündeki 0,01'lik basamak.", "",
         f"**Seçilen `GERI_DONUS_ESIGI`: {esik:.2f}** (getirme eşiği {settings.rag_esik:.2f} değişmedi).", "",
         "## Dağılım", "", "| Grup | n | En düşük | Medyan | En yüksek |", "|---|---|---|---|---|"]
    for ad, x in (("Beklenen maddenin puanı (ilk 4'te bulunanlar)", dogru),
                  ("Kaynaklı soruda en iyi parçanın puanı", [r["en_iyi"] for r in kaynakli]),
                  ("'cevapsiz' soruda en iyi parçanın puanı", [r["en_iyi"] for r in cevapsiz])):
        s.append(f"| {ad} | {len(x)} | {min(x):.4f} | {st.median(x):.4f} | {max(x):.4f} |")
    ustte = sum(1 for r in kaynakli if r["en_iyi"] >= esik)
    dogru_ustte = sum(1 for r in kaynakli if r["ilk_kaynak"] == r["beklenen"] and r["en_iyi"] >= esik)
    s += ["", f"- Kaynaklı {len(kaynakli)} sorunun {ustte} tanesinde en iyi parça eşiğin üstünde (geri dönüş gerekirse "
          f"madde metni gösterilir); bunların {dogru_ustte} tanesinde o parça beklenen maddedir.",
          f"- {len(kaynakli) - ustte} kaynaklı soruda geri dönüş gerekirse madde metni yerine 'bulamadım' cevabı verilir "
          "(eşiğin bedeli).",
          f"- 'cevapsiz' {len(cevapsiz)} sorunun tamamı eşiğin altındadır (kural gereği).", "",
          "Sınır: 3 cevapsız soru küçük bir örnektir; başka cevapsız sorular eşiğin üstünde puan alabilir. Gömme "
          "kullanılamayan yedek modda puan ölçeği farklıdır; bu eşik orada da uygulanır ve daha sık 'bulamadım' verir.",
          "", "## Soru bazında", "", "| Soru | Tip | Beklenen | İlk sonuç | En iyi puan | Beklenenin puanı |",
          "|---|---|---|---|---|---|"]
    for r in satirlar:
        ds = "-" if r["dogru_skor"] is None else f"{r['dogru_skor']:.4f}"
        s.append(f"| {r['id']} | {r['tip']} | {r['beklenen'] or '-'} | {r['ilk_kaynak']} | {r['en_iyi']:.4f} | {ds} |")
    return "\n".join(s) + "\n"


async def olc() -> list[dict]:
    indeks = PolitikaIndeksi(OllamaGomme())
    ozet = await indeks.indeksle()
    if ozet.get("gomme_hatasi"):
        raise SystemExit(f"ENGEL: gömme üretilemedi: {ozet['gomme_hatasi']}")
    satirlar = []
    for q in json.loads(SET.read_text(encoding="utf-8"))["sorular"]:
        r = await indeks.ara(maskele(q["soru"]), esik=0.0)
        skorlar = {x["kaynak"]: x["skor"] for x in r}
        satirlar.append({"id": q["id"], "tip": q["tip"], "beklenen": q.get("kaynak"), "ilk_kaynak": r[0]["kaynak"],
                         "en_iyi": r[0]["skor"], "dogru_skor": skorlar.get(q.get("kaynak"))})
    return satirlar


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sonek_secenegi(ap)
    a = ap.parse_args(argv)
    yol = sonekli(CIKTI, a.sonek)
    satirlar = asyncio.run(olc())
    esik = esik_sec([r["en_iyi"] for r in satirlar if r["tip"] == "cevapsiz"])
    yol.write_text(rapor(satirlar, esik), encoding="utf-8")
    print(f"Eşik: {esik:.2f} → {yol}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
