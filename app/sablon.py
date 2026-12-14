"""HE4 – araç çıktılarının kullanıcıya gösterilen metni. Sayı ve tarihler modelden GEÇMEDEN buradan yazılır."""
from datetime import date

VERI_ARACLARI = {"izin_bakiyesi_sorgula", "izin_talebi_hazirla", "izin_taleplerimi_listele"}
_BAKIYE_ADI = {"yillik": "yıllık izniniz", "mazeret": "mazeret izniniz"}
_TUR_ADI = {"yillik": "Yıllık izin", "mazeret": "Mazeret izni"}


def _sayi(x) -> str:
    return f"{float(x):g}"


def _tarih(iso: str) -> str:
    return f"{date.fromisoformat(iso):%d.%m.%Y}"


def _talep(t: dict) -> str:
    return (f"{_TUR_ADI.get(t['tur'], t['tur'])}, {_tarih(t['baslangic'])} – {_tarih(t['bitis'])}, "
            f"{_sayi(t['is_gunu'])} iş günü")


def _bakiye(c: dict) -> str:
    satirlar = [f"Kalan {_BAKIYE_ADI.get(b['tur'], b['tur'])}: {_sayi(b['kalan_gun'])} gün (hak {_sayi(b['hak_gun'])}, "
                f"kullanılan {_sayi(b['kullanilan_gun'])}, onay bekleyen {_sayi(b['onay_bekleyen_gun'])})"
                for b in sorted(c.get("bakiyeler", []), key=lambda b: b["tur"] != "yillik")]
    return "\n".join(satirlar) or f"{c.get('yil')} yılı için izin bakiyesi kaydı bulunamadı."


def veri_metni(arac_izi: list[dict]) -> str:
    """Her veri aracının son başarılı çıktısı; taslak hiç oluşmadıysa son hata iletisi."""
    son: dict[str, dict] = {}
    for a in arac_izi:
        ad, c = a["arac"], a["cikti"]
        if ad in VERI_ARACLARI and ("hata" not in c or "hata" in son.get(ad, {"hata": 1})):
            son[ad] = c
    bloklar = []
    for ad, c in son.items():
        if "hata" in c:
            if ad == "izin_talebi_hazirla" and not str(c["hata"]).startswith("Geçersiz parametre"):
                bloklar.append(f"Taslak oluşturulamadı: {c['hata']}")
        elif ad == "izin_bakiyesi_sorgula":
            bloklar.append(_bakiye(c))
        elif ad == "izin_talebi_hazirla":
            not_ = f" ({c['tarih_notu']})" if c.get("tarih_notu") else ""
            bloklar.append(f"Taslak izin talebiniz: {_talep(c)}{not_}. Göndermek için ekrandaki \"Onayla\" düğmesine "
                           "basın.")
        else:
            talepler = c.get("talepler", [])
            bloklar.append("İzin talepleriniz:\n" + "\n".join(f"- {_talep(t)}: {t['durum']}" for t in talepler)
                           if talepler else "Kayıtlı izin talebiniz yok.")
    return "\n\n".join(bloklar)
