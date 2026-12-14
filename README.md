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

`qwen3:4b` düşünen sürümdür ve 4 GB ekran kartında soru başına bir dakikayı aşar. Düşünmeyen
`qwen3:4b-instruct-2507-q4_K_M` saniyeler içinde cevap verir, ancak ilk yanıttaki araç seçimi doğruluğu daha
düşüktür (`olcumler/model_ozet_h.md`). Kullanmak için `.env` dosyasında `YERELIK_LLM_MODEL` değerini değiştirin.

## Çalıştırma

```bash
uvicorn app.main:app --reload
```

Tarayıcıdan `http://localhost:8000` adresini açın. API belgeleri: `http://localhost:8000/docs`.
Model sunucusunun durumu: `GET /saglik`.

## Cevap güvenilirliği

- Politika sorusunda arama model çağrısından önce yapılır; sonuç yoksa model çağrılmaz, hazır "bilgi bulamadım"
  cevabı verilir (`app/niyet.py`).
- Cevap doğrulayıcı (`app/dogrulayici.py`) madde atıflarını, sayıları ve tırnak içi alıntıları getirilen metinle
  karşılaştırır. Tutmazsa cevap bir kez yeniden üretilir; yine tutmazsa madde metni aynen gösterilir.
- Bakiye, iş günü ve tarih bilgileri model metninden değil, araç çıktısından yazılır (`app/sablon.py`).
- Sistem istemine 21 günlük tarih tablosu eklenir; model tarih hesabı yapmaz.
- İç araç adları cevapta gösterilmez.

Sınırlar: doğrulayıcı sayının doğru koşula bağlandığını, sorudaki yanlış bir bilginin kabul edilip edilmediğini ve
sayı içermeyen uydurma kuralları denetlemez. Ölçüm sonuçları: `olcumler/GENEL_RAPOR.md`.

İlgili ayarlar: `YERELIK_DOGRULAYICI` (varsayılan 1; 0 yalnız ölçümde karşılaştırma içindir),
`YERELIK_LLM_TEMPERATURE` (0), `YERELIK_LLM_SEED` (42), `YERELIK_KURUMSAL_EPOSTALAR` (maskelenmeyen kurum adresleri).

## Güvenlik ayarları

Üretime almadan önce `.env` dosyasında `YERELIK_ORTAM=uretim` yapın ve iki anahtarı rastgele değerlerle doldurun.
Her biri için ayrı ayrı şu komutu çalıştırın:

```bash
python -c "import secrets; print(secrets.token_urlsafe(48))"
```

- `YERELIK_JWT_SECRET` – oturum belirteçlerinin imza anahtarı (en az 32 karakter).
- `YERELIK_HRIS_KEY` – İK sistemi servis anahtarı.

`uretim` ortamında varsayılan, örnek veya çok kısa bir anahtarla uygulama açılmaz. Geliştirme ortamında açılır ve
başlangıçta uyarı loglanır. `gelistirme` dışındaki her `YERELIK_ORTAM` değeri üretim sayılır.

Diğer önlemler:

- Kimse kendi izin talebini onaylayamaz veya reddedemez; yönetici yalnız kendi ekibinin taleplerini görür, İK
  uzmanı tümünü görür.
- Çalışan girişinde hesap başına 5, IP adresi başına 20 hatalı denemeden sonra 5 dakika kilit uygulanır (HTTP 429).
- Yanıtlara güvenlik başlıkları eklenir (Content-Security-Policy, X-Frame-Options, X-Content-Type-Options,
  Referrer-Policy).

Demo veride tek İK uzmanı ve üst yöneticisi olmayan bir yönetici vardır; İK uzmanının kendi izin talebi ikinci bir
İK uzmanı tanımlanana kadar beklemede kalır.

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
