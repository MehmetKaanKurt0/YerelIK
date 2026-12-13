# YerelİK – Yerel Büyük Dil Modeli Tabanlı İK Asistanı

BSM 401 Bilgisayar Mühendisliği Tasarımı dersi prototipi.

## Amaç

YerelİK, şirketin kendi sunucusunda (yerel) çalışan bir büyük dil modeli ile çalışanlara self-servis İK desteği
sunan bir asistandır. Hiçbir veri şirket dışına çıkmaz. Asistan şirketin İK sistemine (HRIS) bir adaptör
üzerinden bağlanır; böylece farklı bir İK yazılımına geçildiğinde yalnızca adaptör değişir.

İlkeler:

- Asistan karar vermez, öneri sunar; kararlar İK uzmanlarınca verilir.
- Kullanıcı kimliği modelden alınmaz, oturumdan araçlara bağlanır; bir çalışan başkasının verisine erişemez.
- Veri değiştiren işlemler (ör. izin talebi) çalışan veya İK onayı olmadan tamamlanmaz.
- Kişisel veriler (T.C. kimlik no, IBAN, telefon, e-posta) kayıtlarda maskelenir.
- Her yapay zekâ çıktısı ve işlem denetim kaydına yazılır.

## Mimari özeti

```
Tarayıcı ──► FastAPI (app/main.py) ──► Çalışan asistanı (app/agents/employee.py)
                 │                          │  ├─ güvenlik katmanı (app/guard.py): maskeleme, enjeksiyon deseni
                 │                          │  ├─ yerel model istemcisi (app/llm.py, Ollama)
                 │                          │  └─ araçlar: politika arama, izin bakiyesi, izin talebi taslağı,
                 │                          │             İK'ya yönlendirme
                 │                          ▼
                 │                   HRIS adaptörü (app/hris/adapter.py) ──► HRIS REST API (mock: app/hris/mock_api.py)
                 ▼
          SQLite (app/db.py): çalışan, izin, yönlendirme, denetim kaydı
```

- `app/` – uygulama kodu, `tests/` – testler, `data/politikalar/` – kurgusal şirket İK politikaları,
  `data/*_test_seti.json` – ölçüm test setleri, `scripts/` – ölçüm ve yardımcı betikler, `olcumler/` – ölçüm çıktıları.

## Kurulum

Gereksinimler: Python 3.11 veya üzeri, [Ollama](https://ollama.com) (yerel model sunucusu).

```bash
python -m venv .venv
.venv\Scripts\activate            # Windows (Git Bash: source .venv/Scripts/activate)
pip install -r requirements-dev.txt
copy .env.example .env            # değerleri gerekirse düzenleyin
```

Modellerin indirilmesi (Ollama kurulu ve çalışıyor olmalı):

```bash
ollama pull qwen3:4b      # sohbet modeli
ollama pull bge-m3        # gömme (embedding) modeli
```

## Çalıştırma

```bash
uvicorn app.main:app --reload
```

Tarayıcıdan `http://localhost:8000` adresini açın. API belgeleri: `http://localhost:8000/docs`.
Model sunucusunun durumu: `GET /saglik`.

## Demo kullanıcılar

Tümünün şifresi `Demo123!`.

| E-posta | Rol |
|---|---|
| ayse.demir@ornek.com.tr | İK uzmanı |
| mert.kaya@ornek.com.tr | Yönetici |
| elif.sahin@ornek.com.tr | Çalışan |
| burak.yildiz@ornek.com.tr | Çalışan |
| zeynep.arslan@ornek.com.tr | Çalışan |

Tüm veriler kurgusaldır; gerçek kişi veya şirket verisi içermez.

## Testler

```bash
python -m pytest -q
python -m pytest --cov=app -q     # kapsam
```

Testler gerçek model gerektirmez; model yerine senaryolu sahte model kullanılır.
