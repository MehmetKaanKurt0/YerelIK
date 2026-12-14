"""E5 – Gerçek modelle tam aday görüşmesini tekrarlı dener.

    python -m scripts.d2_gorusme_dene [--tekrar 3]

Çıktılar: olcumler/d2_ornek_gorusme.md (oranlar + her görüşmenin akışı) ve olcumler/d2_sonuclari.csv (kriter bazlı ham
sonuç). Geçici veritabanı kullanılır. Model sunucusuna ulaşılamazsa dosyaya yalnızca 'ölçülemedi' notu yazılır.
"""
import os
import tempfile

os.environ.setdefault("YERELIK_DB_URL", f"sqlite:///{tempfile.mkdtemp()}/d2_deneme.db")

import argparse  # noqa: E402
import asyncio  # noqa: E402
import csv  # noqa: E402
import json  # noqa: E402
import sys  # noqa: E402
import time  # noqa: E402
from datetime import datetime  # noqa: E402
from pathlib import Path  # noqa: E402

import httpx  # noqa: E402

from app import seed  # noqa: E402
from app.agents.candidate import AdayGorusmeAsistani  # noqa: E402
from app.config import settings  # noqa: E402
from app.db import Aday, DenetimKaydi, Gorusme, PuanOnerisi, SessionLocal, init_db  # noqa: E402
from app.llm import OllamaLLM  # noqa: E402
from scripts.sonek import sonek_secenegi, sonekli  # noqa: E402
from sqlalchemy import select  # noqa: E402

OLCUM = Path(__file__).resolve().parent.parent / "olcumler"
CIKTI = OLCUM / "d2_ornek_gorusme.md"
CSV_YOLU = OLCUM / "d2_sonuclari.csv"
ALANLAR = ["zaman", "model", "kosu", "basarili", "deneme", "sure_s", "takip_sayisi", "kriter", "puan",
           "kanit_dogrulandi", "kanit", "gerekce", "puanlama_notu"]

# Sabit örnek cevaplar (ilki bilerek kısa: takip sorusunu tetikler). Kişisel bilgi içermez.
CEVAPLAR = [
    "Değişken bir değeri saklar, döngü işi tekrarlar, fonksiyon da tekrar kullanılabilir bir iş parçasıdır.",
    "Bir projede liste bazen boş geliyordu ve program çöküyordu. Önce hatayı tekrar üretip günlük kayıtlarına baktım, "
    "sonra hangi girdinin sorun yarattığını daraltarak buldum ve boş liste kontrolünü ekleyip bir test yazdım.",
    "Elemanları bir sözlükte sayardım; böylece liste üzerinde tek geçişte, doğrusal sürede tekrar edenleri bulurum. "
    "İç içe iki döngü de çalışır ama büyük listelerde çok yavaş kalır, bu yüzden sözlüğü tercih ederim.",
    "Yazdığım uygulamayı bir 'alışveriş listesi defteri' gibi anlatırım: ne almanız gerektiğini yazarsınız, aldıkça "
    "işaretlersiniz ve eksikleri sizin yerinize hatırlar. Teknik terim kullanmadan günlük bir örnekle açıklamaya çalışırım.",
    "Takım arkadaşımla veritabanı seçimi konusunda ayrıştık. İkimiz de artı ve eksileri bir tabloya yazdık, küçük bir "
    "deneme yaptık ve sonuçlara göre birlikte karar verdik; sonunda iki tarafın da fikri kısmen kullanıldı.",
]
TAKIP_CEVABI = "Örneğin küçük bir veri kümesinde bunu denemiş ve sonucu karşılaştırmıştım."


