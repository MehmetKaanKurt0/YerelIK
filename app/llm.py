"""Yerel büyük dil modeli istemcisi (Ollama). Hiçbir veri şirket dışına çıkmaz (NFR-01)."""
import time
from dataclasses import dataclass, field

import httpx

from .config import settings


@dataclass
class LLMYanit:
    icerik: str
    arac_cagrilari: list[dict] = field(default_factory=list)  # [{"name":..., "arguments":{...}}]
    sure_s: float = 0.0
    uretilen_token: int = 0
    girdi_token: int = 0
    ham: dict | None = None
    kesildi: bool = False  # üretim uzunluk sınırında yarıda kaldı


def _dusunmesiz(metin: str) -> str:
    """İçeriğe karışmış <think> bloğunu (açılışı eksik olsa da) atar."""
    return metin.rsplit("</think>", 1)[-1].strip() if "</think>" in metin else metin


class OllamaLLM:
    def __init__(self, model: str | None = None, url: str | None = None,
                 transport: httpx.AsyncBaseTransport | None = None):
        self.model = model or settings.llm_model
        self.url = (url or settings.ollama_url).rstrip("/")
        self.transport = transport  # testlerde sahte taşıma

    async def sohbet(self, mesajlar: list[dict], araclar: list[dict] | None = None, bicim: str | None = None) -> LLMYanit:
        sinir = settings.llm_num_predict_json if bicim else settings.llm_num_predict
        govde = {"model": self.model, "messages": mesajlar, "stream": False,
                 "options": {"temperature": settings.llm_temperature, "seed": settings.llm_seed, "num_predict": sinir}}
        if araclar:
            govde["tools"] = araclar
        # 'think' sohbette GÖNDERİLMEZ: Ollama düşünme çıktısını ayrı alana koyar ve burada yok sayılır. Yalnız-düşünen
        # modellerde think=false düşünmeyi kapatmaz, akıl yürütmeyi cevabın içine taşır (sistem istemi sızabilir).
        if bicim:  # ör. "json": biçim kısıtı çıktıyı doğrudan JSON'a zorlar, düşünme istenmez
            govde["format"] = bicim
            govde["think"] = False
        t0 = time.perf_counter()
        async with httpx.AsyncClient(timeout=settings.llm_timeout_s, transport=self.transport) as c:
            r = await c.post(f"{self.url}/api/chat", json=govde)
            r.raise_for_status()
            veri = r.json()
        msg = veri.get("message", {})
        cagrilar = [{"name": tc["function"]["name"], "arguments": tc["function"].get("arguments") or {}}
                    for tc in msg.get("tool_calls") or []]
        return LLMYanit(icerik=_dusunmesiz(msg.get("content", "") or ""), arac_cagrilari=cagrilar,
                        sure_s=time.perf_counter() - t0, uretilen_token=veri.get("eval_count", 0),
                        girdi_token=veri.get("prompt_eval_count", 0), ham=veri,
                        kesildi=veri.get("done_reason") == "length")


class SahteLLM:
    """Birim testleri için senaryolu model: önceden verilen yanıtları sırayla döndürür."""

    def __init__(self, senaryo: list[LLMYanit]):
        self.senaryo = list(senaryo)
        self.gorulen: list[list[dict]] = []

    async def sohbet(self, mesajlar, araclar=None, bicim=None) -> LLMYanit:
        self.gorulen.append([dict(m) for m in mesajlar])
        return self.senaryo.pop(0) if self.senaryo else LLMYanit(icerik="(senaryo bitti)")
