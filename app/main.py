"""YerelİK – FastAPI uygulaması (API geçidi)."""
import logging
import re
import uuid
from contextlib import asynccontextmanager
from pathlib import Path

import httpx
from fastapi import Depends, FastAPI, HTTPException, Request
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.orm import Session

from . import audit, giris_siniri, seed
from .agents.employee import CalisanAsistani
from .aday_api import router as aday_router
from .agents.candidate import AdayGorusmeAsistani
from .auth import aktif_kullanici, rol_gerekli, sifre_dogrula, token_uret
from .config import ANAHTAR_URETME_KOMUTU, settings, sir_sorunlari
from .db import Calisan, DenetimKaydi, IkYonlendirme, SessionLocal, get_db, init_db
from .hris.adapter import HRISHatasi, RestHRISAdapter
from .hris.mock_api import router as hris_router
from .llm import OllamaLLM
from .rag import OllamaGomme, PolitikaIndeksi, doc_gecerli

log = logging.getLogger("yerelik")


def hris_adaptoru_olustur(app: FastAPI) -> RestHRISAdapter:
    if settings.hris_base_url == "inprocess":
        return RestHRISAdapter(base_url="http://hris.local/hris/v1", transport=httpx.ASGITransport(app=app))
    return RestHRISAdapter()


def _sirlari_denetle() -> None:
    """Üretimde zayıf sırla açılış reddedilir; geliştirmede uyarı loglanır."""
    sorunlar = sir_sorunlari(settings)
    if not sorunlar:
        return
    ileti = f"{'; '.join(sorunlar)}. Anahtar üretmek için: {ANAHTAR_URETME_KOMUTU}"
    if settings.ortam != "gelistirme":
        raise RuntimeError(f"YERELIK_ORTAM={settings.ortam}: açılış reddedildi. {ileti}")
    log.warning("UYARI (yalnız geliştirme ortamında izin verilir): %s", ileti)


@asynccontextmanager
async def lifespan(app: FastAPI):
    _sirlari_denetle()
    init_db()
    with SessionLocal() as db:
        seed.yukle(db)
        seed.aday_yukle(db)
    if not hasattr(app.state, "asistan"):
        app.state.hris = hris_adaptoru_olustur(app)
        indeks = PolitikaIndeksi(OllamaGomme())
        try:
            await indeks.indeksle()
        except Exception as e:  # indeks hazırlanamasa da uygulama açılmalı
            log.warning("Politika indeksi hazırlanamadı: %s", e)
        app.state.indeks = indeks
        app.state.asistan = CalisanAsistani(OllamaLLM(), app.state.hris, indeks)
        app.state.aday_asistani = AdayGorusmeAsistani(OllamaLLM())
    yield


app = FastAPI(title="YerelİK – Yerel LLM Tabanlı İK Asistanı", version="0.1.0", lifespan=lifespan)
app.include_router(hris_router)
app.include_router(aday_router)

_GUVENLIK_BASLIKLARI = {"X-Frame-Options": "DENY", "X-Content-Type-Options": "nosniff", "Referrer-Policy": "no-referrer"}
_CSP = "default-src 'self'"
_CSP_DISI = {"/docs", "/redoc", "/docs/oauth2-redirect"}  # API belgeleri dış kaynak ve satır içi betik kullanır


@app.middleware("http")
async def guvenlik_basliklari(request: Request, call_next):
    yanit = await call_next(request)
    for ad, deger in _GUVENLIK_BASLIKLARI.items():
        yanit.headers[ad] = deger
    if request.url.path not in _CSP_DISI:
        yanit.headers["Content-Security-Policy"] = _CSP
    return yanit


class GirisGirdi(BaseModel):
    eposta: str
    sifre: str


class SohbetGirdi(BaseModel):
    mesaj: str
    oturum_id: str | None = None


def _kullanici_json(k: Calisan) -> dict:
    return {"id": k.id, "sicil_no": k.sicil_no, "ad": k.ad, "soyad": k.soyad, "rol": k.rol,
            "departman": k.departman, "unvan": k.unvan}


