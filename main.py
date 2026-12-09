#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Robot Masaüstü Yardımcısı - ANA PROGRAM

Çalıştırma (Jetson'da):
    sudo python3 main.py              # sesli mod (mikrofon + uyandırma kelimesi)
    sudo python3 main.py --klavye     # komutları klavyeden yaz (mikrofonsuz test)

Bilgisayarda donanımsız deneme:
    python3 main.py --klavye --ekransiz --sessiz

Yapı:
    Dinleyici (mikrofon) ─┐
    Sayaçlar (süre doldu) ├──► olay kuyruğu ──► Robot (karar verir)
    Klavye (test modu)   ─┘                       │
                                                  ├─► Arayüz (yüz + ekran)
                                                  └─► Seslendirici (Türkçe ses)
"""
import argparse
import datetime
import io
import signal
import subprocess
import sys
import threading
import time
import queue

import config
from arayuz import Arayuz
from hava import HavaDurumu
from komutlar import niyet_bul, arastirma_cikis_mi, kesme_sozu_mu, TEK_KELIMELIK_SORULAR
from sayac import Sayaclar
from ses import Seslendirici
from tepkiler import tepki_sec
from yardimci import saat_konusma_metni, sure_metni, sure_sifati, tarih_metni


def guc_modunu_ayarla(mod):
    """config.GUC_MODU'ya göre Jetson güç modunu ayarlar (nvpmodel; root yetkisi gerekir)."""
    numara = {"MAXN": "0", "5W": "1"}.get(str(mod).upper()) if mod else None
    if numara is None:
        return
    try:
        simdiki = subprocess.check_output(["nvpmodel", "-q"], stderr=subprocess.STDOUT,
                                          universal_newlines=True)
        if "NV Power Mode: {}".format(str(mod).upper()) in simdiki.replace("\n", " "):
            print("[GÜÇ] Güç modu zaten {}.".format(mod))
            return
        subprocess.check_call(["nvpmodel", "-m", numara], stdout=subprocess.DEVNULL,
                              stderr=subprocess.DEVNULL)
        print("[GÜÇ] Güç modu {} olarak ayarlandı.".format(mod))
    except Exception as hata:
        print("[GÜÇ] Güç modu ayarlanamadı ({}). Elle: sudo nvpmodel -m {}".format(hata, numara))


def _utf8_cikti():
    """Dil ayarı farklı olsa da Türkçe karakterler terminalde hata vermesin."""
    for ad in ("stdout", "stderr"):
        akis = getattr(sys, ad)
        if (getattr(akis, "encoding", "") or "").lower().replace("-", "") != "utf8":
            try:
                setattr(sys, ad, io.TextIOWrapper(akis.buffer, encoding="utf-8",
                                                  errors="replace", line_buffering=True))
            except Exception:
                pass


class Robot(object):
    def __init__(self, args):
        self.args = args
        self.kuyruk = queue.Queue()
        self.aktif = False
        self.son_etkilesim = 0.0
        self.uyanistan_beri_cumle = 0   # uyandıktan sonra duyulan cümle sayısı

        self.ses = Seslendirici(config.SES_KARTI, config.ESPEAK_SES, config.ESPEAK_HIZ,
                                config.ESPEAK_PERDE, sessiz=args.sessiz)
        self.hava = HavaDurumu(config.ENLEM, config.BOYLAM, config.SEHIR_ADI,
                               config.HAVA_GUNCELLEME_DK)
        self.sayac = Sayaclar(self.kuyruk)

        ekran = None
        if not args.ekransiz:
            try:
                from ekran import Ekran
                ekran = Ekran(bus=config.EKRAN_SPI_BUS, cs=config.EKRAN_SPI_CS,
                              dc_pin=config.EKRAN_DC_PIN, reset_pin=config.EKRAN_RESET_PIN,
                              hiz=config.EKRAN_SPI_HIZ, yon=config.EKRAN_YON)
            except Exception as hata:
                print("[EKRAN] Ekran açılamadı, ekransız devam ediliyor:", hata)
                print("        (sudo ile çalıştırdınız mı? SPI açık mı?)")
        self.arayuz = Arayuz(ekran, self.hava, self.sayac, config.EKRAN_TAZELEME_SN)

        # Araştırma modu: sorular uzaktaki bir dil modeline gider (robotta LLM çalışmaz)
        from arastirma import Arastirmaci
        self.arastirmaci = Arastirmaci(config.ARASTIRMA_API_ADRESI, config.ARASTIRMA_MODEL,
                                       config.ARASTIRMA_ANAHTAR_DOSYASI,
                                       config.ARASTIRMA_ANAHTAR_BASLIGI,
                                       config.ARASTIRMA_ZAMAN_ASIMI, config.ARASTIRMA_MAKS_TOKEN,
                                       config.ARASTIRMA_SISTEM_MESAJI,
                                       config.ARASTIRMA_GECMIS_UZUNLUGU,
                                       getattr(config, "ARASTIRMA_EK_PARAMETRELER", None))
        self.mod = "normal"     # "normal" ya da "arastirma"

        self.dinleyici = None
        if not args.klavye:
            try:
                from dinleyici import Dinleyici
                self.dinleyici = Dinleyici(config.VOSK_MODEL_YOLU, config.SES_KARTI,
                                           config.UYANDIRMA_IFADELERI, self.kuyruk,
                                           self.ses, config.ORNEKLEME_HIZI,
                                           getattr(config, "KESME_IFADELERI", ()))
            except Exception as hata:
                print("[DİNLEYİCİ] Başlatılamadı:", hata)
                if getattr(self.args, "servis", False):
                    # Açılışta çalışırken klavye yok: hata koduyla çık, systemd birkaç saniye
                    # sonra yeniden başlatır (ör. USB ses kartı henüz hazır değilse).
                    print("[DİNLEYİCİ] Servis modu: program yeniden başlatılmak üzere kapanıyor.")
                    self.arayuz.durdur()
                    sys.exit(1)
                print("[DİNLEYİCİ] Klavye moduna geçiliyor. Komutları yazıp Enter'a basın.")
                self.args.klavye = True

    # ================= tepki verme (İster 4 ve 6) =================
    def tepki(self, olay, kalma=2.5, **degerler):
        """Tablodan yüz + cümle seçip söyler. Konuşma kesildiyse True döner."""
        degerler.setdefault("ad", config.ROBOT_ADI)
        yuz, metin = tepki_sec(olay, **degerler)
        return self.soyle(yuz, metin, kalma)

    def soyle(self, yuz, metin, kalma=2.5):
        """
        Yüzü göster, konuş; konuşma bitince yüz 'kalma' saniye daha kalsın.
        Altyazı konuşmayla birlikte kayar. Kullanıcı "sus/dur" ile keserse True döner.
        """
        self.arayuz.tepki_goster(yuz, metin)
        kesildi = self.ses.konus(metin, basladi=self.arayuz.altyazi_zamanla)
        if kesildi:
            print("[KESİLDİ] Konuşma kullanıcı tarafından durduruldu.")
            self.arayuz.tepki_goster(self.arayuz.bosta_yuzu(), "Tamam, dinliyorum.", sure=2.5)
            self.son_etkilesim = time.time()
            return True
        self.arayuz.tepki_bitti(kalma=kalma)
        return False

    # ================= uyku / uyanıklık (İster 1) =================
    def uyan(self, sesli=True):
        self.aktif = True
        self.son_etkilesim = time.time()
        self.uyanistan_beri_cumle = 0
        self.arayuz.varsayilan_yuz("normal")
        self.arayuz.dinliyor(True)
        if self.dinleyici:
            self.dinleyici.mod_ayarla("komut")
        if sesli:
            self.tepki("uyan")

    def uyu(self, sesli=True, olay="uyu"):
        self.aktif = False
        if self.mod == "arastirma":
            self.arastirma_cik(sesli=False)
        if self.dinleyici:
            self.dinleyici.mod_ayarla("uyku")
        self.arayuz.dinliyor(False)
        self.arayuz.varsayilan_yuz("uykulu")
        if sesli:
            self.tepki(olay)

    # ================= komutlar (İster 3) =================
    def komut_isle(self, metin):
        """Komutu işler. Cümle yok sayıldıysa False döner."""
        if self.mod == "arastirma":
            return self.arastirma_komutu(metin)
        niyet, p = niyet_bul(metin, config.UYANDIRMA_IFADELERI)
        simdi = datetime.datetime.now()

        if niyet == "bos":
            return False
        self.uyanistan_beri_cumle += 1
        if not self.args.klavye and self._arka_plan_mi(metin, niyet):
            print("[YOK SAYILDI] Ortam konuşması gibi görünüyor: " + metin)
            return False
        print("[NİYET] {} {}".format(niyet, p if p else ""))

        if niyet == "saat":
            self.tepki("saat", saat=saat_konusma_metni(simdi))
        elif niyet == "tarih":
            self.tepki("tarih", tarih=tarih_metni(simdi))
        elif niyet == "hava":
            o = self.hava.ozet()
            if o is None and self.hava.guncelle():
                o = self.hava.ozet()
            if o is None:
                self.tepki("hava_yok")
            else:
                self.tepki("hava", sehir=config.SEHIR_ADI,
                           derece=int(round(o["sicaklik"])), durum=o["aciklama"])
        elif niyet == "calisma_basla":
            dk = p.get("dakika") or config.VARSAYILAN_CALISMA_DK
            self.sayac.sayac_baslat("calisma", dk)
            self.tepki("calisma_basla", sure=sure_sifati(dk * 60))
        elif niyet == "mola_basla":
            dk = p.get("dakika") or config.VARSAYILAN_MOLA_DK
            self.sayac.sayac_baslat("mola", dk)
            b = self.sayac.bekleyen()
            if b:   # çalışma sürerken molaya geçildi -> çalışma duraklatıldı
                self.tepki("mola_basla_beklet", sure=sure_sifati(dk * 60), kalan=sure_metni(b[0]))
            else:
                self.tepki("mola_basla", sure=sure_sifati(dk * 60))
        elif niyet == "durdur":
            onceki = self.sayac.durum()
            sonuc = self.sayac.sayac_durdur()
            if sonuc == "mola_bitti":       # molayı bitir -> bekleyen çalışmaya dön
                kalan = self.sayac.devam_et()
                self.tepki("mola_bitir_devam", kalan=sure_metni(kalan))
            elif sonuc == "durdu" and onceki is not None and onceki[0] == "mola":
                self.tepki("mola_bitir")
            else:
                self.tepki("durdur" if sonuc == "durdu" else "sayac_yok")
        elif niyet == "devam":
            kalan = self.sayac.devam_et()
            d = self.sayac.durum()
            if kalan is not None:
                self.tepki("devam", kalan=sure_metni(kalan))
            elif d is not None and d[0] == "calisma":
                self.tepki("devam_zaten", kalan=sure_metni(d[1]))
            else:
                self.tepki("devam_yok")
        elif niyet == "duraklat":
            d = self.sayac.durum()
            if d is not None and d[0] == "calisma":
                self.sayac.duraklat()
                self.tepki("duraklat", kalan=sure_metni(self.sayac.bekleyen()[0]))
            elif d is not None and d[0] == "mola":     # "molayı durdur" = molayı bitir
                if self.sayac.sayac_durdur() == "mola_bitti":
                    self.tepki("mola_bitir_devam", kalan=sure_metni(self.sayac.devam_et()))
                else:
                    self.tepki("mola_bitir")
            elif self.sayac.bekleyen() is not None:
                self.tepki("kalan_duraklatildi", kalan=sure_metni(self.sayac.bekleyen()[0]))
            else:
                self.tepki("duraklat_yok")
        elif niyet == "kalan":
            d = self.sayac.durum()
            b = self.sayac.bekleyen()
            if d is None and b is None:
                self.tepki("sayac_yok")
            elif d is None:
                self.tepki("kalan_duraklatildi", kalan=sure_metni(b[0]))
            elif d[0] == "mola" and b is not None:
                self.tepki("kalan_beklet", kalan=sure_metni(d[1]), bekleyen=sure_metni(b[0]))
            else:
                tur = "Çalışmanın" if d[0] == "calisma" else "Molanın"
                self.tepki("kalan", tur=tur, kalan=sure_metni(d[1]))
        elif niyet == "hatirlatici":
            dk = p.get("dakika")
            if not dk:
                self.tepki("hatirlatici_sure_yok")
            else:
                self.sayac.hatirlatici_ekle(dk * 60, p.get("mesaj", ""))
                self.tepki("hatirlatici_kur", sure=sure_metni(dk * 60))
        elif niyet == "hatirlatici_iptal":
            self.tepki("hatirlatici_iptal" if self.sayac.hatirlaticilari_temizle() else "hatirlatici_yok")
        elif niyet == "arastirma_gir":
            self.arastirma_gir(p.get("soru"))
        elif niyet == "tekrar_seslenme":
            self.uyanistan_beri_cumle = 0     # sonraki cümle "ilk cümle" sayılsın
            self.tepki("uyan")
        elif niyet in ("selam", "tesekkur", "kimlik"):
            self.tepki(niyet)
        elif niyet == "sinirlen":
            self.tepki("sinirlen", kalma=4)
        elif niyet == "yuz_goster":
            self.yuz_goster(p.get("ifade"))
        elif niyet == "uyu":
            self.uyu(olay="kapan" if p.get("kapat") else "uyu")
        else:
            self.sohbet(metin)
        return True

    def _arka_plan_mi(self, metin, niyet):
        """
        Cümle robota değil, ortamdaki birine söylenmiş olabilir mi?
        - Uyandıktan sonraki ilk cümle: sadece çok uzunsa yok sayılır.
        - Sonraki cümleler: uzunsa ya da hiçbir komuta uymuyorsa yok sayılır.
        """
        kelimeler = metin.split()
        if self.uyanistan_beri_cumle <= 1:
            return len(kelimeler) > 2 * config.ARKA_PLAN_KELIME_SINIRI
        # "... dedim", "sana bir şey demedim" gibi aktarma cümleleri robota söylenmiş komut değildir
        aktarma = any(k.startswith(("dedi", "demedi", "diyor", "dedin")) for k in kelimeler)
        return len(kelimeler) > config.ARKA_PLAN_KELIME_SINIRI or niyet == "sohbet" or aktarma

    def yuz_goster(self, ifade):
        """İster 2: tek bir ifadeyi ya da hepsini sırayla gösterir."""
        if ifade:
            self.tepki("yuz_" + ifade, kalma=5)
            return
        if self.tepki("yuz_tanitim"):
            return
        for ifade in ("normal", "mutlu", "uzgun", "saskin", "uykulu", "sinirli"):
            if self.tepki("yuz_" + ifade):
                return
            time.sleep(1.0)

    def sohbet(self, metin):
        """Normal modda tanımlı komutlara uymayan cümleler (robotta dil modeli yok)."""
        self.tepki("anlamadim")

    # ================= araştırma modu =================
    def arastirma_gir(self, soru=None):
        eksik = self.arastirmaci.ayar_eksigi()
        if eksik:
            print("[ARAŞTIRMA] Ayar eksik: " + eksik)
            self.tepki("arastirma_ayar_yok")
            return
        self.mod = "arastirma"
        self.arastirmaci.sifirla()
        self.arayuz.mod_ayarla("arastirma")
        self.arayuz.varsayilan_yuz("arastirma")      # araştırma modunun bekleme yüzü (gözlüklü)
        if soru:                  # "şunu araştır: ..." -> doğrudan sor
            self.arastir(soru)
        else:
            self.tepki("arastirma_gir")

    def arastirma_cik(self, sesli=True):
        self.mod = "normal"
        self.arastirmaci.sifirla()
        self.arayuz.mod_ayarla("normal")
        self.arayuz.varsayilan_yuz("normal" if self.aktif else "uykulu")
        if sesli:
            self.tepki("arastirma_cik")

    def _parcalari_birlestir(self, metin):
        """
        Vosk, soru içindeki kısa duraklamalarda cümleyi parçalara bölebiliyor
        ("dur yeter kes gibi" + "kelimelerin geçtiği bir cümle söyle").
        Araştırma modunda, peş peşe gelen parçalar tek soru olarak birleştirilir.
        """
        if self.args.klavye:
            return metin
        bekleme = getattr(config, "ARASTIRMA_BIRLESTIRME_SN", 1.5)
        son = time.time()
        diger = []
        while time.time() - son < bekleme:
            try:
                olay = self.kuyruk.get(timeout=0.1)
            except queue.Empty:
                continue
            if olay[0] == "komut":
                metin = metin + " " + olay[1]
                son = time.time()
                print("[ARAŞTIRMA] Devamı geldi, birleştirildi: " + olay[1])
            else:
                diger.append(olay)
        for olay in diger:
            self.kuyruk.put(olay)
        return metin

    def arastirma_komutu(self, metin):
        """Araştırma modunda söylenen cümle. Yok sayıldıysa False döner."""
        metin = self._parcalari_birlestir(metin)
        niyet, p = niyet_bul(metin, config.UYANDIRMA_IFADELERI)
        kelimeler = metin.split()
        if niyet == "bos":
            return False
        # Araştırma modunda uyku yalnızca kısa ve açık komutla ("uyu", "uyku moduna geç", "kapat");
        # "sus" burada uyutmaz (konuşurken "sus" zaten konuşmayı keser).
        uyu_komutu = niyet == "uyu" and len(kelimeler) <= 4 and \
            not any(k in ("sus", "sussana", "susar") for k in kelimeler)
        if niyet == "tekrar_seslenme":
            self.tepki("uyan")
        elif uyu_komutu:
            self.uyu(olay="kapan" if p.get("kapat") else "uyu")
        elif arastirma_cikis_mi(metin):
            print("[NİYET] araştırma modundan çık")
            self.arastirma_cik()
        elif len(kelimeler) == 1 and kelimeler[0] not in TEK_KELIMELIK_SORULAR:
            print("[YOK SAYILDI] Tek kelime: " + metin)
            return False
        elif any(k.startswith(("dedi", "demedi", "diyor", "dedin")) for k in kelimeler):
            print("[YOK SAYILDI] Aktarma cümlesi: " + metin)
            return False
        else:
            self.arastir(metin)
        return True

    def arastir(self, soru):
        """
        Soruyu ayrı bir thread'de servise gönderir. Beklerken "dur / vazgeç" denirse
        cevap beklenmeden iptal edilir; cevap okunurken "sus / dur" denirse konuşma kesilir.
        """
        print("[ARAŞTIRMA] Soru: " + soru)
        sonuc = {}

        def calis():
            try:
                sonuc["cevap"] = self.arastirmaci.sor(soru)
            except Exception as h:
                sonuc["hata"] = h

        isci = threading.Thread(target=calis)
        isci.daemon = True
        isci.start()

        iptal = self.tepki("arastiriyor", kalma=120)      # "Hemen bakıyorum" (kesilebilir)
        bekleyenler = []
        while not iptal and isci.is_alive():
            try:
                olay = self.kuyruk.get(timeout=0.1)
            except queue.Empty:
                continue
            if olay[0] == "komut" and kesme_sozu_mu(olay[1], config.KESME_IFADELERI):
                iptal = True
            else:
                bekleyenler.append(olay)
        for olay in bekleyenler:
            self.kuyruk.put(olay)
        if iptal:
            print("[ARAŞTIRMA] İptal edildi.")
            self.tepki("arastirma_iptal")
            return

        hata = sonuc.get("hata")
        cevap = sonuc.get("cevap")
        if hata is not None or not cevap:
            tur = getattr(hata, "tur", "cevap")
            print("[ARAŞTIRMA] Hata ({}): {}".format(tur, hata))
            self.tepki({"ayar": "arastirma_ayar_yok", "istek": "arastirma_istek",
                        "yetki": "arastirma_yetki",
                        "limit": "arastirma_limit", "cevap": "arastirma_cevap"}
                       .get(tur, "arastirma_baglanti"))
            return
        print("[ARAŞTIRMA] Cevap: " + cevap)
        self.soyle("anlatiyor", cevap, kalma=3)

    # ================= süre doldu (İster 5) =================
    def sayac_bitti(self, tur):
        self.ses.bip(3)
        if tur == "calisma":
            if config.CALISMADAN_SONRA_OTOMATIK_MOLA:
                self.sayac.sayac_baslat("mola", config.VARSAYILAN_MOLA_DK)
                self.tepki("calisma_bitti_mola", sure=sure_sifati(config.VARSAYILAN_MOLA_DK * 60))
            else:
                self.tepki("calisma_bitti")
        elif self.sayac.bekleyen() is not None:   # çalışma molaya geçmeden önce duraklatılmıştı
            kalan = self.sayac.devam_et()
            self.tepki("mola_bitti_devam", kalan=sure_metni(kalan))
        else:
            self.tepki("mola_bitti")

    def hatirlatma(self, mesaj):
        self.ses.bip(2)
        if mesaj:
            self.tepki("hatirlatma", mesaj=mesaj)
        else:
            self.tepki("hatirlatma_bos")

    # ================= ana döngü =================
    def _klavye_dongusu(self):
        print("\n[KLAVYE] Komut yazıp Enter'a basın. Örnek: 'saat kaç', "
              "'hava nasıl', '25 dakika çalışma başlat'. Çıkmak için: çıkış\n")
        while True:
            satir = sys.stdin.readline()
            if not satir:
                self.kuyruk.put(("cikis", None))
                return
            satir = satir.strip()
            if satir.lower() in ("çıkış", "cikis", "q", "exit"):
                self.kuyruk.put(("cikis", None))
                return
            if satir:
                self.kuyruk.put(("komut", satir))

    def _eski_komutlari_at(self):
        """Robot meşgulken biriken eski sesli komutları atar (diğer olaylar kalır)."""
        kalanlar = []
        while True:
            try:
                olay = self.kuyruk.get_nowait()
            except queue.Empty:
                break
            if olay[0] not in ("komut", "uyandi") or self.args.klavye:
                kalanlar.append(olay)
        for olay in kalanlar:
            self.kuyruk.put(olay)

    def calistir(self):
        self.arayuz.baslat()
        self.hava.baslat()
        self.sayac.baslat()
        if self.dinleyici:
            self.dinleyici.baslat()

        self.tepki("acilis")
        # Açılışta (model yüklenirken, ilk konuşmada) akım en yüksek seviyede; ekran o sırada
        # sıfırlanmış olabilir. Açılış bitince ekranı bir kez donanımsal olarak yeniden başlat.
        self.arayuz.ekrani_sifirla()
        if self.args.klavye:
            self.uyan(sesli=False)        # klavye modunda uyandırma kelimesi gerekmez
            t = threading.Thread(target=self._klavye_dongusu)
            t.daemon = True
            t.start()
        else:
            self.uyu(sesli=False)
            ifadeler = self.dinleyici.uyandirma if self.dinleyici else config.UYANDIRMA_IFADELERI
            print("[ROBOT] Uyandırmak için: " + " / ".join(ifadeler))

        while True:
            try:
                olay, veri = self.kuyruk.get(timeout=0.5)
            except queue.Empty:
                # bir süre komut gelmezse uykuya dön
                sure = config.ARASTIRMA_AKTIF_KALMA_SURESI if self.mod == "arastirma" \
                    else config.AKTIF_KALMA_SURESI
                if self.aktif and not self.args.klavye and \
                        time.time() - self.son_etkilesim > sure:
                    print("[ROBOT] Uzun süre komut gelmedi, uyku moduna geçiliyor.")
                    self.uyu(sesli=False)
                continue

            if olay == "cikis":
                break
            elif olay == "uyandi":
                if not self.aktif:
                    self.uyan()
            elif olay == "komut":
                if self.aktif or self.args.klavye:
                    if self.komut_isle(veri):
                        self.son_etkilesim = time.time()
            elif olay == "sayac_bitti":
                self.sayac_bitti(veri)
            elif olay == "hatirlatma":
                self.hatirlatma(veri)
            self._eski_komutlari_at()

    def kapat(self):
        print("\n[ROBOT] Kapatılıyor...")
        if self.dinleyici:
            self.dinleyici.durdur()
        self.sayac.durdur()
        self.hava.durdur()
        self.arayuz.durdur()


def main():
    _utf8_cikti()
    # Ubuntu'nun hata raporlayıcısı (apport) Türkçe dil ayarında çöküyor ve
    # asıl hata mesajını gizliyor; Python'un normal hata gösterimini kullan.
    sys.excepthook = sys.__excepthook__
    ap = argparse.ArgumentParser(description="Robot Masaüstü Yardımcısı")
    ap.add_argument("--klavye", action="store_true", help="Komutları klavyeden al (mikrofonsuz test)")
    ap.add_argument("--ekransiz", action="store_true", help="TFT ekranı kullanma")
    ap.add_argument("--sessiz", action="store_true", help="Hoparlörden ses çıkarma, sadece yazdır")
    ap.add_argument("--servis", action="store_true",
                    help="Açılışta systemd servisi olarak çalışma (klavyeye geçmez, hatada yeniden başlar)")
    args = ap.parse_args()

    # systemd servisi durdururken SIGTERM gönderir: Ctrl+C gibi düzgün kapan (ekranı temizle, mikrofonu kapat)
    def _sonlandir(sinyal, cerceve):
        raise KeyboardInterrupt
    signal.signal(signal.SIGTERM, _sonlandir)

    if not args.ekransiz:          # bilgisayarda (Jetson dışı) denemelerde dokunma
        guc_modunu_ayarla(getattr(config, "GUC_MODU", None))
    robot = Robot(args)
    try:
        robot.calistir()
    except KeyboardInterrupt:
        pass
    finally:
        robot.kapat()


if __name__ == "__main__":
    main()
