# -*- coding: utf-8 -*-
"""
Komut tanıma (İster 3): Söylenen cümleden ne istendiğini (niyet) bulur.
Kural tabanlıdır: hızlı, güvenilir ve Türkçe'de sorunsuz çalışır.
Hiçbir kurala uymayan cümleler "sohbet" olarak dil modeline gider.

    niyet_bul("yirmi beş dakika çalışma başlat")
    -> ("calisma_basla", {"dakika": 25})
"""
import re

from yardimci import tr_kucuk

BIRLER = {"sıfır": 0, "bir": 1, "bi": 1, "iki": 2, "üç": 3, "dört": 4, "beş": 5,
          "altı": 6, "yedi": 7, "sekiz": 8, "dokuz": 9}
ONLAR = {"on": 10, "yirmi": 20, "otuz": 30, "kırk": 40, "elli": 50,
         "altmış": 60, "yetmiş": 70, "seksen": 80, "doksan": 90}
SAYI_KELIMELERI = set(BIRLER) | set(ONLAR) | {"yüz", "buçuk", "yarım"}

# birim -> dakika karşılığı
BIRIMLER = (("saniye", 1.0 / 60), ("dakika", 1.0), ("saat", 60.0))

# (kelime kökü, yüz ifadesi adı)
YUZ_KELIMELERI = (("mutlu", "mutlu"), ("sevin", "mutlu"), ("üzgün", "uzgun"), ("üzül", "uzgun"),
                  ("şaşkın", "saskin"), ("şaşır", "saskin"), ("uykulu", "uykulu"),
                  ("normal", "normal"), ("sinir", "sinirli"), ("kızgın", "sinirli"),
                  ("öfke", "sinirli"))

# Robotu sinirlendiren sözler
HAKARETLER = ("anlamıyorsun", "anlayamıyorsun", "anlamazsın", "aptal", "salak", "işe yaramaz",
              "beceriksiz", "hiçbir şey bilmiyorsun", "hiç bir şey bilmiyorsun")

DOLGU_KELIMELER = {"lütfen", "robot", "hey", "bana", "bir", "acaba", "şimdi"}


def _sayi_mi(kelime):
    return kelime.isdigit() or kelime in SAYI_KELIMELERI


def _kelimelerden_sayi(kelimeler):
    """['yirmi', 'beş'] -> 25, ['bir', 'buçuk'] -> 1.5, ['yarım'] -> 0.5"""
    deger = 0.0
    bulundu = False
    for k in kelimeler:
        if k.isdigit():
            deger += int(k); bulundu = True
        elif k in BIRLER:
            deger += BIRLER[k]; bulundu = True
        elif k in ONLAR:
            deger += ONLAR[k]; bulundu = True
        elif k == "yüz":
            deger = (deger or 1) * 100; bulundu = True
        elif k == "buçuk":
            deger += 0.5
        elif k == "yarım":
            deger += 0.5; bulundu = True
    return deger if bulundu else None


def sure_bul(kelimeler):
    """
    Cümledeki süreyi dakika olarak bulur.
    'bir saat yirmi dakika' -> 80, 'yarım saat' -> 30, '90 saniye' -> 1.5
    Dönüş: (dakika ya da None, süreyi oluşturan kelimelerin indeksleri)
    """
    toplam = 0.0
    bulundu = False
    kullanilan = set()
    for i, k in enumerate(kelimeler):
        carpan = None
        for birim, c in BIRIMLER:
            if k.startswith(birim):
                carpan = c
                break
        if carpan is None:
            continue
        j = i - 1
        while j >= 0 and _sayi_mi(kelimeler[j]):
            j -= 1
        sayi_kelimeleri = kelimeler[j + 1:i]
        # "bir buçuk saat": "buçuk" birimden sonra da gelebilir -> "bir saat buçuk"
        if i + 1 < len(kelimeler) and kelimeler[i + 1] == "buçuk":
            sayi_kelimeleri = sayi_kelimeleri + ["buçuk"]
            kullanilan.add(i + 1)
        sayi = _kelimelerden_sayi(sayi_kelimeleri)
        if sayi is None:
            continue
        toplam += sayi * carpan
        bulundu = True
        kullanilan.update(range(j + 1, i + 1))
    return (toplam if bulundu else None), kullanilan


# Araştırma modundan çıkış sözleri. Sadece KISA cümlelerde geçerli: "dur, yeter, kes gibi
# kelimelerin geçtiği bir cümle söyle" gibi uzun sorular çıkış sayılmaz, soru olarak gider.
ARASTIRMA_CIKIS = ("normal mod", "araştırmayı bitir", "araştırmayı kapat", "araştırma modundan",
                   "araştırma modunu kapat", "araştırmadan çık", "moddan çık")
ARASTIRMA_CIKIS_SON_KELIME = ("çık", "çıkış", "çıkalım")
# Araştırma modunda tek kelimelik ama gerçek soru sayılacak kelimeler
TEK_KELIMELIK_SORULAR = ("neden", "niye", "nasıl", "peki", "nedir", "kimdir", "nerede", "ne")