@app.get("/saglik")
async def saglik():
    try:
        async with httpx.AsyncClient(timeout=3) as c:
            r = await c.get(f"{settings.ollama_url}/api/tags")
        modeller = [m["name"] for m in r.json().get("models", [])]
        return {"durum": "ok", "model": settings.llm_model, "model_yuklu": settings.llm_model in modeller}
    except httpx.HTTPError:
        return {"durum": "model_sunucusuna_ulasilamiyor", "model": settings.llm_model}


@app.post("/auth/giris")
def giris(g: GirisGirdi, request: Request, db: Session = Depends(get_db)):
    eposta = g.eposta.strip().lower()
    ip = request.client.host if request.client else "?"
    deneme = giris_siniri.dene(eposta, ip)
    if deneme is None:
        raise HTTPException(429, "Çok fazla hatalı deneme. Lütfen 5 dakika sonra tekrar deneyin.")
    k = db.scalar(select(Calisan).where(Calisan.eposta == eposta))
    if k is None or not sifre_dogrula(g.sifre, k.sifre_hash):
        audit.kaydet(db, "basarisiz_giris", None, eposta=g.eposta)
        if deneme["kilitledi"]:
            audit.kaydet(db, "giris_kilitlendi", None, eposta=g.eposta, ip=giris_siniri.ip_maskele(ip),
                         kapsam=[tur for tur, _ in deneme["kilitlenen"]])
        raise HTTPException(401, "E-posta veya şifre hatalı")
    giris_siniri.basarili(eposta, ip, deneme)
    audit.kaydet(db, "giris", k.id)
    return {"token": token_uret(k), "kullanici": _kullanici_json(k)}


@app.get("/ben")
def ben(k: Calisan = Depends(aktif_kullanici)):
    return _kullanici_json(k)


@app.post("/sohbet")
async def sohbet(g: SohbetGirdi, request: Request, k: Calisan = Depends(aktif_kullanici),
                 db: Session = Depends(get_db)):
    if not g.mesaj.strip():
        raise HTTPException(422, "Mesaj boş olamaz")
    if len(g.mesaj) > 2000:
        raise HTTPException(422, "Mesaj çok uzun (en fazla 2000 karakter)")
    oturum = f"{k.id}:{g.oturum_id or uuid.uuid4().hex}"  # oturum her zaman kullanıcıya bağlı
    try:
        s = await request.app.state.asistan.yanitla(k, g.mesaj, oturum, db)
    except httpx.HTTPError:
        raise HTTPException(503, "Yerel model sunucusuna ulaşılamıyor (Ollama çalışıyor mu?)")
    return {"oturum_id": oturum.split(":", 1)[1], "cevap": s.cevap, "kaynaklar": s.kaynaklar,
            "taslak_talep": s.taslak_talep, "araclar": [a["arac"] for a in s.arac_izi],
            "engellendi": s.engellendi, "model_sure_s": round(s.model_sure_s, 2),
            "uretilen_token": s.uretilen_token, "bilgi": "Bu cevap yapay zekâ tarafından üretilmiştir."}


@app.post("/izin-talepleri/{talep_id}/onayla")
async def talebi_onayla(talep_id: int, request: Request, k: Calisan = Depends(aktif_kullanici),
                        db: Session = Depends(get_db)):
    """Çalışanın taslak talebi kendi eliyle onaylaması (modelin tek başına talep gönderememesi)."""
    try:
        t = await request.app.state.hris.talebi_gonder(k.sicil_no, talep_id)
    except HRISHatasi as e:
        raise HTTPException(e.kod, e.mesaj)
    audit.kaydet(db, "izin_talebi_gonderildi", k.id, talep=t)
    return t


@app.get("/izin-bakiyem")
async def izin_bakiyem(request: Request, k: Calisan = Depends(aktif_kullanici)):
    return await request.app.state.hris.izin_bakiyesi(k.sicil_no)


# ---- İK / yönetici paneli (D3) ----
class KararGirdi(BaseModel):
    karar: str  # onaylandi | reddedildi


