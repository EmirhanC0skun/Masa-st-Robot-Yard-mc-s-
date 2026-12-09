#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Ekran tanılama testi. Robot programından bağımsızdır: mikrofon, konuşma tanıma,
seslendirme kullanmaz (sadece --ses verilirse hoparlörden sürekli ton çalar).

    sudo python3 ekran_tanilama.py                  # 8 MHz, 90 saniye
    sudo python3 ekran_tanilama.py --hiz 4000000    # daha yavaş SPI
    sudo python3 ekran_tanilama.py --ses            # aynı anda hoparlörden ses (amfi yük testi)
    sudo python3 ekran_tanilama.py --sure 180

Ekranda görünenler:
  - Sol üstte "SOL ÜST" yazısı  -> sağ üstte görünüyorsa görüntü ayna gibi ters (ayar bozulmuş)
  - KIRMIZI / YEŞİL / MAVİ şeritler -> renkler yazılarla uyuşmuyorsa renk ayarı bozulmuş
  - Altta saniye sayacı -> sayaç duruyorsa ya da ekran beyazsa ekran veri almıyor / sıfırlanmış

Görüntü bozulduğu anda terminalde Enter'a basın: o an zaman damgasıyla kaydedilir.
Test boyunca ekran ayarları YENİDEN GÖNDERİLMEZ; böylece bozulma olursa ekranda kalır ve görülür.
"""
import argparse
import subprocess
import sys
import threading
import time

from PIL import Image, ImageDraw

import config
import yuzler
from ekran import Ekran


def oc_sayisi():
    try:
        return subprocess.check_output(["dmesg"], stderr=subprocess.DEVNULL).count(b"OC ALARM")
    except Exception:
        return None


def desen(sn, hiz, oc_artis):
    W, H = yuzler.W, yuzler.H
    img = Image.new("RGB", (W, H), (0, 0, 0))
    d = ImageDraw.Draw(img)
    d.text((6, 4), "SOL ÜST", font=yuzler.font(20), fill=(255, 255, 255))
    d.polygon([(6, 30), (26, 30), (6, 50)], fill=(255, 255, 255))   # sol üst köşeyi gösteren ok
    for i, (ad, renk, yazi) in enumerate((("KIRMIZI", (255, 0, 0), (255, 255, 255)),
                                         ("YEŞİL", (0, 255, 0), (0, 0, 0)),
                                         ("MAVİ", (0, 0, 255), (255, 255, 255)))):
        y0 = 60 + i * 45
        d.rectangle((0, y0, W - 1, y0 + 40), fill=renk)
        w, _ = yuzler.yazi_boyutu(d, ad, yuzler.font(22))
        d.text(((W - w) // 2, y0 + 8), ad, font=yuzler.font(22), fill=yazi)
    alt = "{:3d} sn   {:.0f} MHz   OC +{}".format(int(sn), hiz / 1e6,
                                                   "?" if oc_artis is None else oc_artis)
    d.text((8, 205), alt, font=yuzler.font(20), fill=(255, 220, 0))
    return img


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--hiz", type=int, default=config.EKRAN_SPI_HIZ, help="SPI hızı (Hz)")
    ap.add_argument("--sure", type=int, default=90, help="test süresi (sn)")
    ap.add_argument("--ses", action="store_true", help="hoparlörden sürekli ton çal")
    args = ap.parse_args()

    print("Ekran tanılama: {:.0f} MHz, {} sn{}".format(args.hiz / 1e6, args.sure,
                                                      ", hoparlörde ses AÇIK" if args.ses else ""))
    print("Görüntü bozulduğu anda Enter'a basın. Erken bitirmek için Ctrl+C.\n")

    ekran = Ekran(bus=config.EKRAN_SPI_BUS, cs=config.EKRAN_SPI_CS, dc_pin=config.EKRAN_DC_PIN,
                  reset_pin=config.EKRAN_RESET_PIN, hiz=args.hiz, yon=config.EKRAN_YON)
    baslangic = time.time()
    oc_ilk = oc_sayisi()
    isaretler = []

    def enter_dinle():
        while True:
            if not sys.stdin.readline():
                return
            t = time.time() - baslangic
            isaretler.append(t)
            print("[İŞARET] {:.1f}. saniyede bozulma işaretlendi".format(t))

    th = threading.Thread(target=enter_dinle)
    th.daemon = True
    th.start()

    ses = None
    if args.ses:
        ses = subprocess.Popen(["speaker-test", "-D", config.SES_KARTI, "-c", "2", "-t", "sine",
                                "-f", "440"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                               start_new_session=True)

    son_oc = oc_ilk
    ekran.goster(desen(0, args.hiz, 0))
    try:
        while time.time() - baslangic < args.sure:
            time.sleep(1)
            sn = time.time() - baslangic
            oc = oc_sayisi()
            artis = None if (oc is None or oc_ilk is None) else oc - oc_ilk
            if oc is not None and son_oc is not None and oc > son_oc:
                print("[GÜÇ] {:.1f}. saniyede aşırı akım uyarısı (toplam +{})".format(sn, artis))
            son_oc = oc
            # sadece alt satır güncellenir; ayarlar yeniden gönderilmez
            ekran.goster(desen(sn, args.hiz, artis), (0, 200, yuzler.W, yuzler.H))
    except KeyboardInterrupt:
        pass
    finally:
        if ses:
            ses.terminate()

    oc_son = oc_sayisi()
    print("\n--- SONUÇ ---")
    print("Süre: {:.0f} sn, SPI: {:.0f} MHz, ses: {}".format(time.time() - baslangic, args.hiz / 1e6,
                                                            "açık" if args.ses else "kapalı"))
    if oc_ilk is not None and oc_son is not None:
        print("Aşırı akım uyarısı (OC ALARM) artışı: {}".format(oc_son - oc_ilk))
    print("İşaretlenen bozulmalar: {}".format(
        ", ".join("{:.1f} sn".format(t) for t in isaretler) if isaretler else "yok"))


if __name__ == "__main__":
    main()
