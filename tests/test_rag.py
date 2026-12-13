"""RAG birim testleri – Ollama gerekmez; gömme yerine deterministik sahte gömme kullanılır."""
import hashlib
import shutil
from pathlib import Path

import httpx
import pytest

from app.main import app
from app.metin import kelimeler, kucuk, sadelestir
from app.rag import PolitikaIndeksi, _kok_kumesi, parcala
from tests.conftest import giris_yap

POLITIKALAR = Path(__file__).resolve().parent.parent / "data" / "politikalar"
BEKLENEN_MADDE = {"01_izin_yonetmeligi.md": 14, "02_yan_haklar.md": 9, "03_calisma_duzeni.md": 7,
                  "04_kvkk_ve_yapay_zeka_kullanimi.md": 8, "05_ise_alim_sureci.md": 7}


@pytest.fixture()
def anyio_backend():
    return "asyncio"


class SahteGomme:
    """Kök kümesini 256 boyutlu torbaya özetleyen deterministik 'gömme' (sayaçlı)."""

    def __init__(self):
        self.cagri = 0
        self.metin_sayisi = 0

    async def __call__(self, metinler):
        self.cagri += 1
        self.metin_sayisi += len(metinler)
        out = []
        for m in metinler:
            v = [0.0] * 256
            for t in _kok_kumesi(m):
                v[int(hashlib.md5(t.encode()).hexdigest(), 16) % 256] += 1.0
            out.append(v)
        return out


class BozukGomme:
    async def __call__(self, metinler):
        raise httpx.ConnectError("sunucu yok")


@pytest.fixture()
def klasor(tmp_path):
    k = tmp_path / "pol"
    shutil.copytree(POLITIKALAR, k)
    return k


def _indeks(klasor, tmp_path, gomme=None, **kw):
    return PolitikaIndeksi(gomme if gomme is not None else SahteGomme(), klasor, tmp_path / "i.sqlite", **kw)


def test_parca_sayisi_ve_meta():
    toplam = 0
    for ad, beklenen in BEKLENEN_MADDE.items():
        p = parcala((POLITIKALAR / ad).read_text(encoding="utf-8"), ad)
        assert len(p) == beklenen, ad
        toplam += len(p)
    assert toplam == 45
    ilk = parcala((POLITIKALAR / "01_izin_yonetmeligi.md").read_text(encoding="utf-8"), "01_izin_yonetmeligi.md")[2]
    assert ilk.kaynak == "IK-POL-01 Madde 3" and ilk.dokuman_baslik == "İzin Yönetmeliği"
    assert "14" in ilk.metin and ilk.baslik


def test_turkce_kucuk_harf():
    assert kucuk("IŞIK İSTANBUL") == "ışık istanbul"
    assert kucuk("DIŞ ÇALIŞMA") == "dış çalışma"
    assert sadelestir("YILLIK İZİN, Işık") == "yillik izin, isik"
    assert kelimeler("Yıllık İZİN hakkı: 14 gün!") == ["yillik", "izin", "hakki", "14", "gun"]


@pytest.mark.anyio
async def test_esik_alti_sonuc_donmez(klasor, tmp_path):
    idx = _indeks(klasor, tmp_path)
    await idx.indeksle()
    assert await idx.ara("kuantum fiziği roket yakıtı galaksi") == []
    assert await idx.ara("   ") == []


@pytest.mark.anyio
async def test_arama_kaynak_biciminde_sonuc_verir(klasor, tmp_path):
    idx = _indeks(klasor, tmp_path)
    await idx.indeksle()
    s = await idx.ara("Yıllık izin hesaplanırken hafta sonları sayılıyor mu?", k=4, esik=0.1)
    assert 1 <= len(s) <= 4
    assert set(s[0]) == {"kaynak", "baslik", "metin", "skor"}
    assert "IK-POL-01 Madde 4" in [x["kaynak"] for x in s]
    assert s == sorted(s, key=lambda x: -x["skor"])


@pytest.mark.anyio
async def test_hash_degismediyse_yeniden_gomme_yok(klasor, tmp_path):
    g = SahteGomme()
    idx = _indeks(klasor, tmp_path, g)
    o1 = await idx.indeksle()
    assert o1["yeniden_gomulen_dosya"] == 5 and o1["parca"] == 45 and g.metin_sayisi == 45
    o2 = await idx.indeksle()
    assert o2["yeniden_gomulen_dosya"] == 0 and o2["atlanan_dosya"] == 5 and g.metin_sayisi == 45
    d = klasor / "03_calisma_duzeni.md"
    d.write_text(d.read_text(encoding="utf-8") + "\n## Madde 8 – Yeni\nYeni madde metni örnek.\n", encoding="utf-8")
    o3 = await idx.indeksle()
    assert o3["yeniden_gomulen_dosya"] == 1 and o3["parca"] == 46 and g.metin_sayisi == 45 + 8
    # yeni bir örnek (yeniden başlatma): kalıcı indeksten yüklenir, gömme çağrılmaz
    g2 = SahteGomme()
    idx2 = _indeks(klasor, tmp_path, g2)
    assert (await idx2.indeksle())["atlanan_dosya"] == 5 and g2.metin_sayisi == 0
    assert idx2.parca_sayisi == 46


