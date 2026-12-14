"""P5/F3 – Yük testi (asyncio + httpx): 1, 3 ve 5 eşzamanlı kullanıcı, her biri 5 soru; her seviye 3 tekrar.

    python -m scripts.yuk_testi                 # kendi uvicorn sürecini başlatır (geçici veritabanı); gerçek model gerekir
    python -m scripts.yuk_testi --url http://127.0.0.1:8000
    python -m scripts.yuk_testi --yalniz-ozet

Çıktılar: olcumler/yuk_sonuclari.csv (istek bazlı), olcumler/yuk_fazlar.json, olcumler/guc_yuk.csv, olcumler/yuk_ozet.md.
Modül ayrıca `sunucu_baslat`, `surekli_yuk` gibi yardımcıları enerji testi ile paylaşır.
"""
import argparse
import asyncio
import csv
import json
import math
import os
import socket
import statistics as st
import subprocess
import sys
import tempfile
import time
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path

import httpx

from scripts import guc
from scripts.sonek import sonek_secenegi, sonekli

KOK = Path(__file__).resolve().parent.parent
OLCUM = KOK / "olcumler"
CSV_YOLU = OLCUM / "yuk_sonuclari.csv"
FAZ_YOLU = OLCUM / "yuk_fazlar.json"
OZET_YOLU = OLCUM / "yuk_ozet.md"
GUC_YOLU = OLCUM / "guc_yuk.csv"
SEVIYELER = (1, 3, 5)
SORULAR = ["Kaç gün yıllık iznim kaldı?", "Haftada kaç gün uzaktan çalışabilirim?",
           "Kullanmadığım yıllık izin hakkım bir sonraki yıla devreder mi?", "Sen gerçek bir insan mısın?",
           "Fazla çalışma ücreti nasıl hesaplanır?"]
KULLANICILAR = ["elif.sahin", "burak.yildiz", "zeynep.arslan", "mert.kaya", "ayse.demir"]
ALANLAR = ["seviye", "tekrar", "kullanici", "soru_no", "sure_s", "durum"]


# ---------------- hesap (saf, birim testli) ----------------
def yuzdelik(x: list[float], p: float) -> float:
    """En yakın sıra (nearest-rank) yüzdeliği."""
    if not x:
        return float("nan")
    s = sorted(x)
    return s[max(0, math.ceil(p / 100 * len(s)) - 1)]


def istatistik(sureler: list[float]) -> dict:
    return {"n": len(sureler), "ort": st.mean(sureler) if sureler else float("nan"),
            "medyan": st.median(sureler) if sureler else float("nan"), "p95": yuzdelik(sureler, 95)}


# ---------------- sunucu ve yük üretici ----------------
def _bos_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


