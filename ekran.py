# -*- coding: utf-8 -*-
"""
ILI9341 SPI ekran sürücüsü (Jetson Nano).
ekran_test.py'de denediğimiz kodun düzenlenmiş hali.
Bölgesel güncelleme destekler: sadece değişen kısım gönderilir.
"""
import time
import numpy as np


class Ekran(object):
    def __init__(self, genislik=320, yukseklik=240, bus=0, cs=0,
                 dc_pin=31, reset_pin=29, hiz=16000000, yon=0x28):
        import spidev
        import Jetson.GPIO as GPIO

        self.GPIO = GPIO
        self.W = genislik
        self.H = yukseklik
        self.dc = dc_pin
        self.rst = reset_pin
        self.yon = yon

        GPIO.setwarnings(False)
        GPIO.setmode(GPIO.BOARD)
        GPIO.setup(self.dc, GPIO.OUT)
        GPIO.setup(self.rst, GPIO.OUT)

        self.spi = spidev.SpiDev()
        self.spi.open(bus, cs)
        self.spi.max_speed_hz = hiz
        self.spi.mode = 0
        # spidev 3.5+ büyük veriyi kendisi parçalara bölebiliyor (daha hızlı)
        self._writebytes2 = hasattr(self.spi, "writebytes2")

        self._baslat()

    # ---------------- düşük seviye ----------------
    def _gonder(self, veri, veri_mi):
        self.GPIO.output(self.dc, self.GPIO.HIGH if veri_mi else self.GPIO.LOW)
        if self._writebytes2:
            self.spi.writebytes2(veri)
        else:
            for i in range(0, len(veri), 4096):
                self.spi.writebytes(list(veri[i:i + 4096]))

    def _komut(self, kod, *parametreler):
        self._gonder(bytes([kod]), False)
        if parametreler:
            self._gonder(bytes(parametreler), True)

    def _baslat(self):
        G = self.GPIO
        G.output(self.rst, 1); time.sleep(0.01)
        G.output(self.rst, 0); time.sleep(0.01)
        G.output(self.rst, 1); time.sleep(0.12)
        self._komut(0x01); time.sleep(0.15)   # yazılımsal sıfırlama
        self._komut(0xC0, 0x23)
        self._komut(0xC1, 0x10)
        self._komut(0xC5, 0x3E, 0x28)
        self._komut(0xC7, 0x86)
        self._komut(0x36, self.yon)           # yön
        self._komut(0x3A, 0x55)               # 16 bit renk
        self._komut(0x11); time.sleep(0.12)   # uykudan çık
        self._komut(0x29)                     # ekranı aç

    def yeniden_baslat(self):
        """RESET pini ile donanımsal sıfırlama + tüm ayarlar (ekran bir an kararır)."""
        self._baslat()

    def tazele(self):
        """
        Ekran ayarlarını donanımsal sıfırlama YAPMADAN yeniden gönderir.
        Güç dalgalanması ya da gevşek kablo yüzünden ekran kendini sıfırlarsa
        (beyaz ekran), bu çağrıdan sonra tekrar görüntü gösterebilir.
        Ekran zaten çalışıyorsa görünür bir etkisi olmaz.
        """
        self._komut(0xC0, 0x23)
        self._komut(0xC1, 0x10)
        self._komut(0xC5, 0x3E, 0x28)
        self._komut(0xC7, 0x86)
        self._komut(0x36, self.yon)
        self._komut(0x3A, 0x55)
        self._komut(0x11); time.sleep(0.12)
        self._komut(0x29)

    # ---------------- dışarıya açık ----------------
    def goster(self, img, kutu=None):
        """
        img: W x H boyutunda PIL görüntüsü.
        kutu: (x0, y0, x1, y1) verilirse sadece o bölge gönderilir (x1, y1 hariç).
        """
        if kutu is None:
            kutu = (0, 0, self.W, self.H)
        x0, y0, x1, y1 = kutu
        parca = img.crop(kutu).convert("RGB")
        a = np.asarray(parca, dtype=np.uint16)
        renk = ((a[:, :, 0] & 0xF8) << 8) | ((a[:, :, 1] & 0xFC) << 3) | (a[:, :, 2] >> 3)
        # Yön ve renk biçimi her karede yeniden gönderilir (çok kısa). Gürültü ya da voltaj
        # düşüşü bu ayarları bozarsa (ayna görüntü, sarı/mavi yer değiştirmiş renkler)
        # bir sonraki karede kendiliğinden düzelir.
        self._komut(0x36, self.yon)
        self._komut(0x3A, 0x55)
        self._komut(0x2A, x0 >> 8, x0 & 0xFF, (x1 - 1) >> 8, (x1 - 1) & 0xFF)
        self._komut(0x2B, y0 >> 8, y0 & 0xFF, (y1 - 1) >> 8, (y1 - 1) & 0xFF)
        self._komut(0x2C)
        self._gonder(renk.astype(">u2").tobytes(), True)

    def kapat(self):
        try:
            from PIL import Image
            self.goster(Image.new("RGB", (self.W, self.H), (0, 0, 0)))
        except Exception:
            pass
        try:
            self.spi.close()
        except Exception:
            pass