@app.get("/ik/izin-talepleri")
async def ik_talepler(request: Request, k: Calisan = Depends(rol_gerekli("ik", "yonetici"))):
    try:
        return await request.app.state.hris.bekleyen_talepler(k.sicil_no)
    except HRISHatasi as e:
        raise HTTPException(e.kod, e.mesaj)


@app.post("/ik/izin-talepleri/{talep_id}/karar")
async def ik_karar(talep_id: int, g: KararGirdi, request: Request,
                   k: Calisan = Depends(rol_gerekli("ik", "yonetici")), db: Session = Depends(get_db)):
    try:
        t = await request.app.state.hris.talep_karar(talep_id, g.karar, k.sicil_no)
    except HRISHatasi as e:
        raise HTTPException(e.kod, e.mesaj)
    audit.kaydet(db, "izin_karari", k.id, talep_id=talep_id, karar=g.karar)
    return t


@app.get("/ik/yonlendirmeler")
def ik_yonlendirmeler(k: Calisan = Depends(rol_gerekli("ik")), db: Session = Depends(get_db)):
    rows = db.scalars(select(IkYonlendirme).order_by(IkYonlendirme.olusturma.desc())).all()
    return [{"id": r.id, "calisan_id": r.calisan_id, "soru": r.soru, "durum": r.durum,
             "olusturma": r.olusturma.isoformat()} for r in rows]


@app.get("/ik/denetim")
def ik_denetim(limit: int = 100, k: Calisan = Depends(rol_gerekli("ik")), db: Session = Depends(get_db)):
    rows = db.scalars(select(DenetimKaydi).order_by(DenetimKaydi.id.desc()).limit(max(1, min(limit, 500)))).all()
    return [{"id": r.id, "zaman": r.zaman.isoformat(), "kullanici_id": r.kullanici_id, "eylem": r.eylem,
             "detay": r.detay} for r in rows]


# ---- Politika dokümanları (C2) ----
_DOSYA_ADI = re.compile(r"^[\w\-. ]{1,80}\.md$")


class DokumanGirdi(BaseModel):
    dosya_adi: str
    icerik: str


@app.post("/ik/dokumanlar")
async def ik_dokuman_yukle(g: DokumanGirdi, request: Request, k: Calisan = Depends(rol_gerekli("ik")),
                           db: Session = Depends(get_db)):
    """İK, politika dokümanını (markdown) yükler; doküman kaydedilir ve arama indeksi yenilenir."""
    indeks = getattr(request.app.state, "indeks", None)
    if indeks is None:
        raise HTTPException(503, "Politika indeksi hazır değil")
    if not _DOSYA_ADI.match(g.dosya_adi) or ".." in g.dosya_adi:
        raise HTTPException(422, "Geçersiz dosya adı (yalnızca .md uzantılı, klasör içermeyen bir ad)")
    if len(g.icerik.encode("utf-8")) > 200_000:
        raise HTTPException(422, "Doküman çok büyük (en fazla 200 KB)")
    if not doc_gecerli(g.icerik):
        raise HTTPException(422, "Doküman 'Doküman kodu:' satırı ve '## Madde N – Başlık' bölümleri içermeli")
    yol = Path(indeks.klasor) / g.dosya_adi
    yol.parent.mkdir(parents=True, exist_ok=True)
    eski = yol.read_bytes() if yol.exists() else None
    yol.write_text(g.icerik, encoding="utf-8")
    try:
        ozet = await indeks.indeksle()
    except Exception as e:  # indeksleme başarısızsa dosya eski haline döner
        if eski is None:
            yol.unlink(missing_ok=True)
        else:
            yol.write_bytes(eski)
        raise HTTPException(503, f"İndeks yenilenemedi: {type(e).__name__}")
    audit.kaydet(db, "dokuman_yuklendi", k.id, dosya=g.dosya_adi, boyut=len(g.icerik), indeks=ozet)
    return {"dosya": g.dosya_adi, "indeks": ozet}


# Arayüz: tüm API uçlarından SONRA bağlanır (aksi halde "/" diğer yolları gölgeler)
app.mount("/", StaticFiles(directory=Path(__file__).parent / "static", html=True), name="arayuz")
