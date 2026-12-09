# -*- coding: utf-8 -*-
"""
Sürekli dinleme ve uyandırma kelimesi (İster 1 ve 3) - Vosk, internetsiz.

İki mod vardır:
  "uyku"  : Vosk'a sadece uyandırma ifadeleri verilir (gramer modu).
            Daha az işlemci kullanır ve yanlış uyanma azalır.
  "komut" : Serbest konuşma tanıma; söylenen cümle yazıya çevrilir.

Mikrofon sesi 'arecord' ile alınır (ek ses kütüphanesi gerekmez).
Robot konuşurken gelen ses yok sayılır.
"""
import json
import os
import subprocess
import threading
import time


class Dinleyici(object):
    def __init__(self, model_yolu, ses_karti, uyandirma_ifadeleri, olay_kuyrugu,
                 seslendirici, hiz=16000, kesme_ifadeleri=()):
        from vosk import Model, KaldiRecognizer
        try:
            from vosk import SetLogLevel
            SetLogLevel(-1)
        except ImportError:
            pass

        if not os.path.isdir(model_yolu):
            raise IOError("Vosk modeli bulunamadı: " + model_yolu)

        print("[DİNLEYİCİ] Vosk modeli yükleniyor...")
        self.model = Model(model_yolu)
        self._Tanima = KaldiRecognizer
        self.ses_karti = ses_karti
        self.hiz = hiz
        self.kuyruk = olay_kuyrugu
        self.seslendirici = seslendirici
        self.uyandirma = [i.strip() for i in uyandirma_ifadeleri]

        self._mod = "uyku"
        self._sifirla = True
        self._kilit = threading.Lock()
        self._calisiyor = False
        self._surec = None
        self.tanima = None

        eksik = self.eksik_kelimeler(model_yolu)
        if eksik:
            print("[DİNLEYİCİ] UYARI: Şu kelimeler modelin sözlüğünde yok: " + ", ".join(eksik))
            kalan = [i for i in self.uyandirma if not any(k in eksik for k in i.split())]
            if kalan:
                print("[DİNLEYİCİ] Bu kelimeleri içeren uyandırma ifadeleri devre dışı bırakıldı.")
                self.uyandirma = kalan
        self._gramer = json.dumps(self.uyandirma + ["[unk]"], ensure_ascii=False)

        # Robot konuşurken sadece bu kesme sözleri dinlenir ("sus", "dur" ...)
        self.kesme = [i.strip() for i in kesme_ifadeleri
                      if all(self._kelime_var_mi(k) for k in i.split())]
        self._kesme_gramer = json.dumps(self.kesme + ["[unk]"], ensure_ascii=False) if self.kesme else None
        self._kesme_tanima = None
        self._kesme_sayac = 0

    def eksik_kelimeler(self, model_yolu):
        """Uyandırma ifadelerindeki kelimeler modelin sözlüğünde var mı?"""
        eksik = []
        for ifade in self.uyandirma:
            for kelime in ifade.split():
                if kelime in eksik:
                    continue
                if not self._kelime_var_mi(kelime):
                    eksik.append(kelime)
        return eksik

    def _kelime_var_mi(self, kelime):
        """Vosk'un C kütüphanesindeki vosk_model_find_word fonksiyonunu kullanır."""
        try:
            import vosk
            return vosk._c.vosk_model_find_word(self.model._handle, kelime.encode("utf-8")) >= 0
        except Exception:
            return True   # kontrol edilemiyorsa uyarı verme

    # ---------------- mod ----------------
    def mod_ayarla(self, mod):
        with self._kilit:
            if mod != self._mod:
                self._mod = mod
                self._sifirla = True

    def _yeni_tanima(self):
        if self._mod == "uyku":
            self.tanima = self._Tanima(self.model, self.hiz, self._gramer)
        else:
            self.tanima = self._Tanima(self.model, self.hiz)

    # ---------------- döngü ----------------
    def baslat(self):
        self._calisiyor = True
        t = threading.Thread(target=self._dongu)
        t.daemon = True
        t.start()

    def durdur(self):
        self._calisiyor = False
        if self._surec:
            try:
                self._surec.terminate()
            except Exception:
                pass

    def _dongu(self):
        # -B: 2 saniyelik tampon; işlemci anlık yavaşlarsa ses kaybolmasın ("overrun")
        komut = ["arecord", "-q", "-D", self.ses_karti, "-f", "S16_LE",
                 "-r", str(self.hiz), "-c", "1", "-t", "raw", "-B", "2000000"]
        while self._calisiyor:
            try:
                self._surec = subprocess.Popen(komut, stdout=subprocess.PIPE,
                                               start_new_session=True)   # Ctrl+C'yi ana program yönetir
            except OSError:
                print("[DİNLEYİCİ] arecord bulunamadı (sudo apt install alsa-utils)")
                return
            print("[DİNLEYİCİ] Mikrofon açık.")
            try:
                while self._calisiyor:
                    veri = self._surec.stdout.read(4000)   # 0.125 saniyelik ses
                    if not veri:
                        if self._calisiyor:
                            print("[DİNLEYİCİ] Mikrofon akışı kesildi, yeniden açılıyor...")
                        break
                    if self.seslendirici is not None and self.seslendirici.konusuyor.is_set():
                        self._sifirla = True      # konuşma bitince temiz başla
                        self._kesme_dinle(veri)
                        continue
                    self._kesme_tanima = None
                    with self._kilit:
                        if self._sifirla or self.tanima is None:
                            self._yeni_tanima()
                            self._sifirla = False
                        mod = self._mod
                    if self.tanima.AcceptWaveform(veri):
                        sonuc = json.loads(self.tanima.Result())
                        metin = sonuc.get("text", "").replace("[unk]", " ").strip()
                        metin = " ".join(metin.split())
                        if metin:
                            self._isle(mod, metin)
            except Exception as hata:
                print("[DİNLEYİCİ] Hata:", hata)
            finally:
                try:
                    self._surec.terminate()
                except Exception:
                    pass
            time.sleep(1)

    def _kesme_sozu(self, metin):
        """Metinde (tam kelime olarak) geçen kesme sözünü döner, yoksa None."""
        aranan = " " + " ".join(metin.replace("[unk]", " ").split()) + " "
        for ifade in sorted(self.kesme, key=len, reverse=True):
            if " " + ifade + " " in aranan:
                return ifade
        return None

    def _kesme_dinle(self, veri):
        """Robot konuşurken: kesme sözü duyulursa konuşmayı durdur."""
        if not self._kesme_gramer:
            return
        if self._kesme_tanima is None:
            self._kesme_tanima = self._Tanima(self.model, self.hiz, self._kesme_gramer)
            self._kesme_sayac = 0
        if self._kesme_tanima.AcceptWaveform(veri):
            soz = self._kesme_sozu(json.loads(self._kesme_tanima.Result()).get("text", ""))
            self._kesme_sayac = 3 if soz else 0          # tamamlanmış cümle: hemen kabul
        else:
            soz = self._kesme_sozu(json.loads(self._kesme_tanima.PartialResult()).get("partial", ""))
            self._kesme_sayac = self._kesme_sayac + 1 if soz else 0   # ara sonuç: 3 kez üst üste
        if soz and self._kesme_sayac >= 3:
            if self.seslendirici.yanki_mi(soz):
                print("[DİNLEYİCİ] '{}' robotun kendi cümlesinde de geçiyor, yok sayıldı.".format(soz))
            else:
                print("[DİNLEYİCİ] Kesme: " + soz)
                self.seslendirici.kes()
            self._kesme_tanima = None

    def _isle(self, mod, metin):
        if mod == "uyku":
            if any(ifade in metin for ifade in self.uyandirma):
                print("[DİNLEYİCİ] Uyandırma: " + metin)
                self.kuyruk.put(("uyandi", metin))
        else:
            print("[DUYULAN] " + metin)
            self.kuyruk.put(("komut", metin))
