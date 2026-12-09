# -*- coding: utf-8 -*-
"""
Hava durumu (İster 5) - Open-Meteo servisi, API anahtarı gerekmez.
Arka planda belirli aralıklarla güncellenir, son değer saklanır.
"""
import json
import threading
import time

from urllib.request import urlopen

# WMO hava kodları -> (Türkçe açıklama, ekran simgesi)
KODLAR = {
    0: ("açık", "gunes"),
    1: ("az bulutlu", "az_bulut"),
    2: ("parçalı bulutlu", "az_bulut"),
    3: ("kapalı", "bulut"),
    45: ("sisli", "sis"), 48: ("sisli", "sis"),
    51: ("hafif çisentili", "yagmur"), 53: ("çisentili", "yagmur"), 55: ("yoğun çisentili", "yagmur"),
    56: ("dondurucu çisentili", "yagmur"), 57: ("dondurucu çisentili", "yagmur"),
    61: ("hafif yağmurlu", "yagmur"), 63: ("yağmurlu", "yagmur"), 65: ("şiddetli yağmurlu", "yagmur"),
    66: ("dondurucu yağmurlu", "yagmur"), 67: ("dondurucu yağmurlu", "yagmur"),
    71: ("hafif karlı", "kar"), 73: ("karlı", "kar"), 75: ("yoğun karlı", "kar"), 77: ("kar taneli", "kar"),
    80: ("hafif sağanaklı", "yagmur"), 81: ("sağanaklı", "yagmur"), 82: ("şiddetli sağanaklı", "yagmur"),
    85: ("kar sağanaklı", "kar"), 86: ("yoğun kar sağanaklı", "kar"),
    95: ("gök gürültülü fırtınalı", "firtina"),
    96: ("dolulu fırtınalı", "firtina"), 99: ("dolulu fırtınalı", "firtina"),
}


class HavaDurumu(object):
    def __init__(self, enlem, boylam, sehir, guncelleme_dk=30):
        self.enlem = enlem
        self.boylam = boylam
        self.sehir = sehir
        self.aralik = guncelleme_dk * 60
        self.kilit = threading.Lock()
        self._veri = None
        self._calisiyor = False

    def url(self):
        return ("https://api.open-meteo.com/v1/forecast"
                "?latitude={:.4f}&longitude={:.4f}"
                "&current=temperature_2m,weather_code,is_day"
                "&timezone=auto").format(self.enlem, self.boylam)

    def guncelle(self):
        """Başarılıysa True döner. Hata olursa son bilinen değer korunur."""
        try:
            yanit = urlopen(self.url(), timeout=10)
            try:
                j = json.loads(yanit.read().decode("utf-8"))
            finally:
                yanit.close()
            c = j["current"]
            kod = int(c["weather_code"])
            aciklama, simge = KODLAR.get(kod, ("bilinmiyor", "bulut"))
            veri = {
                "sicaklik": float(c["temperature_2m"]),
                "kod": kod,
                "aciklama": aciklama,
                "simge": simge,
                "gunduz": bool(c.get("is_day", 1)),
                "zaman": time.time(),
            }
            with self.kilit:
                self._veri = veri
            print("[HAVA] {}: {:.1f}°C, {}".format(self.sehir, veri["sicaklik"], aciklama))
            return True
        except Exception as hata:
            print("[HAVA] Güncellenemedi:", hata)
            return False

    def ozet(self):
        """Son hava bilgisi (dict) ya da None. 3 saatten eskiyse None."""
        with self.kilit:
            v = self._veri
        if v is None or time.time() - v["zaman"] > 3 * 3600:
            return None
        return dict(v)

    def baslat(self):
        self._calisiyor = True
        t = threading.Thread(target=self._dongu)
        t.daemon = True
        t.start()

    def durdur(self):
        self._calisiyor = False

    def _dongu(self):
        while self._calisiyor:
            basarili = self.guncelle()
            bekle = self.aralik if basarili else 60   # hata olursa 1 dk sonra tekrar dene
            for _ in range(int(bekle)):
                if not self._calisiyor:
                    return
                time.sleep(1)