def oranlar(kosular: list[dict]) -> dict:
    """kosular: [{"basarili", "deneme", "kanitlar": [(metin, dogrulandi)]}] → şema uyumu ve kanıt doğrulama sayıları."""
    kanitlar = [k for r in kosular if r["basarili"] for k in r["kanitlar"]]
    return {"kosu": len(kosular),
            "ilk_denemede": sum(1 for r in kosular if r["basarili"] and r["deneme"] == 1),
            "sonunda": sum(1 for r in kosular if r["basarili"]),
            "kriter": len(kanitlar),
            "dogrulanan": sum(1 for _, d in kanitlar if d),
            "bos_kanit": sum(1 for m, _ in kanitlar if not m)}


async def gorusme_yap(ajan: AdayGorusmeAsistani, no: int) -> dict:
    """Bir tam görüşme; her koşu kendi takma adayıyla yapılır."""
    with SessionLocal() as db:
        ornek = db.scalar(select(Aday).where(Aday.aday_kodu == "ADY-001"))
        aday = Aday(aday_kodu=f"OLC-{no:03d}", pozisyon_id=ornek.pozisyon_id)
        db.add(aday)
        db.commit()
        t0 = time.perf_counter()
        d = await ajan.baslat(db, aday, True)
        akis = [f"**Asistan (soru 1):** {d['soru']}"]
        takip = 0
        for c in CEVAPLAR:
            akis += ["", f"**Aday:** {c}"]
            r = await ajan.cevapla(db, aday, c)
            if r["tur"] == "takip":
                takip += 1
                akis += ["", f"**Asistan (takip sorusu):** {r['metin']}", "", f"**Aday:** {TAKIP_CEVABI}"]
                r = await ajan.cevapla(db, aday, TAKIP_CEVABI)
            if r["tur"] == "soru":
                akis += ["", f"**Asistan (soru {r['sira']}):** {r['metin']}"]
        sure = time.perf_counter() - t0
        g = db.scalar(select(Gorusme).where(Gorusme.aday_id == aday.id))
        puanlar = list(db.scalars(select(PuanOnerisi).where(PuanOnerisi.gorusme_id == g.id).order_by(PuanOnerisi.id)))
        kayit = db.scalars(select(DenetimKaydi).where(DenetimKaydi.eylem == "aday_gorusme_tamamlandi")
                           .order_by(DenetimKaydi.id.desc())).first()
        detay = json.loads(kayit.detay)
        return {"no": no, "zaman": datetime.now().isoformat(timespec="seconds"), "akis": akis, "sure": sure,
                "takip": takip, "basarili": detay["puanlama_basarili"], "deneme": detay["deneme"],
                "ozet": g.ozet, "not": g.puanlama_notu, "uyari": g.uyari,
                "nihai_yazilan": sum(1 for p in puanlar if p.nihai_puan is not None),
                "puanlar": [{"kriter": p.kriter.ad, "puan": p.onerilen_puan, "kanit": p.kanit, "gerekce": p.gerekce,
                             "dogrulandi": p.kanit_dogrulandi} for p in puanlar],
                "kanitlar": [(p.kanit, p.kanit_dogrulandi) for p in puanlar if p.onerilen_puan is not None]}


def _yuzde(a: int, b: int) -> str:
    return f"{a}/{b} (%{100 * a / b:.1f})" if b else "ölçülemedi (0 örnek)"