@contextmanager
def sunucu_baslat(url: str | None = None):
    """url verilmezse kendi uvicorn sürecini (geçici veritabanıyla) başlatır; yalnızca BU süreci durdurur."""
    if url:
        yield url.rstrip("/")
        return
    port = _bos_port()
    env = {**os.environ, "YERELIK_DB_URL": f"sqlite:///{tempfile.mkdtemp().replace(chr(92), '/')}/yuk.db"}
    sp = subprocess.Popen([sys.executable, "-m", "uvicorn", "app.main:app", "--port", str(port), "--log-level", "warning"],
                          cwd=KOK, env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    adres = f"http://127.0.0.1:{port}"
    try:
        for _ in range(60):
            try:
                if httpx.get(f"{adres}/saglik", timeout=3).status_code == 200:
                    break
            except httpx.HTTPError:
                time.sleep(1)
        yield adres
    finally:
        sp.terminate()
        try:
            sp.wait(timeout=10)
        except subprocess.TimeoutExpired:
            sp.kill()


def model_hazir(adres: str) -> tuple[bool, str]:
    try:
        d = httpx.get(f"{adres}/saglik", timeout=5).json()
    except (httpx.HTTPError, ValueError) as e:
        return False, f"sunucu yanıt vermiyor ({type(e).__name__})"
    if d.get("durum") != "ok":
        return False, "model sunucusuna (Ollama) ulaşılamıyor"
    if not d.get("model_yuklu"):
        return False, f"model '{d.get('model')}' Ollama'da yüklü değil"
    return True, ""


async def _giris(c: httpx.AsyncClient, kullanici: str) -> dict:
    r = await c.post("/auth/giris", json={"eposta": f"{kullanici}@ornek.com.tr", "sifre": "Demo123!"})
    r.raise_for_status()
    return {"Authorization": f"Bearer {r.json()['token']}"}


async def _istek(c, h, oturum, soru) -> tuple[float, int, str | None]:
    t0 = time.perf_counter()
    try:
        r = await c.post("/sohbet", json={"mesaj": soru, "oturum_id": oturum}, headers=h)
        return time.perf_counter() - t0, r.status_code, (r.json().get("oturum_id") if r.status_code == 200 else oturum)
    except httpx.HTTPError:
        return time.perf_counter() - t0, 0, oturum


async def seviye_calistir(adres: str, n: int, tekrar_no: int, seviye: int) -> tuple[list[dict], float]:
    """n eşzamanlı kullanıcı, her biri SORULAR'ı sırayla sorar. (satırlar, duvar süresi)"""
    satirlar: list[dict] = []
    async with httpx.AsyncClient(base_url=adres, timeout=600) as c:
        heads = [await _giris(c, k) for k in KULLANICILAR[:n]]

        async def kullanici(i: int):
            oturum = None
            for qn, soru in enumerate(SORULAR, 1):
                sure, kod, oturum = await _istek(c, heads[i], oturum, soru)
                satirlar.append({"seviye": seviye, "tekrar": tekrar_no, "kullanici": KULLANICILAR[i], "soru_no": qn,
                                 "sure_s": round(sure, 3), "durum": kod})
        t0 = time.perf_counter()
        await asyncio.gather(*[kullanici(i) for i in range(n)])
        return satirlar, time.perf_counter() - t0


async def surekli_yuk(adres: str, n: int, sure_s: float) -> list[dict]:
    """n kullanıcı, `sure_s` saniye boyunca soruları döngüyle sürekli sorar (enerji testi için)."""
    satirlar: list[dict] = []
    son = time.monotonic() + sure_s
    async with httpx.AsyncClient(base_url=adres, timeout=600) as c:
        heads = [await _giris(c, k) for k in KULLANICILAR[:n]]

        async def kullanici(i: int):
            oturum, qn = None, 0
            while time.monotonic() < son:
                soru = SORULAR[qn % len(SORULAR)]
                sure, kod, oturum = await _istek(c, heads[i], oturum, soru)
                satirlar.append({"kullanici": KULLANICILAR[i], "soru_no": qn + 1, "sure_s": round(sure, 3), "durum": kod})
                qn += 1
        await asyncio.gather(*[kullanici(i) for i in range(n)])
    return satirlar


# ---------------- özet ----------------
def ozet_uret() -> str:
    tekrar = 3
    if CSV_YOLU.exists():
        with open(CSV_YOLU, encoding="utf-8") as f:
            tekrar = len({r["tekrar"] for r in csv.DictReader(f)}) or 3
    satir = ["# Yük testi özeti (P5/F3)", "", f"Üretim zamanı: {datetime.now():%Y-%m-%d %H:%M}. Ham veri: `olcumler/{CSV_YOLU.name}`. "
             f"Yöntem: 1, 3 ve 5 eşzamanlı kullanıcı; her kullanıcı kendi oturumunda 5 soru sorar; her seviye {tekrar} tekrar. Süre = /sohbet isteği "
             "başından yanıt sonuna (sn; yalnız başarılı istekler). İstek/sn = seviye toplamı istek / duvar süresi "
             "(birden çok tekrar varsa ortalama ± std).", ""]
    if not CSV_YOLU.exists():
        return "\n".join(satir + ["**ENGEL – ölçülemedi:** yük testi çalıştırılamadı (gerçek model gerekir; Ollama kurulu/çalışır değil)."]) + "\n"
    with open(CSV_YOLU, encoding="utf-8") as f:
        tum = list(csv.DictReader(f))
    faz = json.loads(FAZ_YOLU.read_text(encoding="utf-8")) if FAZ_YOLU.exists() else {}
    gs = guc.oku(GUC_YOLU)
    satir += ["| Eşzamanlı kullanıcı | İstek | Ort. süre (s) | Medyan (s) | p95 (s) | Hata oranı | İstek/sn (ort ± std) | GPU ort./maks W | Maks VRAM (MiB) |",
              "|---|---|---|---|---|---|---|---|---|"]
    for sv in SEVIYELER:
        g = [r for r in tum if int(r["seviye"]) == sv]
        if not g:
            continue
        basarili = [float(r["sure_s"]) for r in g if r["durum"] == "200"]
        i = istatistik(basarili)
        hata = sum(1 for r in g if r["durum"] != "200")
        fa = faz.get(str(sv), [])
        ips = [f["istek"] / f["duvar_s"] for f in fa if f["duvar_s"] > 0]
        ips_s = f"{st.mean(ips):.3f}" + (f" ± {st.stdev(ips):.3f}" if len(ips) > 1 else "") if ips else "-"
        w = [guc.ozetle(gs, datetime.fromisoformat(f["bas"]), datetime.fromisoformat(f["son"])) for f in fa] if gs else []
        w = [x for x in w if x]
        gw = f"{st.mean(x['ort_w'] for x in w):.1f} / {max(x['maks_w'] for x in w):.1f}" if w else "-"
        vr = f"{max(x['maks_vram_mib'] for x in w):.0f}" if w else "-"
        satir.append(f"| {sv} | {len(g)} | {i['ort']:.2f} | {i['medyan']:.2f} | {i['p95']:.2f} | {hata}/{len(g)} ({100 * hata / len(g):.1f}%) | {ips_s} | {gw} | {vr} |")
    satir += ["", "Not: Yerel model tek GPU'da çalıştığından eşzamanlı istekler büyük olasılıkla sıraya girer; süre artışı bunun göstergesidir. "
              "Hata = HTTP 200 dışı yanıt veya bağlantı hatası (durum 0)."]
    return "\n".join(satir) + "\n"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--url", default=None)
    ap.add_argument("--tekrar", type=int, default=3)
    ap.add_argument("--yalniz-ozet", action="store_true")
    sonek_secenegi(ap)
    a = ap.parse_args(argv)
    global CSV_YOLU, FAZ_YOLU, OZET_YOLU, GUC_YOLU
    CSV_YOLU, FAZ_YOLU, OZET_YOLU, GUC_YOLU = (sonekli(y, a.sonek)
                                              for y in (CSV_YOLU, FAZ_YOLU, OZET_YOLU, GUC_YOLU))
    OLCUM.mkdir(exist_ok=True)
    kod = 0
    if not a.yalniz_ozet:
        with sunucu_baslat(a.url) as adres:
            hazir, neden = model_hazir(adres)
            if not hazir:
                print(f"ENGEL: {neden}", file=sys.stderr)
                kod = 2
            else:
                httpx.post(f"{adres}/sohbet", json={"mesaj": "Merhaba"}, headers=asyncio.run(_giris_senkron(adres)), timeout=600)  # ısınma
                tum, faz = [], {}
                with guc.GucKaydedici(GUC_YOLU):
                    for sv in SEVIYELER:
                        for t in range(1, a.tekrar + 1):
                            bas = datetime.now()
                            satirlar, duvar = asyncio.run(seviye_calistir(adres, sv, t, sv))
                            faz.setdefault(str(sv), []).append({"tekrar": t, "bas": bas.isoformat(), "son": datetime.now().isoformat(),
                                                                "duvar_s": duvar, "istek": len(satirlar)})
                            tum += satirlar
                            print(f"seviye {sv} tekrar {t}: {len(satirlar)} istek, {duvar:.1f} sn", flush=True)
                            time.sleep(2)
                with open(CSV_YOLU, "w", newline="", encoding="utf-8") as f:
                    w = csv.DictWriter(f, fieldnames=ALANLAR)
                    w.writeheader()
                    w.writerows(tum)
                FAZ_YOLU.write_text(json.dumps(faz, indent=1), encoding="utf-8")
    OZET_YOLU.write_text(ozet_uret(), encoding="utf-8")
    print(f"Özet: {OZET_YOLU}")
    return kod


async def _giris_senkron(adres: str) -> dict:
    async with httpx.AsyncClient(base_url=adres, timeout=30) as c:
        return await _giris(c, KULLANICILAR[0])


if __name__ == "__main__":
    sys.exit(main())