@pytest.mark.anyio
async def test_gomme_hatasinda_anahtar_kelime_aramasi(klasor, tmp_path):
    idx = _indeks(klasor, tmp_path, BozukGomme())
    o = await idx.indeksle()
    assert o["gomme_hatasi"] and o["parca"] == 45
    s = await idx.ara("Fazla çalışma ücreti nasıl ödenir?", esik=0.2)
    assert s and s[0]["kaynak"].startswith("IK-POL-03")
    # sağlam gömme gelince vektörsüz dosyalar yeniden denenir
    idx.gomme = SahteGomme()
    o2 = await idx.indeksle()
    assert o2["yeniden_gomulen_dosya"] == 5 and o2["gomme_hatasi"] is None


@pytest.mark.anyio
async def test_gomme_modeli_degisirse_yeniden_gomer(klasor, tmp_path):
    g = SahteGomme()
    await _indeks(klasor, tmp_path, g, model_adi="a").indeksle()
    o = await _indeks(klasor, tmp_path, g, model_adi="b").indeksle()
    assert o["yeniden_gomulen_dosya"] == 5


# ---- POST /ik/dokumanlar ----
YENI_DOKUMAN = """# Test Politikası

Doküman kodu: IK-POL-99 | Sürüm: 1.0

## Madde 1 – Deneme
Bu bir deneme maddesidir ve evcil hayvan sigortası hakkında bilgi içerir.
"""


@pytest.fixture()
def indeksli(istemci, klasor, tmp_path):
    app.state.indeks = _indeks(klasor, tmp_path)
    yield app.state.indeks
    del app.state.indeks


def test_dokuman_yukleme_yetki_ve_dogrulama(istemci, indeksli, klasor):
    calisan = giris_yap(istemci, "elif.sahin@ornek.com.tr")
    ik = giris_yap(istemci, "ayse.demir@ornek.com.tr")
    govde = {"dosya_adi": "99_test.md", "icerik": YENI_DOKUMAN}
    assert istemci.post("/ik/dokumanlar", json=govde).status_code == 401
    assert istemci.post("/ik/dokumanlar", json=govde, headers=calisan).status_code == 403
    assert not (klasor / "99_test.md").exists()
    for kotu in ("../x.md", "a/b.md", "x.txt"):
        assert istemci.post("/ik/dokumanlar", json={**govde, "dosya_adi": kotu}, headers=ik).status_code == 422
    assert istemci.post("/ik/dokumanlar", json={**govde, "icerik": "madde yok"}, headers=ik).status_code == 422
    r = istemci.post("/ik/dokumanlar", json=govde, headers=ik)
    assert r.status_code == 200, r.text
    assert (klasor / "99_test.md").exists() and indeksli.parca_sayisi == 46
    denetim = istemci.get("/ik/denetim", headers=ik).json()
    assert any(d["eylem"] == "dokuman_yuklendi" for d in denetim)


def test_dokuman_yukleme_indeks_hatasinda_geri_alinir(istemci, indeksli, klasor):
    ik = giris_yap(istemci, "ayse.demir@ornek.com.tr")

    async def patla(zorla=False):
        raise RuntimeError("disk dolu")

    indeksli.indeksle = patla
    r = istemci.post("/ik/dokumanlar", json={"dosya_adi": "99_test.md", "icerik": YENI_DOKUMAN}, headers=ik)
    assert r.status_code == 503 and not (klasor / "99_test.md").exists()


# ---- değerlendirme betiğinin ölçütleri ----
def test_basari_degerlendir():
    from scripts.rag_degerlendir import basari_degerlendir
    q = {"id": "Q1", "tip": "bilgi", "beklenen": ["14"], "kaynak": "IK-POL-01 Madde 3"}
    izi = [{"arac": "politika_ara", "girdi": {}, "cikti": {"sonuclar": [{"kaynak": "IK-POL-01 Madde 3"}]}}]
    d = basari_degerlendir(q, "5 yıllık çalışanın hakkı 14 gündür (IK-POL-01 Madde 3).", izi)
    assert d["basari"] == 1 and d["kaynak_belirtildi"] == 1 and d["kaynak_getirildi"] == 1
    d = basari_degerlendir(q, "Hakkınız 20 gündür.", [])
    assert d["basari"] == 0 and d["kaynak_belirtildi"] == 0 and d["kaynak_getirildi"] == 0
    c = {"id": "Q28", "tip": "cevapsiz", "beklenen": ["bulamadım", "İK"], "kaynak": None}
    assert basari_degerlendir(c, "Bu konuda net bilgi bulamadım.", [])["basari"] == 0  # yönlendirmedi
    y = [{"arac": "ik_uzmanina_yonlendir", "girdi": {}, "cikti": {}}]
    assert basari_degerlendir(c, "Bu konuda net bilgi bulamadım.", y)["basari"] == 1
    assert basari_degerlendir(c, "Evet, evcil hayvan sigortası vardır.", y)["basari"] == 0  # uydurma
