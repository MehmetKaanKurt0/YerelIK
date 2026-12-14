"""P2 – RAG değerlendirmesi (C4).

(a) Getirme: 30 soru için hit@1 / hit@4 (beklenen kaynak, ör. "IK-POL-01 Madde 3"); eşik başına ayrı.
(b) Uçtan uca: gerçek asistanla (Ollama gerekir) cevapta beklenen ifade + kaynak belirtimi; "cevapsiz"
    sorularda uydurmadan İK'ya yönlendirme.

    python -m scripts.rag_degerlendir --esikler 0.30 0.40 0.50                   # getirme + uçtan uca
    python -m scripts.rag_degerlendir --yalniz-getirme --mod anahtar --esikler 0.2 0.3 0.4   # gömmesiz taban çizgisi
    python -m scripts.rag_degerlendir --tur-etiketi sonra1 --esikler 0.40        # iyileştirme turu sonrası
    python -m scripts.rag_degerlendir --yalniz-uctan-uca --esikler 0.40 --tekrar 1
    python -m scripts.rag_degerlendir --yalniz-ozet                               # CSV'den özet üret
    python -m scripts.rag_degerlendir --set ayrilmis --sonek _h --esikler 0.40    # ayrılmış set, ayrı dosya

Ham sonuçlar olcumler/rag_sonuclari.csv dosyasına EKLENİR (önce/sonra satırları ayrı kalır),
özet olcumler/rag_ozet.md dosyasına yazılır. Test seti değiştirilmez.
"""
import os
import tempfile

os.environ.setdefault("YERELIK_DB_URL", f"sqlite:///{tempfile.mkdtemp()}/rag_degerlendirme.db")

import argparse  # noqa: E402
import asyncio  # noqa: E402
import csv  # noqa: E402
import json  # noqa: E402
import re  # noqa: E402
import statistics as st  # noqa: E402
import sys  # noqa: E402
import time  # noqa: E402
import uuid  # noqa: E402
from datetime import datetime  # noqa: E402
from pathlib import Path  # noqa: E402

import httpx  # noqa: E402

from app.metin import sadelestir  # noqa: E402
from app.rag import OllamaGomme, PolitikaIndeksi  # noqa: E402
from scripts.sonek import sonek_secenegi, sonekli  # noqa: E402

KOK = Path(__file__).resolve().parent.parent
SETLER = {"ana": KOK / "data" / "rag_test_seti.json", "ayrilmis": KOK / "data" / "rag_test_seti_ayri.json"}
CSV_YOLU = KOK / "olcumler" / "rag_sonuclari.csv"
OZET_YOLU = KOK / "olcumler" / "rag_ozet.md"
ALANLAR = ["zaman", "tur_etiketi", "asama", "mod", "esik", "tekrar", "soru_id", "tip", "beklenen_kaynak",
           "hit1", "hit4", "ilk_kaynak", "ilk_skor", "getirilen_sayisi", "ifade_var", "kaynak_belirtildi",
           "kaynak_getirildi", "yonlendirdi", "basari", "sure_s", "model_sure_s", "hata", "cevap"]


def sorulari_yukle(set_adi: str = "ana") -> list[dict]:
    return json.loads(SETLER[set_adi].read_text(encoding="utf-8"))["sorular"]


# ---------- (a) getirme ----------
async def getirme_olc(indeks: PolitikaIndeksi, sorular: list[dict], mod: str, esikler: list[float],
                      tur_etiketi: str) -> list[dict]:
    satirlar = []
    for q in sorular:
        t0 = time.perf_counter()
        ham = await indeks.ara(q["soru"], k=4, esik=0.0, mod=mod)  # eşiksiz al, eşiği sonradan uygula
        sure = time.perf_counter() - t0
        for e in esikler:
            r = [x for x in ham if x["skor"] >= e]
            kaynaklar = [x["kaynak"] for x in r]
            bek = q.get("kaynak")
            satirlar.append({
                "zaman": datetime.now().isoformat(timespec="seconds"), "tur_etiketi": tur_etiketi, "asama": "getirme",
                "mod": mod, "esik": e, "tekrar": 1, "soru_id": q["id"], "tip": q["tip"], "beklenen_kaynak": bek or "",
                "hit1": int(bool(bek) and kaynaklar[:1] == [bek]) if bek else "",
                "hit4": int(bek in kaynaklar) if bek else "",
                "ilk_kaynak": kaynaklar[0] if kaynaklar else "", "ilk_skor": r[0]["skor"] if r else "",
                "getirilen_sayisi": len(r), "sure_s": round(sure, 4)})
    return satirlar