def kesme_sozu_mu(metin, kesme_ifadeleri=("konuşmayı durdur",)):
    """
    Araştırma cevabı beklenirken söylenen cümle bir iptal isteği mi?
    Kesme ifadesi ("konuşmayı durdur") ya da açıkça "vazgeç" / "iptal".
    """
    m = " " + " ".join(re.sub(r"[^\w\s]", " ", tr_kucuk(metin)).split()) + " "
    if any(" " + ifade + " " in m for ifade in kesme_ifadeleri):
        return True
    return any(" " + k + " " in m for k in ("vazgeç", "iptal"))


def arastirma_cikis_mi(metin):
    """
    Araştırma modundayken söylenen cümle, moddan çıkma isteği mi?
    Yalnızca kısa ve açık komutlar: "normal moda dön", "araştırmadan çık", "çık".
    ("yarışma oğlundan çık" gibi yanlış duyulmuş hali de son kelimeden yakalanır.)
    """
    m = " ".join(re.sub(r"[^\w\s]", " ", tr_kucuk(metin)).split())
    kelimeler = m.split()
    if not kelimeler or len(kelimeler) > 6:
        return False
    if len(kelimeler) <= 5 and kelimeler[-1] in ARASTIRMA_CIKIS_SON_KELIME:
        return True
    return _iceriyor(m, ARASTIRMA_CIKIS)


def _iceriyor(metin, kaliplar):
    return any(k in metin for k in kaliplar)


def _kelime_basliyor(kelimeler, onekler):
    return any(k.startswith(o) for k in kelimeler for o in onekler)


