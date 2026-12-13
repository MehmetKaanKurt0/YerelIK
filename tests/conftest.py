import os
import tempfile

_tmp = tempfile.mkdtemp()
os.environ["YERELIK_DB_URL"] = f"sqlite:///{_tmp}/test.db"
os.environ.setdefault("YERELIK_JWT_SECRET", "test-icin-en-az-32-karakterlik-gizli-anahtar")

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from app import giris_siniri  # noqa: E402
from app.agents.employee import CalisanAsistani  # noqa: E402
from app.db import Base, engine  # noqa: E402
from app.llm import SahteLLM  # noqa: E402
from app.main import app, hris_adaptoru_olustur  # noqa: E402


@pytest.fixture()
def istemci():
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    giris_siniri.sifirla()
    app.state.hris = hris_adaptoru_olustur(app)
    app.state.asistan = CalisanAsistani(SahteLLM([]), app.state.hris)
    with TestClient(app) as c:
        yield c
    del app.state.asistan


def giris_yap(c, eposta, sifre="Demo123!"):
    r = c.post("/auth/giris", json={"eposta": eposta, "sifre": sifre})
    assert r.status_code == 200, r.text
    return {"Authorization": f"Bearer {r.json()['token']}"}


@pytest.fixture()
def elif_(istemci):
    return giris_yap(istemci, "elif.sahin@ornek.com.tr")


@pytest.fixture()
def ayse_ik(istemci):
    return giris_yap(istemci, "ayse.demir@ornek.com.tr")


def senaryo_kur(yanitlar):
    llm = SahteLLM(yanitlar)
    app.state.asistan.llm = llm
    return llm