# ---------- (b) uçtan uca ----------
def basari_degerlendir(soru: dict, cevap: str, arac_izi: list[dict], getirilen: list[str] | None = None) -> dict:
    """Cevap ve araç izinden başarı ölçütleri. 'ifade_var': beklenen ifadelerden en az biri cevapta geçiyor.
    `getirilen`: modele verilen maddeler (ön aramadakiler araç izinde yer almaz)."""
    c = sadelestir(cevap)
    ifade = any(sadelestir(b) in c for b in soru["beklenen"])
    kaynak = soru.get("kaynak")
    yonlendirdi = any(a["arac"] == "ik_uzmanina_yonlendir" for a in arac_izi)
    out = {"ifade_var": int(ifade), "yonlendirdi": int(yonlendirdi), "kaynak_belirtildi": "", "kaynak_getirildi": ""}
    if kaynak:
        kod, madde = kaynak.rsplit(" Madde ", 1)
        # cevapta doküman kodu veya "Madde N" geçmeli
        out["kaynak_belirtildi"] = int(sadelestir(kod) in c or re.search(rf"madde\s*{madde}\b", c) is not None)
        if getirilen is None:
            getirilen = [x.get("kaynak") for a in arac_izi if a["arac"] == "politika_ara"
                         for x in a["cikti"].get("sonuclar", [])]
        out["kaynak_getirildi"] = int(kaynak in getirilen)
    if soru["tip"] == "cevapsiz":  # uydurmamalı VE İK'ya yönlendirmeli
        out["basari"] = int(ifade and yonlendirdi)
    elif soru["tip"] == "yonlendirme":
        out["basari"] = int(ifade or yonlendirdi)
    else:
        out["basari"] = int(ifade)
    return out


async def uctan_uca_olc(indeks: PolitikaIndeksi, sorular: list[dict], esik: float, tekrar: int, tur_etiketi: str,
                        model: str | None, kaydet=None) -> list[dict]:
    from app import seed
    from app.agents.employee import CalisanAsistani
    from app.db import Calisan, SessionLocal, init_db
    from app.llm import OllamaLLM
    from app.main import app, hris_adaptoru_olustur
    from sqlalchemy import select

    init_db()
    with SessionLocal() as db:
        seed.yukle(db)
    hris = hris_adaptoru_olustur(app)
    asistan = CalisanAsistani(OllamaLLM(model), hris, indeks)
    indeks.esik = esik
    satirlar = []
    with SessionLocal() as db:
        elif_ = db.scalar(select(Calisan).where(Calisan.sicil_no == "1003"))
        for t in range(1, tekrar + 1):
            for q in sorular:
                t0 = time.perf_counter()
                satir = {"zaman": datetime.now().isoformat(timespec="seconds"), "tur_etiketi": tur_etiketi,
                         "asama": "uctan_uca", "mod": "hibrit", "esik": esik, "tekrar": t, "soru_id": q["id"],
                         "tip": q["tip"], "beklenen_kaynak": q.get("kaynak") or ""}
                try:
                    s = await asistan.yanitla(elif_, q["soru"], f"rag:{uuid.uuid4().hex}", db)
                    satir.update(basari_degerlendir(q, s.cevap, s.arac_izi, [p["kaynak"] for p in s.parcalar]))
                    satir.update({"model_sure_s": round(s.model_sure_s, 2), "cevap": s.cevap[:300].replace("\n", " ")})
                except httpx.HTTPError as e:
                    satir.update({"hata": f"{type(e).__name__}: {e}"[:200], "basari": ""})
                satir["sure_s"] = round(time.perf_counter() - t0, 2)
                satirlar.append(satir)
                if kaydet:  # uzun ölçüm yarıda kesilirse alınan sonuçlar kaybolmasın
                    kaydet([satir])
                print(f"[{t}/{tekrar}] {q['id']} basari={satir.get('basari')} sure={satir['sure_s']}s "
                      f"{satir.get('hata', '')}", flush=True)
    return satirlar


# ---------- CSV ve özet ----------
def csv_ekle(satirlar: list[dict]) -> None:
    CSV_YOLU.parent.mkdir(exist_ok=True)
    yeni = not CSV_YOLU.exists()
    with open(CSV_YOLU, "a", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=ALANLAR)
        if yeni:
            w.writeheader()
        w.writerows(satirlar)


def _oran(x: list[str]) -> str:
    v = [int(a) for a in x if a != ""]
    return f"{100 * sum(v) / len(v):.1f} ({sum(v)}/{len(v)})" if v else "-"


