#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Yüz ifadelerini PNG olarak kaydeder (ekran ve Jetson gerekmez).
Bilgisayarda yüz tasarımını denemek için:
    python3 yuz_onizleme.py            -> onizleme/ klasörüne kaydeder

Jetson'daki ekranda sırayla göstermek için:
    sudo python3 yuz_onizleme.py --ekran
"""
import os
import sys
import time

from PIL import Image

import yuzler

ORNEK_HAVA = {"sicaklik": 12.4, "simge": "az_bulut", "gunduz": True, "aciklama": "parçalı bulutlu"}
ORNEKLER = [
    ("normal", dict(dinliyor=True, altyazi="Saat 14 32.")),
    ("mutlu", dict(dinliyor=True, altyazi="Tamam, 25 dakikalık çalışma başladı. Kolay gelsin!")),
    ("uzgun", dict(dinliyor=True, altyazi="Mola bitti, çalışmaya dönme zamanı.")),
    ("saskin", dict(dinliyor=True, altyazi="Efendim?")),
    ("uykulu", dict(dinliyor=False, sayac=("calisma", 1453, 1500 * 1.0), adim=2)),
    ("sinirli", dict(dinliyor=True, altyazi="Hey! Ben elimden geleni yapıyorum!")),
    ("arastirma", dict(dinliyor=True, mod="arastirma", altyazi="Araştırma moduna geçtim. Sorunu sorabilirsin.")),
    ("dusunuyor", dict(dinliyor=True, mod="arastirma", adim=3, altyazi="Hemen bakıyorum.")),
    ("anlatiyor", dict(dinliyor=True, mod="arastirma", altyazi_ilerleme=0.5,
                       altyazi="Ay'a ilk ayak basan kişi 1969 yılında Neil Armstrong oldu. Onu Buzz Aldrin "
                               "izledi. İkisi Apollo 11 göreviyle Ay'a gitti ve yaklaşık iki buçuk saat yüzeyde kaldı.")),
]


def ornek_durum(ifade, ek):
    durum = {"yuz": ifade, "saat": "14:32", "tarih": "27 Kasım Cuma", "hava": ORNEK_HAVA}
    durum.update(ek)
    return durum


def main():
    ekrana = "--ekran" in sys.argv
    if ekrana:
        import config
        from ekran import Ekran
        e = Ekran(bus=config.EKRAN_SPI_BUS, cs=config.EKRAN_SPI_CS, dc_pin=config.EKRAN_DC_PIN,
                  reset_pin=config.EKRAN_RESET_PIN, hiz=config.EKRAN_SPI_HIZ, yon=config.EKRAN_YON)
        for ifade, ek in ORNEKLER:
            print(ifade)
            e.goster(yuzler.ekran_ciz(ornek_durum(ifade, ek)))
            time.sleep(2.5)
        return

    klasor = os.path.join(os.path.dirname(os.path.abspath(__file__)), "onizleme")
    if not os.path.isdir(klasor):
        os.makedirs(klasor)
    resimler = []
    for ifade, ek in ORNEKLER:
        img = yuzler.ekran_ciz(ornek_durum(ifade, ek))
        img.save(os.path.join(klasor, ifade + ".png"))
        resimler.append(img)
    # hepsi tek resimde
    bosluk = 12
    satir = (len(resimler) + 2) // 3
    toplu = Image.new("RGB", (3 * yuzler.W + 4 * bosluk, satir * yuzler.H + (satir + 1) * bosluk), (60, 60, 60))
    for i, img in enumerate(resimler):
        x = bosluk + (i % 3) * (yuzler.W + bosluk)
        y = bosluk + (i // 3) * (yuzler.H + bosluk)
        toplu.paste(img, (x, y))
    toplu.save(os.path.join(klasor, "tum_yuzler.png"))
    print("Kaydedildi:", klasor)


if __name__ == "__main__":
    main()
