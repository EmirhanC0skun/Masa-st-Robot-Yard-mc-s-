# -*- coding: utf-8 -*-
"""
Araştırma modu istemcisi.

Kullanıcının sorusunu uzaktaki bir dil modeline gönderir. OpenAI uyumlu
"chat completions" API'si konuşan her servisle çalışır; hangi servisin
kullanılacağı config.py'deki ARASTIRMA_* ayarlarıyla seçilir:
  - GitHub Copilot (copilot-api gibi bir proxy üzerinden)
  - Google Gemini (OpenAI uyumlu uç nokta)
  - Azure OpenAI / diğerleri

API anahtarı koda yazılmaz; ayrı bir dosyadan (api_anahtari.txt) okunur.
Robot konuşmanın son birkaç soru-cevabını hatırlar, böylece "peki ya ...?"
gibi devam soruları da anlaşılır.
"""
import json
import os
import re
import socket
from urllib.request import Request, urlopen
from urllib.error import HTTPError, URLError


class ArastirmaHatasi(Exception):
    """tur: 'ayar', 'istek', 'baglanti', 'yetki', 'limit', 'cevap'"""

    def __init__(self, tur, ayrinti=""):
        Exception.__init__(self, "{}: {}".format(tur, ayrinti))
        self.tur = tur
        self.ayrinti = ayrinti


class Arastirmaci(object):
    def __init__(self, adres, model, anahtar_dosyasi="", anahtar_basligi="Authorization",
                 zaman_asimi=30, maks_token=250, sistem_mesaji="", gecmis_uzunlugu=6,
                 ek_parametreler=None):
        self.adres = (adres or "").strip()
        self.model = (model or "").strip()
        self.anahtar_dosyasi = anahtar_dosyasi
        self.anahtar_basligi = anahtar_basligi
        self.zaman_asimi = zaman_asimi
        self.maks_token = maks_token
        self.sistem_mesaji = sistem_mesaji
        self.gecmis_uzunlugu = gecmis_uzunlugu
        self.ek_parametreler = dict(ek_parametreler or {})
        self.gecmis = []   # [{"role": "user"/"assistant", "content": ...}, ...]

    # ---------------- ayar kontrolü ----------------
    def ayar_eksigi(self):
        """Eksik ayar varsa açıklamasını, yoksa None döner."""
        if not self.adres:
            return "config.py içinde ARASTIRMA_API_ADRESI boş"
        if not self.model:
            return "config.py içinde ARASTIRMA_MODEL boş"
        return None

    def _anahtar(self):
        if not self.anahtar_dosyasi or not os.path.exists(self.anahtar_dosyasi):
            return ""
        with open(self.anahtar_dosyasi, encoding="utf-8") as f:
            return f.read().strip()

    # ---------------- konuşma geçmişi ----------------
    def sifirla(self):
        self.gecmis = []

    # ---------------- soru sor ----------------
    def sor(self, soru):
        eksik = self.ayar_eksigi()
        if eksik:
            raise ArastirmaHatasi("ayar", eksik)

        mesajlar = []
        if self.sistem_mesaji:
            mesajlar.append({"role": "system", "content": self.sistem_mesaji})
        mesajlar.extend(self.gecmis)
        mesajlar.append({"role": "user", "content": soru})

        govde = {
            "model": self.model,
            "messages": mesajlar,
            "max_tokens": self.maks_token,
            "temperature": 0.5,
        }
        govde.update(self.ek_parametreler)
        basliklar = {"Content-Type": "application/json"}
        anahtar = self._anahtar()
        if anahtar:
            if self.anahtar_basligi.lower() == "authorization":
                basliklar["Authorization"] = "Bearer " + anahtar
            else:
                basliklar[self.anahtar_basligi] = anahtar

        istek = Request(self.adres, data=json.dumps(govde).encode("utf-8"), headers=basliklar)
        try:
            yanit = urlopen(istek, timeout=self.zaman_asimi)
            try:
                j = json.loads(yanit.read().decode("utf-8"))
            finally:
                yanit.close()
        except HTTPError as hata:
            try:
                ayrinti = hata.read().decode("utf-8", "replace")[:300]
            except Exception:
                ayrinti = ""
            if hata.code in (401, 403):
                raise ArastirmaHatasi("yetki", "HTTP {} {}".format(hata.code, ayrinti))
            if hata.code == 429:
                raise ArastirmaHatasi("limit", "HTTP 429 {}".format(ayrinti))
            if hata.code in (400, 404):
                # genellikle yanlış model adı ya da desteklenmeyen parametre
                raise ArastirmaHatasi("istek", "HTTP {} {}".format(hata.code, ayrinti))
            raise ArastirmaHatasi("baglanti", "HTTP {} {}".format(hata.code, ayrinti))
        except (URLError, socket.timeout, OSError) as hata:
            raise ArastirmaHatasi("baglanti", str(hata))
        except ValueError as hata:
            raise ArastirmaHatasi("cevap", "JSON okunamadı: {}".format(hata))

        try:
            ham = j["choices"][0]["message"]["content"] or ""
        except (KeyError, IndexError, TypeError):
            raise ArastirmaHatasi("cevap", str(j)[:300])

        cevap = self.temizle(ham)
        if not cevap:
            raise ArastirmaHatasi("cevap", "boş cevap")

        self.gecmis.append({"role": "user", "content": soru})
        self.gecmis.append({"role": "assistant", "content": cevap})
        if len(self.gecmis) > self.gecmis_uzunlugu:
            self.gecmis = self.gecmis[-self.gecmis_uzunlugu:]
        return cevap

    @staticmethod
    def temizle(metin, maks_karakter=600):
        """Sesli okunacak hale getirir: markdown işaretleri, listeler, fazla boşluklar gider."""
        metin = re.sub(r"```.*?```", " ", metin, flags=re.S)          # kod blokları
        metin = re.sub(r"^\s*[-*•]\s+", "", metin, flags=re.M)         # madde işaretleri
        metin = re.sub(r"^\s*#+\s*", "", metin, flags=re.M)            # başlıklar
        metin = re.sub(r"[*_`>#\[\]]", "", metin)                       # kalan işaretler
        metin = re.sub(r"\(https?://[^)]*\)|https?://\S+", "", metin)   # bağlantılar
        metin = " ".join(metin.split())
        if len(metin) > maks_karakter:
            kesik = metin[:maks_karakter]
            son = max(kesik.rfind(". "), kesik.rfind("! "), kesik.rfind("? "))
            metin = kesik[:son + 1] if son > maks_karakter // 2 else kesik.rsplit(" ", 1)[0] + "..."
        return metin.strip()
