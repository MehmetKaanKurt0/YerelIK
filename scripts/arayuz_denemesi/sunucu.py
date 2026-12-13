"""Arayüz denemesi için geçici sunucu (testlerden bağımsız). Kullanım: python scripts/arayuz_denemesi/sunucu.py 8766 --sahte
--sahte: senaryolu SAHTE model (gerçek model değil); bayraksız: model kapalı (503 yolu)."""
import os, sys, tempfile
from datetime import date, timedelta
os.environ["YERELIK_DB_URL"] = "sqlite:///" + tempfile.mkdtemp().replace("\\", "/") + "/ui.db"
os.environ["YERELIK_INDEKS_YOLU"] = tempfile.mkdtemp().replace("\\", "/") + "/i.sqlite"
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..")))
if "--sahte" not in sys.argv:  # 'model kapalı' yolu: Ollama çalışsa bile kapalı bir porta bağlanılır
    os.environ["YERELIK_OLLAMA_URL"] = "http://127.0.0.1:1"
import uvicorn
from app.main import app, hris_adaptoru_olustur
from app.agents.employee import CalisanAsistani
from app.llm import SahteLLM, LLMYanit
from app.rag import PolitikaIndeksi
from app.agents.candidate import AdayGorusmeAsistani
import json

port = int(sys.argv[1]); sahte = "--sahte" in sys.argv
if sahte:
    pzt = date.today() + timedelta(days=(0 - date.today().weekday()) % 7 or 7)
    app.state.hris = hris_adaptoru_olustur(app)
    indeks = PolitikaIndeksi(None)  # yalnız anahtar kelime
    import asyncio; asyncio.run(indeks.indeksle())
    app.state.indeks = indeks
    S = [
        LLMYanit(icerik="", arac_cagrilari=[{"name": "izin_bakiyesi_sorgula", "arguments": {}}]),
        LLMYanit(icerik="Bakiyenizi sorguladım; ayrıntılar sağ paneldeki kartta."),
        LLMYanit(icerik="", arac_cagrilari=[{"name": "izin_talebi_hazirla", "arguments": {
            "tur": "yillik", "baslangic": pzt.isoformat(), "bitis": (pzt + timedelta(days=1)).isoformat(), "aciklama": "UI denemesi"}}]),
        LLMYanit(icerik="Taslağı hazırladım; lütfen aşağıdaki kartta Onayla düğmesine basın."),
        LLMYanit(icerik="", arac_cagrilari=[{"name": "politika_ara", "arguments": {"sorgu": "yıllık izin süreleri"}}]),
        LLMYanit(icerik="Kıdeme göre 14, 20 veya 26 gün (IK-POL-01 Madde 3)."),
    ]
    app.state.asistan = CalisanAsistani(SahteLLM(S), app.state.hris, indeks)
    KR = ["Teknik bilgi", "Problem çözme", "İletişim", "Ekip çalışması"]
    kanit = {"Teknik bilgi": "sözlükte sayarım", "Problem çözme": "bu cümle adayın cevabında yoktur"}
    PUAN = json.dumps({"ozet": "Aday temel kavramları anlıyor ve çözümünü gerekçelendiriyor.", "puanlar": [
        {"kriter": k, "puan": 4, "kanit": kanit.get(k, ""), "gerekce": "Cevaba dayalı kısa gerekçe."} for k in KR]}, ensure_ascii=False)
    app.state.aday_asistani = AdayGorusmeAsistani(SahteLLM([
        LLMYanit(icerik="Hangi durumda başka bir yöntem seçerdiniz?"), LLMYanit(icerik=PUAN)]))
uvicorn.run(app, host="127.0.0.1", port=port, log_level="warning")
