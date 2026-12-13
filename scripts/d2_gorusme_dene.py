"""E5 – Gerçek modelle bir tam aday görüşmesi dener ve olcumler/d2_ornek_gorusme.md dosyasına yazar.

    python -m scripts.d2_gorusme_dene

Geçici veritabanı kullanılır. Model sunucusuna ulaşılamazsa dosyaya yalnızca 'ölçülemedi' notu yazılır.
"""
import os
import tempfile

os.environ.setdefault("YERELIK_DB_URL", f"sqlite:///{tempfile.mkdtemp()}/d2_deneme.db")

import asyncio  # noqa: E402
import sys  # noqa: E402
import time  # noqa: E402
from datetime import datetime  # noqa: E402
from pathlib import Path  # noqa: E402

import httpx  # noqa: E402

from app import seed  # noqa: E402
from app.agents.candidate import AdayGorusmeAsistani  # noqa: E402
from app.config import settings  # noqa: E402
from app.db import Aday, Gorusme, PuanOnerisi, SessionLocal, init_db  # noqa: E402
from app.llm import OllamaLLM  # noqa: E402
from sqlalchemy import select  # noqa: E402

CIKTI = Path(__file__).resolve().parent.parent / "olcumler" / "d2_ornek_gorusme.md"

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


async def calistir() -> str:
    init_db()
    with SessionLocal() as db:
        seed.yukle(db)
        seed.aday_yukle(db)
    llm = OllamaLLM()
    ajan = AdayGorusmeAsistani(llm)
    satir = ["# D2 örnek görüşme (gerçek model)", "", f"Zaman: {datetime.now():%Y-%m-%d %H:%M} · Model: `{llm.model}`", ""]
    with SessionLocal() as db:
        aday = db.scalar(select(Aday).where(Aday.aday_kodu == "ADY-001"))
        t0 = time.perf_counter()
        d = await ajan.baslat(db, aday, True)
        satir += ["## Görüşme akışı", "", f"**Asistan (soru 1):** {d['soru']}"]
        sureler = []
        for i, c in enumerate(CEVAPLAR):
            t = time.perf_counter()
            satir += ["", f"**Aday:** {c}"]
            r = await ajan.cevapla(db, aday, c)
            sureler.append(time.perf_counter() - t)
            if r["tur"] == "takip":
                t = time.perf_counter()
                satir += ["", f"**Asistan (takip sorusu):** {r['metin']}", "", "**Aday:** Örneğin küçük bir veri kümesinde bunu denemiş ve sonucu karşılaştırmıştım."]
                r = await ajan.cevapla(db, aday, "Örneğin küçük bir veri kümesinde bunu denemiş ve sonucu karşılaştırmıştım.")
                sureler.append(time.perf_counter() - t)
            if r["tur"] == "soru":
                satir += ["", f"**Asistan (soru {r['sira']}):** {r['metin']}"]
        toplam = time.perf_counter() - t0
        g = db.scalars(select(Gorusme)).first()
        puanlar = list(db.scalars(select(PuanOnerisi).where(PuanOnerisi.gorusme_id == g.id).order_by(PuanOnerisi.id)))
        satir += ["", "## Sonuç", "", f"- Durum: {g.durum}; toplam süre: {toplam:.1f} sn (cevap başına ort. {sum(sureler)/len(sureler):.1f} sn)",
                  f"- Puanlama notu: {g.puanlama_notu}", f"- Özet (model): {g.ozet}", f"- Uyarı: {g.uyari or '-'}", "",
                  "| Kriter | Öneri | Kanıt doğrulandı | Kanıt | Gerekçe |", "|---|---|---|---|---|"]
        for p in puanlar:
            satir.append(f"| {p.kriter.ad} | {p.onerilen_puan} | {'evet' if p.kanit_dogrulandi else 'HAYIR'} | "
                         f"{p.kanit.replace('|', '/')} | {p.gerekce.replace('|', '/')} |")
        satir += ["", f"Nihai puan yazılmış kayıt sayısı: {sum(1 for p in puanlar if p.nihai_puan is not None)} (0 olmalı: nihai puanı yalnız İK yazar)."]
    return "\n".join(satir) + "\n"


def main() -> int:
    try:
        httpx.get(f"{settings.ollama_url}/api/tags", timeout=5).raise_for_status()
    except httpx.HTTPError as e:
        CIKTI.write_text("# D2 örnek görüşme (gerçek model)\n\n**ENGEL – ölçülemedi:** model sunucusuna ulaşılamadı "
                         f"({type(e).__name__}); Ollama kurulu/çalışır değil. Betik hazır: `python -m scripts.d2_gorusme_dene`.\n",
                         encoding="utf-8")
        print("ENGEL: Ollama'ya ulaşılamadı", file=sys.stderr)
        return 2
    CIKTI.write_text(asyncio.run(calistir()), encoding="utf-8")
    print(f"Yazıldı: {CIKTI}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
