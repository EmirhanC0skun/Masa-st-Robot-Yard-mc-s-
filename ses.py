# -*- coding: utf-8 -*-
"""
Türkçe seslendirme (İster 4) ve bildirim sesi.
espeak-ng ile WAV üretilir, aplay ile USB ses kartından çalınır.
Konuşma sırasında 'konusuyor' bayrağı açıktır; dinleyici bu sürede
mikrofonu yok sayar (robot kendi sesini komut sanmasın).
"""
import math
import os
import re
import struct
import subprocess
import tempfile
import threading
import time
import wave

from yardimci import tr_kucuk


class Seslendirici(object):
    def __init__(self, ses_karti, ses="tr", hiz=150, perde=60, sessiz=False):
        self.ses_karti = ses_karti
        self.ses = ses
        self.hiz = hiz
        self.perde = perde
        self.sessiz = sessiz
        self.konusuyor = threading.Event()
        self._kesildi = threading.Event()
        self._oynatici = None          # çalan aplay süreci (kesmek için)
        self._konusulan = []           # şu an söylenen cümlenin kelimeleri (yankı kontrolü)
        self._kilit = threading.Lock()
        gecici = tempfile.gettempdir()
        self._konusma_wav = os.path.join(gecici, "robot_konusma.wav")
        self._bip_wav = os.path.join(gecici, "robot_bip.wav")
        self._bip_olustur()

    def konus(self, metin, basladi=None):
        """
        Metni seslendirir, konuşma bitene (ya da kesilene) kadar bekler.
        basladi(sure): ses çalmaya başlarken konuşmanın süresiyle çağrılır (altyazı kaydırma için).
        Konuşma kullanıcı tarafından kesildiyse True döner.
        """
        print("[ROBOT] " + metin)
        if self.sessiz or not metin:
            if basladi:
                basladi(max(1.5, len(metin) / 14.0))   # yaklaşık konuşma süresi
            return False
        with self._kilit:
            self._kesildi.clear()
            self._konusulan = re.sub(r"[^\w\s]", " ", tr_kucuk(metin)).split()
            self.konusuyor.set()
            try:
                # Metni komut satırı yerine stdin'den UTF-8 olarak veriyoruz;
                # böylece Türkçe karakterler dil ayarından bağımsız doğru gider.
                p = subprocess.Popen(
                    ["espeak-ng", "-v", self.ses, "-s", str(self.hiz), "-p", str(self.perde),
                     "-b", "1", "-w", self._konusma_wav, "--stdin"],
                    stdin=subprocess.PIPE, start_new_session=True)
                p.communicate(metin.encode("utf-8"))
                if p.returncode == 0 and not self._kesildi.is_set():
                    if basladi:
                        basladi(self._wav_suresi(self._konusma_wav))
                    self._cal(self._konusma_wav)
            except OSError:
                print("[SES] espeak-ng bulunamadı. Kurmak için: sudo apt install espeak-ng")
                self.sessiz = True
            finally:
                time.sleep(0.3)      # hoparlördeki yankı sönsün
                self._konusulan = []
                self.konusuyor.clear()
        return self._kesildi.is_set()

    def kes(self):
        """Çalan konuşmayı/sesi hemen durdurur (dinleyici thread'inden çağrılır)."""
        self._kesildi.set()
        p = self._oynatici
        if p is not None and p.poll() is None:
            try:
                p.terminate()
            except Exception:
                pass

    def yanki_mi(self, soz):
        """
        Duyulan kesme sözü, robotun şu an söylediği cümlede de geçiyor mu?
        (ör. robot "durum" derken mikrofon bunu "dur" sanabilir) -> yok sayılmalı.
        """
        kelimeler = self._konusulan
        # ifadenin TÜM kelimeleri robotun cümlesinde geçiyorsa yankı say
        return all(any(k.startswith(s) for k in kelimeler) for s in soz.split())

    @staticmethod
    def _wav_suresi(yol):
        try:
            w = wave.open(yol, "rb")
            try:
                return w.getnframes() / float(w.getframerate())
            finally:
                w.close()
        except Exception:
            return 3.0

    def bip(self, tekrar=2):
        """Süre dolduğunda çalan kısa bildirim sesi."""
        if self.sessiz:
            print("[SES] *bip*")
            return
        with self._kilit:
            self._kesildi.clear()
            self.konusuyor.set()
            try:
                for _ in range(tekrar):
                    self._cal(self._bip_wav)
            finally:
                time.sleep(0.2)
                self.konusuyor.clear()

    def _cal(self, yol):
        if self._kesildi.is_set():
            return
        try:
            p = subprocess.Popen(["aplay", "-q", "-D", self.ses_karti, yol], start_new_session=True)
        except OSError:
            print("[SES] aplay bulunamadı. Kurmak için: sudo apt install alsa-utils")
            return
        self._oynatici = p
        try:
            p.wait()
        except KeyboardInterrupt:
            p.kill()
            raise
        finally:
            self._oynatici = None

    def _bip_olustur(self):
        """880 Hz ve 1320 Hz iki tonlu kısa bir bip sesi üretir."""
        hiz = 22050
        ornekler = []
        for frekans, sure in ((880, 0.12), (0, 0.05), (1320, 0.15), (0, 0.15)):
            n = int(hiz * sure)
            for i in range(n):
                if frekans == 0:
                    deger = 0.0
                else:
                    zarf = min(1.0, i / 200.0, (n - i) / 200.0)   # tık sesi olmasın
                    deger = 0.5 * zarf * math.sin(2 * math.pi * frekans * i / hiz)
                ornekler.append(int(deger * 32767))
        try:
            w = wave.open(self._bip_wav, "wb")
            w.setnchannels(1)
            w.setsampwidth(2)
            w.setframerate(hiz)
            w.writeframes(b"".join(struct.pack("<h", s) for s in ornekler))
            w.close()
        except Exception as hata:
            print("[SES] Bip dosyası oluşturulamadı:", hata)
