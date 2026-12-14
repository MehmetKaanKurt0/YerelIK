"""Tarih doğruluğu (H2): modele hesaplatmak yerine sistem istemine hazır 'tarih – gün adı' tablosu verilir."""
from datetime import date

from app.agents.employee import sistem_istemi, tarih_tablosu
from app.llm import LLMYanit
from tests.conftest import senaryo_kur

PAZARTESI = date(2026, 12, 14)


def test_tablo_bugunden_itibaren_21_gun():
    satirlar = tarih_tablosu(PAZARTESI).splitlines()
    assert len(satirlar) == 21
    assert satirlar[0] == "2026-12-14 Pazartesi (bugün)"
    assert satirlar[1] == "2026-12-15 Salı (yarın)"
    assert satirlar[7] == "2026-12-21 Pazartesi"
    assert satirlar[-1] == "2027-01-03 Pazar"  # yıl geçişi


def test_tablo_ay_ve_yil_sonunu_dogru_gecer():
    satirlar = tarih_tablosu(date(2028, 2, 27)).splitlines()  # artık yıl
    assert [s.split()[0] for s in satirlar[:4]] == ["2028-02-27", "2028-02-28", "2028-02-29", "2028-03-01"]


def test_sistem_istemi_tabloyu_icerir():
    metin = sistem_istemi("Elif", "Şahin", "Yazılım Mühendisi", "Yazılım", PAZARTESI)
    assert tarih_tablosu(PAZARTESI) in metin
    assert "Bugün: 2026-12-14 (Pazartesi)" in metin
    assert "{" not in metin  # doldurulmamış yer tutucu kalmaz


def test_modele_giden_istemde_bugunun_tablosu_var(istemci, elif_):
    llm = senaryo_kur([LLMYanit(icerik="Merhaba!")])
    istemci.post("/sohbet", json={"mesaj": "Merhaba"}, headers=elif_)
    assert tarih_tablosu(date.today()) in llm.gorulen[0][0]["content"]