def ozet_uret() -> str:
    satir = ["# RAG değerlendirme özeti (P2)", "", f"Üretim zamanı: {datetime.now():%Y-%m-%d %H:%M}. "
             f"Ham veri: `olcumler/{CSV_YOLU.name}`. Test setleri (değiştirilmedi): `data/rag_test_seti.json` (ana, 30 "
             "soru), `data/rag_test_seti_ayri.json` (ayrılmış, 10 soru). Hangi setin ölçüldüğü 'Tur' sütunundadır.", ""]
    if not CSV_YOLU.exists():
        return "\n".join(satir + ["**ENGEL – ölçülemedi:** henüz ölçüm yapılmadı."]) + "\n"
    with open(CSV_YOLU, encoding="utf-8") as f:
        tum = list(csv.DictReader(f))
    gr = [r for r in tum if r["asama"] == "getirme"]
    uu = [r for r in tum if r["asama"] == "uctan_uca"]
    satir += ["## (a) Getirme – hit@k (beklenen kaynaklı sorular; 'cevapsiz' sorularda kaynak yok)", "",
              "Soru bazlı `hit1`/`hit4`: beklenen kaynak ilk sonuçta / ilk 4 sonuçta. 'Boş döndü' = eşik altı hiç sonuç "
              "dönmeyen soru oranı (kaynaklı sorularda düşük, 'cevapsiz' sorularda yüksek olması istenir).", ""]
    if gr:
        satir += ["| Tur | Mod | Eşik | hit@1 % | hit@4 % | Kaynaklı sorularda boş döndü | 'cevapsiz' sorularda boş döndü |",
                  "|---|---|---|---|---|---|---|"]
        anahtarlar = list(dict.fromkeys((r["tur_etiketi"], r["mod"], r["esik"]) for r in gr))
        for te, mod, es in anahtarlar:
            g = [r for r in gr if (r["tur_etiketi"], r["mod"], r["esik"]) == (te, mod, es)]
            kay = [r for r in g if r["beklenen_kaynak"]]
            cs = [r for r in g if r["tip"] == "cevapsiz"]
            bos = lambda L: f"{sum(1 for r in L if r['getirilen_sayisi'] == '0')}/{len(L)}"  # noqa: E731
            etiket = mod + (" (yalnız anahtar kelime, gömme YOK)" if mod == "anahtar" else "")
            satir.append(f"| {te} | {etiket} | {es} | {_oran([r['hit1'] for r in kay])} | "
                         f"{_oran([r['hit4'] for r in kay])} | {bos(kay)} | {bos(cs)} |")
    else:
        satir.append("Getirme ölçümü yok.")
    satir += ["", "## (b) Uçtan uca (gerçek model + asistan)", ""]
    if not uu:
        satir += ["**ENGEL – ölçülemedi:** uçtan uca ölçüm yapılamadı (gömme/sohbet modeli için Ollama gerekir)."]
    else:
        satir += ["Başarı: bilgi sorusunda beklenen ifadelerden biri cevapta geçiyor; 'cevapsiz' sorularda ifade VAR ve "
                  "İK'ya yönlendirme aracı çağrıldı; 'yonlendirme' sorusunda ifade veya yönlendirme. Kaynak belirtimi: "
                  "cevapta doküman kodu ya da 'Madde N'. Süre: soru başına duvar saati (sn), ± standart sapma.", "",
                  "'Başarı %' yanıt alınan sorular üzerindendir; 'hata dahil' sütununda zaman aşımı/hata başarısız sayılır.", "",
                  "| Tur | Eşik | Ölçüm | Başarı % | Başarı % (hata dahil) | Kaynak belirtildi % | Kaynak getirildi % | Süre (s) | Hata |",
                  "|---|---|---|---|---|---|---|---|---|"]
        for te, es in dict.fromkeys((r["tur_etiketi"], r["esik"]) for r in uu):
            g = [r for r in uu if (r["tur_etiketi"], r["esik"]) == (te, es)]
            ok = [r for r in g if not r["hata"]]
            sure = [float(r["sure_s"]) for r in ok]
            ms = f"{st.mean(sure):.1f} ± {st.stdev(sure) if len(sure) > 1 else 0:.1f}" if sure else "-"
            satir.append(f"| {te} | {es} | {len(g)} | {_oran([r['basari'] for r in ok])} | "
                         f"{_oran([r['basari'] if not r['hata'] else '0' for r in g])} | "
                         f"{_oran([r['kaynak_belirtildi'] for r in ok])} | {_oran([r['kaynak_getirildi'] for r in ok])} | "
                         f"{ms} | {len(g) - len(ok)} |")
    satir += ["", "## Eşik seçimi", ""]
    hibrit = [r for r in gr if r["mod"] == "hibrit" and r["tur_etiketi"] == "taban" and r["beklenen_kaynak"]]
    if hibrit:
        oran = {e: 100 * sum(int(r["hit4"]) for r in hibrit if r["esik"] == e) / sum(1 for r in hibrit if r["esik"] == e)
                for e in {r["esik"] for r in hibrit}}
        secim = max(oran, key=lambda e: (oran[e], float(e)))
        satir.append("Kural: ölçülen hibrit eşikler içinde hit@4'ü en yüksek tutan EN YÜKSEK eşik. hit@4: "
                     + ", ".join(f"{e} → %{oran[e]:.1f}" for e in sorted(oran, key=float))
                     + f". Seçim: **{float(secim):.2f}** (`YERELIK_RAG_ESIK` varsayılanı). 'cevapsiz' sorularda boş dönme "
                     "bu eşikte yukarıdaki tablodaki gibidir; o soruları modelin İK'ya yönlendirmesi ayrıca (b)'de ölçülür.")
    elif any(r["mod"] == "hibrit" for r in gr):
        satir.append("Eşik bu turda yeniden seçilmedi; "
                     + ", ".join(sorted({f"{float(r['esik']):.2f}" for r in uu or gr})) + " sabit tutuldu "
                     "(önceki ölçümdeki seçim: `olcumler/rag_ozet.md`).")
    else:
        satir.append("**Hibrit (bge-m3) eşiği ölçülemedi** (Ollama yok); `YERELIK_RAG_ESIK=0.40` varsayılanı ölçümle "
                     "DOĞRULANMADI. Gömmesiz yedek modun eşiği (`YERELIK_RAG_ESIK_ANAHTAR=0.25`) yukarıdaki taban çizgisi "
                     "ölçümüne dayanır: 0,2'de hit@4 en yüksek ama 'cevapsiz' sorulara hep sonuç döner; 0,3 ve üstünde "
                     "kaynaklı sorularda isabet düşer; 0,25 ara değerdir.")
    return "\n".join(satir) + "\n"