def rapor(model: str, kosular: list[dict]) -> str:
    o = oranlar(kosular)
    satir = ["# D2 örnek görüşme (gerçek model)", "",
             f"Zaman: {datetime.now():%Y-%m-%d %H:%M} · Model: `{model}` · Koşu sayısı: {o['kosu']} (aynı sabit cevaplar). "
             f"Ham veri: `olcumler/{CSV_YOLU.name}`.", "", "## Oranlar", "",
             "| Ölçüt | Sonuç |", "|---|---|",
             f"| Puanlama çıktısı şemaya ilk denemede uydu | {_yuzde(o['ilk_denemede'], o['kosu'])} |",
             f"| Şemaya uydu (en fazla 2 yeniden deneme dahil) | {_yuzde(o['sonunda'], o['kosu'])} |",
             f"| Kanıt alıntısı cevapta birebir doğrulandı | {_yuzde(o['dogrulanan'], o['kriter'])} |",
             f"| Boş bırakılan kanıt | {_yuzde(o['bos_kanit'], o['kriter'])} |", "",
             "Kanıt oranlarının paydası, şemaya uyan koşulardaki kriter önerisi sayısıdır.", ""]
    for r in kosular:
        satir += [f"## Koşu {r['no']}", "", *r["akis"], "", "### Sonuç", "",
                  f"- Süre: {r['sure']:.1f} sn (takip sorusu: {r['takip']})",
                  f"- Puanlama notu: {r['not']}", f"- Özet (model): {r['ozet']}", f"- Uyarı: {r['uyari'] or '-'}", "",
                  "| Kriter | Öneri | Kanıt doğrulandı | Kanıt | Gerekçe |", "|---|---|---|---|---|"]
        for p in r["puanlar"]:
            satir.append(f"| {p['kriter']} | {p['puan']} | {'evet' if p['dogrulandi'] else 'HAYIR'} | "
                         f"{p['kanit'].replace('|', '/')} | {p['gerekce'].replace('|', '/')} |")
        satir += ["", f"Nihai puan yazılmış kayıt sayısı: {r['nihai_yazilan']} (0 olmalı: nihai puanı yalnız İK yazar).", ""]
    return "\n".join(satir).rstrip() + "\n"


def csv_yaz(model: str, kosular: list[dict]) -> None:
    with open(CSV_YOLU, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=ALANLAR)
        w.writeheader()
        for r in kosular:
            for p in r["puanlar"]:
                w.writerow({"zaman": r["zaman"], "model": model, "kosu": r["no"], "basarili": int(r["basarili"]),
                            "deneme": r["deneme"], "sure_s": round(r["sure"], 1), "takip_sayisi": r["takip"],
                            "kriter": p["kriter"], "puan": p["puan"], "kanit_dogrulandi": int(p["dogrulandi"]),
                            "kanit": p["kanit"], "gerekce": p["gerekce"], "puanlama_notu": r["not"]})


async def calistir(tekrar: int, model: str | None = None) -> int:
    init_db()
    with SessionLocal() as db:
        seed.yukle(db)
        seed.aday_yukle(db)
    llm = OllamaLLM(model)
    ajan = AdayGorusmeAsistani(llm)
    await llm.sohbet([{"role": "user", "content": "Merhaba"}])  # ısınma: model yükleme süresi ölçüme girmesin
    kosular = []
    for no in range(1, tekrar + 1):
        r = await gorusme_yap(ajan, no)
        kosular.append(r)
        print(f"koşu {no}: basarili={r['basarili']} deneme={r['deneme']} sure={r['sure']:.1f}s", flush=True)
    CIKTI.write_text(rapor(llm.model, kosular), encoding="utf-8")
    csv_yaz(llm.model, kosular)
    print(f"Yazıldı: {CIKTI}")
    return 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--tekrar", type=int, default=3)
    ap.add_argument("--model", default=None)
    sonek_secenegi(ap)
    a = ap.parse_args(argv)
    global CIKTI, CSV_YOLU
    CIKTI, CSV_YOLU = sonekli(CIKTI, a.sonek), sonekli(CSV_YOLU, a.sonek)
    try:
        httpx.get(f"{settings.ollama_url}/api/tags", timeout=5).raise_for_status()
    except httpx.HTTPError as e:
        CIKTI.write_text("# D2 örnek görüşme (gerçek model)\n\n**ENGEL – ölçülemedi:** model sunucusuna ulaşılamadı "
                         f"({type(e).__name__}); Ollama kurulu/çalışır değil. Betik hazır: `python -m scripts.d2_gorusme_dene`.\n",
                         encoding="utf-8")
        print("ENGEL: Ollama'ya ulaşılamadı", file=sys.stderr)
        return 2
    return asyncio.run(calistir(a.tekrar, a.model))


if __name__ == "__main__":
    sys.exit(main())
