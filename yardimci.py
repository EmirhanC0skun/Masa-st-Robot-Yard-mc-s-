# -*- coding: utf-8 -*-
"""Küçük yardımcı fonksiyonlar: Türkçe tarih, süre metni, küçük harf."""

AYLAR = ["Ocak", "Şubat", "Mart", "Nisan", "Mayıs", "Haziran",
         "Temmuz", "Ağustos", "Eylül", "Ekim", "Kasım", "Aralık"]
GUNLER = ["Pazartesi", "Salı", "Çarşamba", "Perşembe", "Cuma",
          "Cumartesi", "Pazar"]


def tr_kucuk(metin):
    """Türkçe'ye uygun küçük harfe çevirme (I -> ı, İ -> i)."""
    return metin.replace("I", "ı").replace("İ", "i").lower()


def tarih_metni(dt):
    """27 Kasım Cuma"""
    return "{} {} {}".format(dt.day, AYLAR[dt.month - 1], GUNLER[dt.weekday()])


def saat_konusma_metni(dt):
    """Seslendirme için: 'Saat 18 05'"""
    return "{} {:02d}".format(dt.hour, dt.minute)


def sure_metni(saniye):
    """Saniyeyi konuşma diline çevirir: '1 saat 5 dakika', '3 dakika 20 saniye'."""
    saniye = int(round(saniye))
    saat, kalan = divmod(saniye, 3600)
    dakika, sn = divmod(kalan, 60)
    parcalar = []
    if saat:
        parcalar.append("{} saat".format(saat))
    if dakika:
        parcalar.append("{} dakika".format(dakika))
    if sn and not saat:
        parcalar.append("{} saniye".format(sn))
    if not parcalar:
        return "0 saniye"
    return " ".join(parcalar)


def sure_sifati(saniye):
    """'25 dakikalık', '1 saatlik', '6 saniyelik' (Türkçe ünlü uyumuna göre)."""
    metin = sure_metni(saniye)
    return metin + ("lık" if metin.endswith("dakika") else "lik")


def sayac_metni(saniye):
    """Ekran için: 24:13 veya 1:05:00"""
    saniye = max(0, int(saniye))
    saat, kalan = divmod(saniye, 3600)
    dakika, sn = divmod(kalan, 60)
    if saat:
        return "{}:{:02d}:{:02d}".format(saat, dakika, sn)
    return "{:02d}:{:02d}".format(dakika, sn)
