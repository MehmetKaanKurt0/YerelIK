"""Demo verisi: kurgusal şirket çalışanları ve izin bakiyeleri (gerçek kişi verisi içermez)."""
from datetime import date

from sqlalchemy import select
from sqlalchemy.orm import Session

from .auth import sifre_hashle
from .db import Aday, Calisan, GorusmeSorusu, IzinBakiyesi, Pozisyon, RubrikKriteri

DEMO_SIFRE = "Demo123!"

_CALISANLAR = [
    # sicil, ad, soyad, eposta, departman, unvan, rol, işe giriş
    ("1001", "Ayşe", "Demir", "ayse.demir@ornek.com.tr", "İnsan Kaynakları", "İK Uzmanı", "ik", date(2017, 3, 1)),
    ("1002", "Mert", "Kaya", "mert.kaya@ornek.com.tr", "Yazılım", "Yazılım Müdürü", "yonetici", date(2012, 9, 15)),
    ("1003", "Elif", "Şahin", "elif.sahin@ornek.com.tr", "Yazılım", "Yazılım Mühendisi", "calisan", date(2022, 6, 1)),
    ("1004", "Burak", "Yıldız", "burak.yildiz@ornek.com.tr", "Satış", "Satış Temsilcisi", "calisan", date(2019, 1, 7)),
    ("1005", "Zeynep", "Arslan", "zeynep.arslan@ornek.com.tr", "Finans", "Mali İşler Uzmanı", "calisan", date(2009, 4, 20)),
]


def yillik_hak(ise_giris: date, yil: int) -> int:
    """4857 sayılı İş Kanunu md. 53'e göre kıdeme bağlı yıllık izin hakkı (yaş istisnaları hariç)."""
    kidem = yil - ise_giris.year
    if kidem < 1:
        return 0
    if kidem <= 5:  # "bir yıldan beş yıla kadar (beş yıl dahil)"
        return 14
    if kidem < 15:
        return 20
    return 26


def yukle(db: Session) -> bool:
    if db.scalar(select(Calisan).limit(1)):
        return False
    kayitlar = {}
    for sicil, ad, soyad, eposta, dep, unvan, rol, giris in _CALISANLAR:
        c = Calisan(sicil_no=sicil, ad=ad, soyad=soyad, eposta=eposta, departman=dep, unvan=unvan,
                    rol=rol, ise_giris=giris, sifre_hash=sifre_hashle(DEMO_SIFRE))
        db.add(c)
        kayitlar[sicil] = c
    db.flush()
    for s in ("1003", "1004"):
        kayitlar[s].yonetici_id = kayitlar["1002"].id
    buyil = date.today().year
    kullanilan = {"1003": 6, "1004": 11, "1005": 4}
    for sicil, c in kayitlar.items():
        for yil in (buyil, buyil + 1):
            db.add(IzinBakiyesi(calisan_id=c.id, yil=yil, tur="yillik", hak_gun=yillik_hak(c.ise_giris, yil),
                                kullanilan_gun=kullanilan.get(sicil, 0) if yil == buyil else 0))
            db.add(IzinBakiyesi(calisan_id=c.id, yil=yil, tur="mazeret", hak_gun=3, kullanilan_gun=0))
    db.commit()
    return True


# ---- Aday ön görüşme (D2) ----
POZISYON_ADI = "Junior Yazılım Geliştirici"
_KRITERLER = [
    ("Teknik bilgi", "Programlama temelleri ve temel kavramları doğru ve anlaşılır biçimde açıklayabilme.", 0.30),
    ("Problem çözme", "Bir sorunu parçalara ayırma, yöntem seçme ve çözümü gerekçelendirme.", 0.30),
    ("İletişim", "Düşünceyi açık, düzenli ve karşısındakinin seviyesine uygun anlatabilme.", 0.20),
    ("Ekip çalışması", "İşbirliği, fikir ayrılıklarını yapıcı yönetme ve geri bildirime açıklık.", 0.20),
]
_SORULAR = [
    "Seçtiğiniz bir programlama dilinde değişken, döngü ve fonksiyon kavramlarını yeni başlayan birine nasıl anlatırdınız?",
    "Daha önce karşılaştığınız zor bir hatayı (bug) nasıl bulup çözdüğünüzü adım adım anlatır mısınız?",
    "Bir liste içindeki tekrar eden elemanları bulmak için nasıl bir yaklaşım izlerdiniz? Neden bu yaklaşımı seçerdiniz?",
    "Yazdığınız bir yazılımın ne işe yaradığını teknik bilgisi olmayan birine nasıl anlatırdınız?",
    "Ekipte bir arkadaşınızla fikir ayrılığı yaşadığınız bir durumu ve nasıl çözdüğünüzü anlatır mısınız?",
]
ADAY_KODLARI = ("ADY-001", "ADY-002", "ADY-003")


def aday_yukle(db: Session) -> bool:
    """Pozisyon, rubrik, sorular ve takma kodlu adaylar (idempotent). Aday adı/yaşı/cinsiyeti HİÇ tutulmaz."""
    if db.scalar(select(Pozisyon).limit(1)):
        return False
    poz = Pozisyon(ad=POZISYON_ADI)
    db.add(poz)
    db.flush()
    for ad, aciklama, agirlik in _KRITERLER:
        db.add(RubrikKriteri(pozisyon_id=poz.id, ad=ad, aciklama=aciklama, agirlik=agirlik))
    for sira, metin in enumerate(_SORULAR, 1):
        db.add(GorusmeSorusu(pozisyon_id=poz.id, metin=metin, sira=sira))
    for kod in ADAY_KODLARI:
        db.add(Aday(aday_kodu=kod, pozisyon_id=poz.id))
    db.commit()
    return True
