"""Uygulama ayarları. Tüm değerler ortam değişkenleriyle (.env) değiştirilebilir."""
import os

try:  # .env dosyası varsa yükle
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass
from dataclasses import dataclass, field


def _env(key: str, default: str) -> str:
    return os.environ.get(key, default)


# Kaynak kodunda / örnek dosyada yer aldığı için herkesçe bilinen değerler
VARSAYILAN_JWT = "gelistirme-icin-degistirin-uretimde-kullanmayin-32+"
ORNEK_JWT = "buraya-en-az-32-karakterlik-rastgele-bir-anahtar-yazin"
VARSAYILAN_HRIS_KEY = "mock-hris-anahtari"
ANAHTAR_URETME_KOMUTU = 'python -c "import secrets; print(secrets.token_urlsafe(48))"'


@dataclass(frozen=True)
class Settings:
    # Veritabanı (prototip: SQLite, üretim: PostgreSQL URL'si verilebilir)
    database_url: str = field(default_factory=lambda: _env("YERELIK_DB_URL", "sqlite:///./yerelik.db"))

    # Yerel model sunucusu (Ollama)
    ollama_url: str = field(default_factory=lambda: _env("YERELIK_OLLAMA_URL", "http://localhost:11434"))
    # Düşünmeyen sürüm: yanıt süresi ve eşzamanlı kullanım gereksinimleri (olcumler/model_ozet_i.md)
    llm_model: str = field(default_factory=lambda: _env("YERELIK_LLM_MODEL", "qwen3:4b-instruct-2507-q4_K_M"))
    embed_model: str = field(default_factory=lambda: _env("YERELIK_EMBED_MODEL", "bge-m3"))
    llm_timeout_s: float = float(_env("YERELIK_LLM_TIMEOUT", "180"))
    # Deterministik üretim: aynı girdi aynı cevabı verir (ölçülebilirlik, uydurmayı azaltma)
    llm_temperature: float = float(_env("YERELIK_LLM_TEMPERATURE", "0"))
    llm_seed: int = int(_env("YERELIK_LLM_SEED", "42"))
    # Üretim uzunluğu üst sınırı (token) – sınırsız kaynak tüketimine karşı (OWASP LLM10). Düşünen modellerde
    # düşünme token'ları da sayılır; öyle bir model kullanılacaksa artırılmalıdır.
    llm_num_predict: int = int(_env("YERELIK_LLM_NUM_PREDICT", "512"))
    llm_num_predict_json: int = int(_env("YERELIK_LLM_NUM_PREDICT_JSON", "1536"))  # aday puanlama JSON'u

    # "gelistirme" dışındaki her değer (yazım hatası dahil) üretim sayılır (fail-secure)
    ortam: str = field(default_factory=lambda: _env("YERELIK_ORTAM", "gelistirme").strip().lower())

    # Kimlik doğrulama
    jwt_secret: str = field(default_factory=lambda: _env("YERELIK_JWT_SECRET", VARSAYILAN_JWT))
    jwt_ttl_min: int = int(_env("YERELIK_JWT_TTL_MIN", "480"))
    aday_ttl_min: int = int(_env("YERELIK_ADAY_TTL_MIN", "120"))

    # Şirket İK sistemi (HRIS) entegrasyonu – prototipte aynı uygulama içindeki mock HRIS
    # "inprocess": mock HRIS aynı uygulama içinde (ASGI) çağrılır; gerçek HRIS için URL verilir.
    hris_base_url: str = field(default_factory=lambda: _env("YERELIK_HRIS_URL", "inprocess"))
    hris_api_key: str = field(default_factory=lambda: _env("YERELIK_HRIS_KEY", VARSAYILAN_HRIS_KEY))

    # RAG (politika arama)
    politika_dizini: str = field(default_factory=lambda: _env("YERELIK_POLITIKA_DIZINI", "data/politikalar"))
    indeks_yolu: str = field(default_factory=lambda: _env("YERELIK_INDEKS_YOLU", "data/indeks.sqlite"))
    # Hibrit eşik ölçümle seçildi (hit@4'ü koruyan en yüksek eşik): olcumler/rag_ozet.md
    rag_esik: float = field(default_factory=lambda: float(_env("YERELIK_RAG_ESIK", "0.40")))
    # Gömme yokken (yalnız anahtar kelime) skor ölçeği farklıdır; ölçüm: olcumler/rag_ozet.md
    rag_esik_anahtar: float = field(default_factory=lambda: float(_env("YERELIK_RAG_ESIK_ANAHTAR", "0.25")))
    rag_k: int = field(default_factory=lambda: int(_env("YERELIK_RAG_K", "4")))
    # Doğrulanamayan cevapta madde metni yalnız en iyi parçanın puanı bu değerin üstündeyse gösterilir
    # (ana setin getirme puanlarından seçildi: olcumler/geri_donus_esigi_i.md)
    geri_donus_esigi: float = field(default_factory=lambda: float(_env("YERELIK_GERI_DONUS_ESIGI", "0.61")))

    # Kişisel veri sayılmayan şirket adresleri (maskelenmez). Alan adının tamamı DEĞİL: çalışan adresleri de aynı
    # alan adındadır. Liste, politika dokümanlarında geçen adresleri kapsamalıdır (testle denetlenir).
    kurumsal_epostalar: tuple[str, ...] = field(default_factory=lambda: tuple(
        a.strip().lower() for a in _env("YERELIK_KURUMSAL_EPOSTALAR", "ik@ornek.com.tr,kvkk@ornek.com.tr").split(",")
        if a.strip()))

    # Cevap doğrulayıcı (app/dogrulayici.py). 0 yalnız ölçümde önce/sonra karşılaştırması içindir.
    dogrulayici: bool = field(default_factory=lambda: _env("YERELIK_DOGRULAYICI", "1").strip() != "0")

    # Ajan
    max_tool_steps: int = int(_env("YERELIK_MAX_TOOL_STEPS", "4"))
    company_name: str = field(default_factory=lambda: _env("YERELIK_SIRKET", "Örnek Teknoloji A.Ş."))


def sir_sorunlari(s: Settings) -> list[str]:
    """Zayıf/bilinen sırları listeler (sır değerleri iletiye YAZILMAZ)."""
    sorunlar = []
    if s.jwt_secret in (VARSAYILAN_JWT, ORNEK_JWT) or len(s.jwt_secret) < 32:
        sorunlar.append("YERELIK_JWT_SECRET varsayılan/örnek değerde ya da 32 karakterden kısa")
    if s.hris_api_key in (VARSAYILAN_HRIS_KEY, ""):
        sorunlar.append("YERELIK_HRIS_KEY varsayılan değerde ya da boş")
    return sorunlar


settings = Settings()
