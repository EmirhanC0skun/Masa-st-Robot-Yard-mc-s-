# -*- coding: utf-8 -*-
"""
Ekran güncelleme döngüsü (ayrı bir thread'de çalışır).
Diğer parçalar sadece durum bildirir (yüz, dinliyor, altyazı);
çizim ve SPI'a gönderme işi sadece bu thread'de yapılır.
"""
import datetime
import random
import subprocess
import threading
import time

import yuzler
from yardimci import tarih_metni


class Arayuz(object):
    def __init__(self, ekran=None, hava=None, sayac=None, tazeleme_sn=20):
        self.ekran = ekran          # None ise ekransız mod (bilgisayarda test için)
        self.hava = hava
        self.sayac = sayac
        self.kilit = threading.Lock()

        self._varsayilan_yuz = "uykulu"
        self._gecici_yuz = None
        self._gecici_bitis = 0.0
        self._altyazi = None
        self._altyazi_bitis = 0.0
        self._altyazi_bas = None      # konuşmanın başladığı an (altyazı kaydırma)
        self._altyazi_sure = None
        self._dinliyor = False
        self._mod = "normal"

        self._sonraki_kirpma = time.time() + random.uniform(3, 6)
        self._kirpma_bitis = 0.0
        self._son_anahtarlar = None
        self._tazeleme_sn = tazeleme_sn
        self._son_tazeleme = time.time()
        self._tazele_istendi = False
        self._sifirla_istendi = False
        self._son_oc_kontrol = 0.0
        self._oc_sayisi = None
        self._calisiyor = False
        self._thread = None
        self.son_goruntu = None

    # ---------------- durum bildirme ----------------
    def varsayilan_yuz(self, ifade):
        """Robotun 'boştaki' yüzü: uyanıkken normal, uykudayken uykulu."""
        with self.kilit:
            self._varsayilan_yuz = ifade

    def bosta_yuzu(self):
        with self.kilit:
            return self._varsayilan_yuz

    def tepki_goster(self, ifade, metin=None, sure=60.0):
        """Geçici yüz (ve altyazı). Konuşma bitince tepki_bitti() ile kısaltılır."""
        with self.kilit:
            self._gecici_yuz = ifade
            self._gecici_bitis = time.time() + sure
            if metin:
                self._altyazi = metin
                self._altyazi_bitis = time.time() + sure
                self._altyazi_bas = None
                self._altyazi_sure = None

    def altyazi_zamanla(self, sure):
        """Konuşma şimdi başlıyor ve 'sure' saniye sürecek: uzun altyazı bu sürede kayar."""
        with self.kilit:
            self._altyazi_bas = time.time()
            self._altyazi_sure = max(0.5, sure)

    def tepki_bitti(self, kalma=2.5):
        """Konuşma bitti: yüz ve altyazı 'kalma' saniye daha görünsün."""
        bitis = time.time() + kalma
        with self.kilit:
            self._gecici_bitis = min(self._gecici_bitis, bitis)
            self._altyazi_bitis = min(self._altyazi_bitis, bitis)
            # hoparlör çok akım çektiğinde ekran sıfırlanabiliyor; konuşmadan sonra tazele
            self._tazele_istendi = True

    def mod_ayarla(self, mod):
        with self.kilit:
            self._mod = mod

    def ekrani_sifirla(self):
        """Ekranı bir sonraki döngüde donanımsal olarak sıfırlat (ör. açılış tamamlanınca)."""
        with self.kilit:
            self._sifirla_istendi = True

    def dinliyor(self, deger):
        with self.kilit:
            self._dinliyor = bool(deger)

    # ---------------- döngü ----------------
    def baslat(self):
        self._calisiyor = True
        self._thread = threading.Thread(target=self._dongu)
        self._thread.daemon = True
        self._thread.start()

    def durdur(self):
        self._calisiyor = False
        if self._thread:
            self._thread.join(timeout=2)
        if self.ekran:
            self.ekran.kapat()

    def _durum_topla(self):
        simdi = time.time()
        with self.kilit:
            if self._gecici_yuz and simdi < self._gecici_bitis:
                ifade = self._gecici_yuz
            else:
                ifade = self._varsayilan_yuz
            altyazi = self._altyazi if simdi < self._altyazi_bitis else None
            ilerleme = None
            if altyazi and self._altyazi_bas is not None:
                oran = (simdi - self._altyazi_bas) / self._altyazi_sure
                ilerleme = round(max(0.0, min(1.0, oran)) * 20) / 20.0   # 0.05 adımlarla
            dinliyor = self._dinliyor
            mod = self._mod

        if simdi >= self._sonraki_kirpma:
            self._kirpma_bitis = simdi + 0.18
            self._sonraki_kirpma = simdi + random.uniform(3, 7)
        kirp = simdi < self._kirpma_bitis and ifade in yuzler.KIRPAN_IFADELER
        if ifade == "uykulu":
            adim = int(simdi) % 3              # Z harfleri
        elif ifade == "anlatiyor":
            adim = int(simdi * 2.5) % 2        # konuşan ağız
        elif ifade == "dusunuyor":
            adim = int(simdi * 2) % 4          # düşünme noktaları
        else:
            adim = 0

        dt = datetime.datetime.now()
        return {
            "yuz": ifade,
            "kirp": kirp,
            "adim": adim,
            "saat": dt.strftime("%H:%M"),
            "tarih": tarih_metni(dt),
            "hava": self.hava.ozet() if self.hava else None,
            "dinliyor": dinliyor,
            "mod": mod,
            "altyazi": altyazi,
            "altyazi_ilerleme": ilerleme,
            "sayac": self.sayac.durum() if self.sayac else None,
            "bekleyen": self.sayac.bekleyen() if self.sayac else None,
        }

    @staticmethod
    def _anahtarlar(durum):
        hava = durum["hava"]
        hava_k = None if not hava else (int(round(hava["sicaklik"])), hava["simge"], hava.get("gunduz"))
        sayac = durum["sayac"]
        sayac_k = None if not sayac else (sayac[0], int(sayac[1]))
        bekleyen = durum.get("bekleyen")
        bekleyen_k = None if not bekleyen else int(bekleyen[0])
        return {
            "ust": (durum["saat"], hava_k, durum["dinliyor"], durum.get("mod")),
            "yuz": (durum["yuz"], durum["kirp"], durum["adim"]),
            "alt": (durum["altyazi"], durum.get("altyazi_ilerleme"), sayac_k, bekleyen_k, durum["tarih"]),
        }

    @staticmethod
    def _oc_alarm_sayisi():
        """Çekirdek kayıtlarındaki aşırı akım (OC ALARM) uyarısı sayısı; okunamazsa None."""
        try:
            cikti = subprocess.check_output(["dmesg"], stderr=subprocess.DEVNULL)
            return cikti.count(b"OC ALARM")
        except Exception:
            return None

    def _gerekirse_tazele(self):
        if self.ekran is None:
            return
        simdi = time.time()
        with self.kilit:
            istendi = self._tazele_istendi
            self._tazele_istendi = False
            sifirla = self._sifirla_istendi
            self._sifirla_istendi = False

        # Aşırı akım uyarısı geldiyse ekran büyük ihtimalle sıfırlanmıştır: donanımsal yeniden başlat
        if simdi - self._son_oc_kontrol >= 5:
            self._son_oc_kontrol = simdi
            sayi = self._oc_alarm_sayisi()
            if sayi is not None:
                if self._oc_sayisi is not None and sayi > self._oc_sayisi:
                    print("[GÜÇ] Aşırı akım uyarısı (OC ALARM) algılandı, ekran yeniden başlatılıyor.")
                    sifirla = True
                self._oc_sayisi = sayi

        if sifirla:
            self.ekran.yeniden_baslat()
            self._son_tazeleme = simdi
            self._son_anahtarlar = None
        elif istendi or simdi - self._son_tazeleme >= self._tazeleme_sn:
            self.ekran.tazele()
            self._son_tazeleme = simdi
            self._son_anahtarlar = None     # sonraki karede tüm ekranı yeniden gönder

    def _dongu(self):
        while self._calisiyor:
            try:
                self._gerekirse_tazele()
                durum = self._durum_topla()
                anahtarlar = self._anahtarlar(durum)
                if anahtarlar != self._son_anahtarlar:
                    img = yuzler.ekran_ciz(durum)
                    self.son_goruntu = img
                    if self.ekran is not None:
                        if self._son_anahtarlar is None:
                            self.ekran.goster(img)
                        else:
                            for bolge, kutu in yuzler.BOLGELER.items():
                                if anahtarlar[bolge] != self._son_anahtarlar[bolge]:
                                    self.ekran.goster(img, kutu)
                    self._son_anahtarlar = anahtarlar
            except Exception as hata:
                print("[EKRAN] Hata:", hata)
                time.sleep(1)
            time.sleep(0.05)
