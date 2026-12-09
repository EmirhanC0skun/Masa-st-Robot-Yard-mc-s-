# -*- coding: utf-8 -*-
"""
Çalışma / mola sayacı ve hatırlatıcılar (İster 5).
Süre dolunca ana programın olay kuyruğuna haber verir.
"""
import threading
import time


class Sayaclar(object):
    def __init__(self, olay_kuyrugu):
        self.kuyruk = olay_kuyrugu
        self.kilit = threading.Lock()
        self._aktif = None            # {"tur": "calisma"/"mola", "bitis": t, "toplam": sn}
        self._bekleyen = None         # duraklatılmış çalışma: {"kalan": sn, "toplam": sn}
        self._hatirlaticilar = []     # [(bitis, mesaj), ...]
        self._calisiyor = False

    # ---------------- sayaç ----------------
    def sayac_baslat(self, tur, dakika):
        """
        Çalışma sürerken mola başlatılırsa çalışma DURAKLATILIR (kalan süresi saklanır).
        Yeni bir çalışma başlatılırsa bekleyen eski çalışma silinir.
        """
        toplam = int(round(dakika * 60))
        simdi = time.time()
        with self.kilit:
            a = self._aktif
            if tur == "mola" and a is not None and a["tur"] == "calisma":
                self._bekleyen = {"kalan": max(0.0, a["bitis"] - simdi), "toplam": a["toplam"]}
            elif tur == "calisma":
                self._bekleyen = None
            self._aktif = {"tur": tur, "bitis": simdi + toplam, "toplam": toplam}

    def sayac_durdur(self):
        """
        Dönüş: "yok"        -> çalışan ya da bekleyen sayaç yoktu
               "durdu"      -> sayaç durduruldu (bekleyen çalışma da silindi)
               "mola_bitti" -> mola bitirildi, duraklatılmış çalışma devam ettirilmeli
        """
        with self.kilit:
            a = self._aktif
            if a is None:
                if self._bekleyen is not None:
                    self._bekleyen = None
                    return "durdu"
                return "yok"
            self._aktif = None
            if a["tur"] == "mola" and self._bekleyen is not None:
                return "mola_bitti"
            self._bekleyen = None
            return "durdu"

    def duraklat(self):
        """Çalışan çalışma sayacını duraklatır. Başarılıysa True."""
        with self.kilit:
            a = self._aktif
            if a is None or a["tur"] != "calisma":
                return False
            self._bekleyen = {"kalan": max(0.0, a["bitis"] - time.time()), "toplam": a["toplam"]}
            self._aktif = None
            return True

    def devam_et(self):
        """
        Duraklatılmış çalışmayı kaldığı yerden sürdürür (mola sürüyorsa mola biter).
        Kalan saniyeyi döner; bekleyen çalışma yoksa None.
        """
        with self.kilit:
            b = self._bekleyen
            if b is None:
                return None
            self._aktif = {"tur": "calisma", "bitis": time.time() + b["kalan"], "toplam": b["toplam"]}
            self._bekleyen = None
            return b["kalan"]

    def bekleyen(self):
        """Duraklatılmış çalışma: (kalan_saniye, toplam_saniye) ya da None"""
        with self.kilit:
            b = self._bekleyen
            return None if b is None else (b["kalan"], b["toplam"])

    def durum(self):
        """(tur, kalan_saniye, toplam_saniye) ya da None"""
        with self.kilit:
            a = self._aktif
            if a is None:
                return None
            return (a["tur"], max(0.0, a["bitis"] - time.time()), a["toplam"])

    # ---------------- hatırlatıcı ----------------
    def hatirlatici_ekle(self, saniye, mesaj):
        with self.kilit:
            self._hatirlaticilar.append((time.time() + saniye, mesaj))

    def hatirlaticilari_temizle(self):
        with self.kilit:
            sayi = len(self._hatirlaticilar)
            self._hatirlaticilar = []
        return sayi

    # ---------------- döngü ----------------
    def baslat(self):
        self._calisiyor = True
        t = threading.Thread(target=self._dongu)
        t.daemon = True
        t.start()

    def durdur(self):
        self._calisiyor = False

    def _dongu(self):
        while self._calisiyor:
            simdi = time.time()
            biten_tur = None
            gelenler = []
            with self.kilit:
                if self._aktif and simdi >= self._aktif["bitis"]:
                    biten_tur = self._aktif["tur"]
                    self._aktif = None
                kalanlar = []
                for bitis, mesaj in self._hatirlaticilar:
                    if simdi >= bitis:
                        gelenler.append(mesaj)
                    else:
                        kalanlar.append((bitis, mesaj))
                self._hatirlaticilar = kalanlar
            if biten_tur:
                self.kuyruk.put(("sayac_bitti", biten_tur))
            for mesaj in gelenler:
                self.kuyruk.put(("hatirlatma", mesaj))
            time.sleep(0.5)