def niyet_bul(metin, uyandirma_ifadeleri=()):
    """Cümleyi (niyet, parametreler) çiftine çevirir."""
    m = tr_kucuk(metin)
    m = re.sub(r"[^\w\s]", " ", m)
    ilk_kelimeler = m.split()
    uyandirma_vardi = any(ifade in " ".join(ilk_kelimeler) for ifade in uyandirma_ifadeleri)
    for ifade in uyandirma_ifadeleri:
        m = (" " + m + " ").replace(" " + ifade + " ", " ")
    kelimeler = m.split()
    m = " ".join(kelimeler)

    # Robot uyanıkken tekrar "Hey Bimo" denirse: "Efendim?" desin.
    # Vosk serbest tanımada "Hey Bimo"yu "hey amigo", "hey günü" gibi de yazabiliyor;
    # "hey" + tek kelime de tekrar seslenme sayılır.
    if (uyandirma_vardi and not kelimeler) or \
            (len(ilk_kelimeler) == 2 and ilk_kelimeler[0] == "hey"):
        return "tekrar_seslenme", {}

    # Sadece uyandırma ifadesinin parçalarından oluşan cümleler ("robot", "hey", "bi mu")
    # komut değildir (uyandırma kelimesinin yankısı). "merhaba" selamlama olarak anlamlıdır.
    # Not: Parçalar cümlenin içinden tek tek silinmez, çünkü "bi", "mu" gibi kelimeler
    # normal komutlarda da geçer ("soğuk mu").
    uyandirma_kelimeleri = {k for i in uyandirma_ifadeleri for k in i.split()} - {"merhaba", "selam"}
    if not kelimeler or all(k in uyandirma_kelimeleri for k in kelimeler):
        return "bos", {}

    dakika, sure_kelimeleri = sure_bul(kelimeler)

    # --- kapat: tek başına "kapat" / "kendini kapat" robotu uyutur;
    #     "sayacı kapat", "molayı kapat" gibi cümleler aşağıda 'durdur' olarak işlenir
    sayac_kelimesi = _kelime_basliyor(kelimeler, ("sayaç", "sayac", "çalışma", "mola", "hatırlat",
                                                   "zamanlayıcı", "alarm"))
    if _kelime_basliyor(kelimeler, ("kapat", "kapan")) and not sayac_kelimesi and \
            not _iceriyor(m, ("çeneni",)):
        return "uyu", {"kapat": True}

    # --- uyku / vedalaşma / susma ("duyuyor" kelimesi yanlışlıkla eşleşmesin diye kelime başına bakıyoruz;
    #     "uykulu ol" yüz komutu ile karışmasın diye "uykulu" hariç)
    if any(k in ("uyu", "uyusana", "uyuyabilirsin", "uyuyun", "uyku", "uykuya", "uykuda")
           for k in kelimeler) or \
            any(k in ("sus", "sussana", "susar") for k in kelimeler) or \
            _iceriyor(m, ("görüşürüz", "güle güle", "iyi geceler", "hoşça kal",
                          "sessiz ol", "çeneni kapat", "kapat çeneni")):
        return "uyu", {}

    # --- araştırma moduna geç ("araştırma moduna geç", "şunu araştır: ...")
    if _kelime_basliyor(kelimeler, ("araştır",)):
        soru = [k for k in kelimeler
                if not k.startswith(("araştır", "modu", "moda"))
                and k not in ("geç", "lütfen", "aç", "başlat")]
        return "arastirma_gir", {"soru": " ".join(soru) if len(soru) >= 2 else None}

    # --- robotu sinirlendiren sözler ("sen hiçbir şey anlamıyorsun")
    if _iceriyor(m, HAKARETLER):
        return "sinirlen", {}

    # --- kimlik: "sen kimsin", "adın ne", "kendini tanıt"
    if _kelime_basliyor(kelimeler, ("kimsin",)) or \
            any(k in ("adın", "ismin", "adınız", "isminiz") for k in kelimeler) or \
            _iceriyor(m, ("kendini tanıt", "sen nesin")):
        return "kimlik", {}

    # --- hatırlatıcı iptal
    if "hatırlat" in m and _iceriyor(m, ("iptal", "sil", "kaldır", "vazgeç")):
        return "hatirlatici_iptal", {}

    # --- çalışmaya devam ("çalışmaya devam et", "kaldığım yerden devam")
    if _kelime_basliyor(kelimeler, ("devam",)):
        return "devam", {}

    # --- duraklat / durdur: çalışmayı DURAKLATIR (kalan süre saklanır, "devam et" ile sürer).
    #     Vosk "duraklat"ı bazen "durdur" diye duyuyor; ikisinin de geri alınabilir olması daha güvenli.
    if _kelime_basliyor(kelimeler, ("duraklat", "durakla", "beklet", "durdur")):
        return "duraklat", {}

    # --- bitir / iptal: sayacı tamamen kapatır
    if _iceriyor(m, ("iptal", "bitir", "kapat", "vazgeç", "sıfırla")):
        return "durdur", {}

    # --- kalan süre
    if _iceriyor(m, ("kaldı", "kalan", "ne kadar var")):
        return "kalan", {}

    # --- hatırlatıcı kur: "on dakika sonra su içmeyi hatırlat"
    if "hatırlat" in m:
        atilacak = {"sonra", "içinde", "hatırlat", "hatırlatır", "mısın", "misin",
                    "hatırlatsana", "hatırlatıcı", "kur"}
        mesaj_kelimeleri = [k for i, k in enumerate(kelimeler)
                            if i not in sure_kelimeleri
                            and k not in atilacak
                            and not k.startswith("hatırlat")
                            and k not in DOLGU_KELIMELER]
        mesaj = " ".join(mesaj_kelimeleri).strip()
        return "hatirlatici", {"dakika": dakika, "mesaj": mesaj}

    # --- mola ("dinlenmek istiyorum", "ara ver"; Vosk "molaya"yı bazen "olaya" diye duyuyor)
    if "mola" in m or _kelime_basliyor(kelimeler, ("dinlen",)) or \
            _iceriyor(m, ("ara ver", "olaya geç", "olayı geç")):
        return "mola_basla", {"dakika": dakika}

    # --- çalışma ("çalışıyor musun" gibi sorular sayaç başlatmasın)
    if _kelime_basliyor(kelimeler, ("çalışma", "çalışalım", "çalışacağım", "ders",
                                    "odaklan", "pomodoro")):
        return "calisma_basla", {"dakika": dakika}

    # --- yüz ifadesi göster: "mutlu ol", "üzgün yüz yap", "yüz ifadelerini göster"
    # (uzun cümlelerde "mutlu oldum" gibi ifadeler yanlışlıkla eşleşmesin)
    for kok, ifade in (YUZ_KELIMELERI if len(kelimeler) <= 6 else ()):
        if _kelime_basliyor(kelimeler, (kok,)) and \
                (_kelime_basliyor(kelimeler, ("yüz", "ifade", "ol", "göster", "yap", "surat"))
                 or len(kelimeler) == 1):
            return "yuz_goster", {"ifade": ifade}
    if _kelime_basliyor(kelimeler, ("yüz", "ifade", "surat")) and \
            _kelime_basliyor(kelimeler, ("göster", "yap")):
        return "yuz_goster", {"ifade": None}     # hepsini sırayla göster

    # --- saat
    if _kelime_basliyor(kelimeler, ("saat",)) and ("kaç" in m or len(kelimeler) == 1):
        return "saat", {}

    # --- tarih
    if _iceriyor(m, ("tarih", "günlerden", "hangi gün", "ayın kaçı", "bugün ne")):
        return "tarih", {}

    # --- hava durumu
    if _iceriyor(m, ("hava", "sıcaklık", "derece", "yağmur", "kar yağ", "soğuk mu", "sıcak mı")):
        return "hava", {}

    # --- teşekkür
    if _iceriyor(m, ("teşekkür", "sağ ol", "sağol", "eyvallah")):
        return "tesekkur", {}

    # --- selamlama
    if _iceriyor(m, ("merhaba", "selam", "günaydın", "iyi akşamlar", "iyi günler", "nasılsın",
                     "naber", "ne haber", "nasıl gidiyor", "iyi misin")):
        return "selam", {}

    return "sohbet", {"metin": metin}
