"""Kimlik doğrulama ve rol bazlı yetki (FR-01, FR-06)."""
import hashlib
import hmac
import os
from datetime import datetime, timedelta, timezone

import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from .config import settings
from .db import Aday, Calisan, get_db

_ITER = 200_000
_bearer = HTTPBearer(auto_error=False)


def sifre_hashle(sifre: str) -> str:
    salt = os.urandom(16)
    dk = hashlib.pbkdf2_hmac("sha256", sifre.encode(), salt, _ITER)
    return f"pbkdf2${_ITER}${salt.hex()}${dk.hex()}"


def sifre_dogrula(sifre: str, kayitli: str) -> bool:
    try:
        _, it, salt, h = kayitli.split("$")
        dk = hashlib.pbkdf2_hmac("sha256", sifre.encode(), bytes.fromhex(salt), int(it))
        return hmac.compare_digest(dk.hex(), h)
    except ValueError:
        return False


def token_uret(calisan: Calisan) -> str:
    simdi = datetime.now(timezone.utc)
    payload = {"sub": str(calisan.id), "rol": calisan.rol, "tip": "calisan", "iat": simdi,
               "exp": simdi + timedelta(minutes=settings.jwt_ttl_min)}
    return jwt.encode(payload, settings.jwt_secret, algorithm="HS256")


def aday_token_uret(aday: Aday) -> str:
    """Aday tokeni çalışan tokeninden ayrıdır (tip='aday'); çalışan uçlarında GEÇERSİZDİR."""
    simdi = datetime.now(timezone.utc)
    payload = {"sub": str(aday.id), "rol": "aday", "tip": "aday", "iat": simdi,
               "exp": simdi + timedelta(minutes=settings.aday_ttl_min)}
    return jwt.encode(payload, settings.jwt_secret, algorithm="HS256")


def _token_coz(cred: HTTPAuthorizationCredentials | None) -> dict:
    if cred is None:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Giriş gerekli")
    try:
        return jwt.decode(cred.credentials, settings.jwt_secret, algorithms=["HS256"])
    except jwt.PyJWTError:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Geçersiz veya süresi dolmuş oturum")


def aktif_aday(cred: HTTPAuthorizationCredentials | None = Depends(_bearer), db: Session = Depends(get_db)) -> Aday:
    payload = _token_coz(cred)
    if payload.get("tip") != "aday":
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Bu uç yalnızca aday oturumuyla kullanılabilir")
    aday = db.get(Aday, int(payload["sub"]))
    if aday is None:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Aday bulunamadı")
    return aday


def aktif_kullanici(cred: HTTPAuthorizationCredentials | None = Depends(_bearer),
                    db: Session = Depends(get_db)) -> Calisan:
    payload = _token_coz(cred)
    if payload.get("tip", "calisan") != "calisan":  # aday tokeni çalışan kimliğine DÖNÜŞEMEZ
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Bu uç yalnızca çalışan oturumuyla kullanılabilir")
    kullanici = db.get(Calisan, int(payload["sub"]))
    if kullanici is None:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Kullanıcı bulunamadı")
    return kullanici


def rol_gerekli(*roller: str):
    def _kontrol(k: Calisan = Depends(aktif_kullanici)) -> Calisan:
        if k.rol not in roller:
            raise HTTPException(status.HTTP_403_FORBIDDEN, "Bu işlem için yetkiniz yok")
        return k
    return _kontrol
