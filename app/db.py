"""Veri modeli (ER diyagramının kaynağı).

Not: Gerçek bir şirkette çalışan/izin verileri şirketin İK sisteminde (HRIS) durur.
Prototipte bu tablolar 'mock HRIS' tarafından kullanılır; asistan bu verilere yalnızca
HRIS adaptörü (REST API) üzerinden erişir.
"""
from datetime import date, datetime

from sqlalchemy import (Date, DateTime, Float, ForeignKey, Integer, String, Text,
                        UniqueConstraint, create_engine)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship, sessionmaker

from .config import settings


class Base(DeclarativeBase):
    pass


class Calisan(Base):
    __tablename__ = "calisan"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    sicil_no: Mapped[str] = mapped_column(String(20), unique=True, index=True)
    ad: Mapped[str] = mapped_column(String(50))
    soyad: Mapped[str] = mapped_column(String(50))
    eposta: Mapped[str] = mapped_column(String(120), unique=True)
    departman: Mapped[str] = mapped_column(String(60))
    unvan: Mapped[str] = mapped_column(String(60))
    rol: Mapped[str] = mapped_column(String(20), default="calisan")  # calisan | ik | yonetici
    yonetici_id: Mapped[int | None] = mapped_column(ForeignKey("calisan.id"), nullable=True)
    ise_giris: Mapped[date] = mapped_column(Date)
    sifre_hash: Mapped[str] = mapped_column(String(200))

    bakiyeler: Mapped[list["IzinBakiyesi"]] = relationship(back_populates="calisan")
    talepler: Mapped[list["IzinTalebi"]] = relationship(back_populates="calisan",
                                                        foreign_keys="IzinTalebi.calisan_id")


class IzinBakiyesi(Base):
    __tablename__ = "izin_bakiyesi"
    __table_args__ = (UniqueConstraint("calisan_id", "yil", "tur"),)
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    calisan_id: Mapped[int] = mapped_column(ForeignKey("calisan.id"))
    yil: Mapped[int] = mapped_column(Integer)
    tur: Mapped[str] = mapped_column(String(30))  # yillik | mazeret
    hak_gun: Mapped[float] = mapped_column(Float)
    kullanilan_gun: Mapped[float] = mapped_column(Float, default=0)

    calisan: Mapped[Calisan] = relationship(back_populates="bakiyeler")


class IzinTalebi(Base):
    __tablename__ = "izin_talebi"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    calisan_id: Mapped[int] = mapped_column(ForeignKey("calisan.id"))
    tur: Mapped[str] = mapped_column(String(30))
    baslangic: Mapped[date] = mapped_column(Date)
    bitis: Mapped[date] = mapped_column(Date)
    is_gunu: Mapped[float] = mapped_column(Float)
    aciklama: Mapped[str | None] = mapped_column(Text, nullable=True)
    # taslak -> (çalışan onayı) -> beklemede -> (İK/yönetici kararı) -> onaylandi | reddedildi
    durum: Mapped[str] = mapped_column(String(20), default="taslak")
    olusturma: Mapped[datetime] = mapped_column(DateTime, default=datetime.now)
    karar_veren_id: Mapped[int | None] = mapped_column(ForeignKey("calisan.id"), nullable=True)
    karar_zamani: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)

    calisan: Mapped[Calisan] = relationship(back_populates="talepler", foreign_keys=[calisan_id])


class IkYonlendirme(Base):
    """Asistanın cevaplayamadığı ve İK uzmanına aktardığı sorular (FR-03)."""
    __tablename__ = "ik_yonlendirme"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    calisan_id: Mapped[int] = mapped_column(ForeignKey("calisan.id"))
    soru: Mapped[str] = mapped_column(Text)
    durum: Mapped[str] = mapped_column(String(20), default="acik")
    olusturma: Mapped[datetime] = mapped_column(DateTime, default=datetime.now)


class DenetimKaydi(Base):
    """Audit log (FR-12): yapay zekâ çıktıları ve tüm işlemler."""
    __tablename__ = "denetim_kaydi"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    zaman: Mapped[datetime] = mapped_column(DateTime, default=datetime.now, index=True)
    kullanici_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    eylem: Mapped[str] = mapped_column(String(60), index=True)
    detay: Mapped[str] = mapped_column(Text)  # JSON, kişisel veriler maskelenmiş


engine = create_engine(settings.database_url,
                       connect_args={"check_same_thread": False} if settings.database_url.startswith("sqlite") else {})
SessionLocal = sessionmaker(bind=engine, expire_on_commit=False)


def init_db(eng=None) -> None:
    Base.metadata.create_all(eng or engine)


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