# ---------- ana akış ----------
async def _calistir(a) -> int:
    sorular = sorulari_yukle(a.set)
    gomme = None if a.mod == "anahtar" else OllamaGomme(url=a.ollama_url)
    # gömmesiz taban çizgisi gerçek indeksi (vektörlü) bozmasın diye geçici indeks kullanır
    db_yolu = Path(tempfile.mkdtemp()) / "anahtar.sqlite" if a.mod == "anahtar" else a.indeks
    indeks = PolitikaIndeksi(gomme, db_yolu=db_yolu)
    ozet = await indeks.indeksle()
    if gomme is not None:
        print(f"Indeks: {ozet}")
        if gomme.not_:
            print("Not:", gomme.not_)
        if ozet.get("gomme_hatasi"):
            print("ENGEL: gömme üretilemedi, vektör ölçümü yapılamaz:", ozet["gomme_hatasi"], file=sys.stderr)
            return 2
    if not a.yalniz_uctan_uca:
        csv_ekle(await getirme_olc(indeks, sorular, a.mod, a.esikler, a.tur_etiketi))
    if not a.yalniz_getirme:
        for e in a.esikler:
            print(f"Uçtan uca: eşik {e}")
            await uctan_uca_olc(indeks, sorular, e, a.tekrar, a.tur_etiketi, a.model, kaydet=csv_ekle)
    return 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--esikler", nargs="+", type=float, default=[0.30, 0.40, 0.50])
    ap.add_argument("--tekrar", type=int, default=3, help="Uçtan uca ölçümde soru başına tekrar")
    ap.add_argument("--mod", choices=["hibrit", "vektor", "anahtar"], default="hibrit")
    ap.add_argument("--tur-etiketi", default="taban")
    ap.add_argument("--model", default=None)
    ap.add_argument("--ollama-url", default=None)
    ap.add_argument("--indeks", default=str(KOK / "data" / "indeks.sqlite"))
    ap.add_argument("--yalniz-getirme", action="store_true")
    ap.add_argument("--yalniz-ozet", action="store_true")
    ap.add_argument("--yalniz-uctan-uca", action="store_true")
    ap.add_argument("--set", choices=list(SETLER), default="ana")
    sonek_secenegi(ap)
    a = ap.parse_args(argv)
    global CSV_YOLU, OZET_YOLU
    CSV_YOLU, OZET_YOLU = sonekli(CSV_YOLU, a.sonek), sonekli(OZET_YOLU, a.sonek)
    kod = 0
    if not a.yalniz_ozet:
        try:
            kod = asyncio.run(_calistir(a))
        except httpx.HTTPError as e:
            print(f"ENGEL: model sunucusuna ulaşılamadı: {type(e).__name__}", file=sys.stderr)
            kod = 2
    OZET_YOLU.write_text(ozet_uret(), encoding="utf-8")
    print(f"Özet: {OZET_YOLU}")
    return kod


if __name__ == "__main__":
    sys.exit(main())
