"""Politika dokümanları için hibrit (vektör + anahtar kelime) arama – RAG (P2).

- Dokümanlar `## Madde N – Başlık` başlıklarına göre parçalanır; her parça kaynağını ("IK-POL-01 Madde 9") taşır.
- Gömme Ollama /api/embed (bge-m3) ile üretilir; vektörler SQLite'ta BLOB olarak tutulur.
- Dosya özeti (SHA-256) değişmediyse yeniden gömme yapılmaz.
- Skor = 0,7 × kosinüs + 0,3 × anahtar kelime skoru; eşik altındaki sonuçlar döndürülmez.
- Gömme servisine ulaşılamazsa arama yalnız anahtar kelimeyle sürer (vektörsüz parçalar da aranabilir).
"""
import hashlib
import logging
import math
import re
import sqlite3
from dataclasses import dataclass
from pathlib import Path
from typing import Awaitable, Callable

import httpx
import numpy as np

from .config import settings
from .metin import kelimeler

log = logging.getLogger("yerelik.rag")

Gomme = Callable[[list[str]], Awaitable[list[list[float]]]]

_DOKUMAN_KODU = re.compile(r"Doküman kodu:\s*([A-Za-z0-9][A-Za-z0-9-]*)")
_BASLIK = re.compile(r"^#\s+(.+?)\s*$", re.MULTILINE)
_MADDE = re.compile(r"^##\s+Madde\s+(\d+)\s*[–—-]\s*(.+?)\s*$", re.MULTILINE)

_DURAK = {"ve", "veya", "ile", "bir", "bu", "su", "o", "icin", "mi", "mu", "ne", "nasil", "nedir", "kac", "kadar",
          "var", "yok", "olur", "olarak", "da", "de", "ben", "benim", "bana", "miyim", "musunuz", "gibi", "ki",
          "ya", "en", "cok", "daha", "her", "ama", "fakat", "ise", "midir", "mudur", "olan", "olarak", "icin"}

AGIRLIK_VEKTOR = 0.7


@dataclass
class Parca:
    dosya: str
    dokuman_kodu: str
    dokuman_baslik: str
    madde_no: int
    baslik: str
    metin: str

    @property
    def kaynak(self) -> str:
        return f"{self.dokuman_kodu} Madde {self.madde_no}"

    @property
    def gomme_metni(self) -> str:
        return f"{self.dokuman_baslik} – Madde {self.madde_no}: {self.baslik}\n{self.metin}"


def parcala(icerik: str, dosya: str = "") -> list[Parca]:
    """Markdown doküman → madde parçaları. Doküman kodu yoksa dosya adından türetilir."""
    kod = _DOKUMAN_KODU.search(icerik)
    kod = kod.group(1) if kod else Path(dosya).stem.upper()
    baslik = _BASLIK.search(icerik)
    dok_baslik = baslik.group(1) if baslik else Path(dosya).stem
    eslesmeler = list(_MADDE.finditer(icerik))
    parcalar = []
    for i, m in enumerate(eslesmeler):
        bitis = eslesmeler[i + 1].start() if i + 1 < len(eslesmeler) else len(icerik)
        govde = icerik[m.end():bitis].strip()
        if govde:
            parcalar.append(Parca(dosya, kod, dok_baslik, int(m.group(1)), m.group(2), govde))
    return parcalar


def _govde_gecerli_mi(icerik: str) -> bool:
    return bool(_DOKUMAN_KODU.search(icerik)) and bool(parcala(icerik, "x.md"))


def _kok(kelime: str) -> str:
    """Türkçe eklerin etkisini azaltmak için basit kök: ilk 5 karakter."""
    return kelime[:5]


def _kok_kumesi(metin: str) -> set[str]:
    return {_kok(k) for k in kelimeler(metin) if len(k) >= 3 and k not in _DURAK}


class OllamaGomme:
    """Ollama /api/embed istemcisi. Varsayılan olarak CPU'da çalışır (num_gpu=0) ki VRAM sohbet modeline kalsın."""

    def __init__(self, model: str | None = None, url: str | None = None, cpu: bool = True):
        self.model = model or settings.embed_model
        self.url = (url or settings.ollama_url).rstrip("/")
        self.cpu = cpu
        self.not_ = ""

    async def __call__(self, metinler: list[str]) -> list[list[float]]:
        cikti: list[list[float]] = []
        async with httpx.AsyncClient(timeout=180) as c:
            for i in range(0, len(metinler), 16):
                govde = {"model": self.model, "input": metinler[i:i + 16]}
                if self.cpu:
                    govde["options"] = {"num_gpu": 0}
                r = await c.post(f"{self.url}/api/embed", json=govde)
                if r.status_code >= 400 and self.cpu:  # CPU modu olmadı: normal çağrıya dön ve not et
                    self.cpu = False
                    self.not_ = f"num_gpu=0 reddedildi (HTTP {r.status_code}); gömme normal modda çalışıyor"
                    govde.pop("options")
                    r = await c.post(f"{self.url}/api/embed", json=govde)
                r.raise_for_status()
                cikti += r.json()["embeddings"]
        return cikti


