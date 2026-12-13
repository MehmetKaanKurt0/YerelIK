"""Denetim kaydı (FR-12). Kayda geçen her metin önce maskelenir (FR-15)."""
import json

from sqlalchemy.orm import Session

from .db import DenetimKaydi
from .guard import maskele


def kaydet(db: Session, eylem: str, kullanici_id: int | None = None, **detay) -> None:
    metin = maskele(json.dumps(detay, ensure_ascii=False, default=str))
    db.add(DenetimKaydi(kullanici_id=kullanici_id, eylem=eylem, detay=metin))
    db.commit()