def _normalle(v) -> np.ndarray:
    a = np.asarray(v, dtype=np.float32)
    n = np.linalg.norm(a)
    return a / n if n else a


class PolitikaIndeksi:
    def __init__(self, gomme: Gomme | None, klasor: str | Path | None = None, db_yolu: str | Path | None = None,
                 esik: float | None = None, k: int | None = None, model_adi: str | None = None):
        self.gomme = gomme
        self.klasor = Path(klasor or settings.politika_dizini)
        self.db_yolu = Path(db_yolu or settings.indeks_yolu)
        self.esik = settings.rag_esik if esik is None else esik
        self.k = k or settings.rag_k
        self.model_adi = model_adi or settings.embed_model
        self._parcalar: list[Parca] = []
        self._matris: np.ndarray | None = None  # (n, d) – vektörü olmayan satırlar sıfır
        self._vektorlu: np.ndarray = np.zeros(0, dtype=bool)
        self._df: dict[str, int] = {}
        self._kokler: list[set[str]] = []
        self.son_indeksleme: dict = {}

    # ---------- depolama ----------
    def _baglan(self) -> sqlite3.Connection:
        self.db_yolu.parent.mkdir(parents=True, exist_ok=True)
        con = sqlite3.connect(self.db_yolu)
        con.executescript("""
            CREATE TABLE IF NOT EXISTS meta (anahtar TEXT PRIMARY KEY, deger TEXT);
            CREATE TABLE IF NOT EXISTS dosya (ad TEXT PRIMARY KEY, hash TEXT, gomulu INTEGER);
            CREATE TABLE IF NOT EXISTS parca (id INTEGER PRIMARY KEY, dosya TEXT, kaynak TEXT, dokuman_kodu TEXT,
                dokuman_baslik TEXT, madde_no INTEGER, baslik TEXT, metin TEXT, vektor BLOB);
        """)
        return con

    async def indeksle(self, zorla: bool = False) -> dict:
        """Klasördeki .md dosyalarını indeksler. Değişmeyen dosyalar için yeniden gömme yapılmaz."""
        con = self._baglan()
        try:
            onceki = con.execute("SELECT deger FROM meta WHERE anahtar='gomme_modeli'").fetchone()
            if onceki and onceki[0] != self.model_adi:
                zorla = True  # farklı gömme modeli → vektörler uyumsuz
            con.execute("INSERT OR REPLACE INTO meta VALUES ('gomme_modeli', ?)", (self.model_adi,))
            dosyalar = {p.name: p for p in sorted(self.klasor.glob("*.md"))}
            kayitli = {a: (h, g) for a, h, g in con.execute("SELECT ad, hash, gomulu FROM dosya")}
            ozet = {"dosya": len(dosyalar), "yeniden_gomulen_dosya": 0, "gomulen_parca": 0, "atlanan_dosya": 0,
                    "gomme_hatasi": None}
            for ad in set(kayitli) - set(dosyalar):  # silinmiş dosyalar
                con.execute("DELETE FROM parca WHERE dosya=?", (ad,))
                con.execute("DELETE FROM dosya WHERE ad=?", (ad,))
            for ad, yol in dosyalar.items():
                ham = yol.read_bytes()
                h = hashlib.sha256(ham).hexdigest()
                if not zorla and ad in kayitli and kayitli[ad][0] == h and kayitli[ad][1]:
                    ozet["atlanan_dosya"] += 1
                    continue
                parcalar = parcala(ham.decode("utf-8"), ad)
                vektorler: list = [None] * len(parcalar)
                if self.gomme is not None and parcalar:
                    try:
                        gom = await self.gomme([p.gomme_metni for p in parcalar])
                        vektorler = [_normalle(v).tobytes() for v in gom]
                        ozet["gomulen_parca"] += len(parcalar)
                    except (httpx.HTTPError, KeyError, ValueError) as e:
                        ozet["gomme_hatasi"] = f"{type(e).__name__}: {e}"
                        log.warning("Gömme üretilemedi (%s); %s yalnız anahtar kelimeyle aranabilir", e, ad)
                gomulu = int(all(v is not None for v in vektorler)) if parcalar else 1
                con.execute("DELETE FROM parca WHERE dosya=?", (ad,))
                con.executemany(
                    "INSERT INTO parca (dosya, kaynak, dokuman_kodu, dokuman_baslik, madde_no, baslik, metin, vektor)"
                    " VALUES (?,?,?,?,?,?,?,?)",
                    [(p.dosya, p.kaynak, p.dokuman_kodu, p.dokuman_baslik, p.madde_no, p.baslik, p.metin, v)
                     for p, v in zip(parcalar, vektorler)])
                con.execute("INSERT OR REPLACE INTO dosya VALUES (?,?,?)", (ad, h, gomulu))
                ozet["yeniden_gomulen_dosya"] += 1
            con.commit()
        finally:
            con.close()
        self.yukle()
        ozet["parca"] = len(self._parcalar)
        self.son_indeksleme = ozet
        return ozet

    def yukle(self) -> None:
        con = self._baglan()
        try:
            satirlar = con.execute("SELECT dosya, dokuman_kodu, dokuman_baslik, madde_no, baslik, metin, vektor "
                                   "FROM parca ORDER BY dokuman_kodu, madde_no").fetchall()
        finally:
            con.close()
        self._parcalar = [Parca(*s[:6]) for s in satirlar]
        boyut = next((len(s[6]) // 4 for s in satirlar if s[6]), 0)
        self._vektorlu = np.array([bool(s[6]) and len(s[6]) // 4 == boyut for s in satirlar], dtype=bool)
        self._matris = (np.vstack([np.frombuffer(s[6], dtype=np.float32) if v else np.zeros(boyut, dtype=np.float32)
                                   for s, v in zip(satirlar, self._vektorlu)]) if boyut else None)
        self._kokler = [_kok_kumesi(f"{p.baslik} {p.metin}") for p in self._parcalar]
        self._df = {}
        for ks in self._kokler:
            for t in ks:
                self._df[t] = self._df.get(t, 0) + 1

    # ---------- arama ----------
    def _anahtar_skorlari(self, sorgu: str) -> np.ndarray:
        n = len(self._parcalar)
        q = _kok_kumesi(sorgu)
        if not q or not n:
            return np.zeros(n, dtype=np.float32)
        idf = {t: math.log((n + 1) / (self._df.get(t, 0) + 1)) + 1 for t in q}
        toplam = sum(idf.values())
        return np.array([sum(idf[t] for t in q if t in ks) / toplam for ks in self._kokler], dtype=np.float32)

    async def ara(self, sorgu: str, k: int | None = None, esik: float | None = None, mod: str = "hibrit") -> list[dict]:
        """mod: 'hibrit' (varsayılan) | 'vektor' | 'anahtar'. Eşik altı sonuç döndürülmez."""
        if not self._parcalar:
            self.yukle()
        if not self._parcalar or not (sorgu or "").strip():
            return []
        k = k or self.k
        kw = self._anahtar_skorlari(sorgu)
        cos = None
        if mod != "anahtar" and self.gomme is not None and self._matris is not None and self._vektorlu.any():
            try:
                qv = _normalle((await self.gomme([sorgu]))[0])
                if qv.shape[0] == self._matris.shape[1]:
                    cos = np.clip(self._matris @ qv, 0.0, 1.0)
                    cos = np.where(self._vektorlu, cos, 0.0)
            except (httpx.HTTPError, KeyError, ValueError, IndexError) as e:
                log.warning("Sorgu gömmesi alınamadı (%s); anahtar kelime aramasına dönüldü", e)
        if mod == "vektor" and cos is not None:
            skor = cos
        elif cos is not None:
            skor = AGIRLIK_VEKTOR * cos + (1 - AGIRLIK_VEKTOR) * kw
        else:
            skor = kw  # gömme yok: yalnız anahtar kelime (skor ölçeği farklı → ayrı varsayılan eşik)
            if esik is None:
                esik = settings.rag_esik_anahtar
        if esik is None:
            esik = self.esik
        sira = np.argsort(-skor)[:k]
        return [{"kaynak": self._parcalar[i].kaynak, "baslik": self._parcalar[i].baslik,
                 "metin": self._parcalar[i].metin, "skor": round(float(skor[i]), 4)}
                for i in sira if skor[i] >= esik]

    @property
    def parca_sayisi(self) -> int:
        return len(self._parcalar)


def doc_gecerli(icerik: str) -> bool:
    return _govde_gecerli_mi(icerik)
