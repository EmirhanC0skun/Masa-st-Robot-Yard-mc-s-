# -*- coding: utf-8 -*-
"""
Tepki tablosu (İster 4 ve 6).

Her olay için robotun hangi yüz ifadesini göstereceği ve ne söyleyeceği
burada tek bir tabloda tanımlıdır. Robot bir olay olduğunda bu tablodan
yüzü ve cümleyi otomatik seçer. Aynı olay için birden fazla cümle
yazılırsa robot her seferinde rastgele birini seçer (daha doğal durur).

Yüz ifadeleri: normal, mutlu, uzgun, saskin, uykulu, sinirli
Araştırma modu yüzleri: arastirma (gözlüklü bekleme), dusunuyor, anlatiyor
Cümlelerde {ad} yazılan yere robotun adı (config.ROBOT_ADI) gelir.
"""
import random

TEPKILER = {
    # --- durum değişiklikleri
    "acilis":            ("mutlu",  ["Merhaba, ben {ad}. Hazırım."]),
    "uyan":              ("saskin", ["Efendim?", "Seni dinliyorum.", "Buyur?"]),
    "uyu":               ("uykulu", ["Görüşürüz! Bir şey lazım olursa seslen.", "Tamam, biraz dinleneyim."]),
    "kapan":             ("uykulu", ["Tamam, uyku moduna geçiyorum. Uyandırmak için Hey Bimo demen yeterli."]),

    # --- selamlama / onay (İster 4)
    "selam":             ("mutlu",  ["Merhaba! Sana nasıl yardımcı olabilirim?", "Selam! Buradayım."]),
    "tesekkur":          ("mutlu",  ["Rica ederim!", "Ne demek, her zaman."]),
    "kimlik":            ("mutlu",  ["Ben {ad}, senin masaüstü yardımcınım.",
                                     "Adım {ad}! Saati, hava durumunu ve çalışma sürelerini takip ediyorum."]),
    "sinirlen":          ("sinirli", ["Hey! Ben elimden geleni yapıyorum!",
                                      "Hıh! Bu hiç hoş olmadı.",
                                      "Bence gayet iyi anlıyorum, belki sen daha açık konuşursun!"]),

    # --- bilgi
    "saat":              ("normal", ["Saat {saat}."]),
    "tarih":             ("normal", ["Bugün {tarih}."]),
    "hava":              ("normal", ["{sehir} için hava {derece} derece, {durum}."]),
    "hava_yok":          ("uzgun",  ["Hava durumu bilgisine şu an ulaşamıyorum."]),

    # --- çalışma / mola
    "calisma_basla":     ("mutlu",  ["Tamam, {sure} çalışma başladı. Kolay gelsin!"]),
    "mola_basla":        ("mutlu",  ["{sure} mola başladı. Biraz dinlen."]),
    "calisma_bitti":     ("saskin", ["Çalışma süren doldu! Mola zamanı."]),
    "calisma_bitti_mola":("saskin", ["Çalışma süren doldu! {sure} mola başladı."]),
    "mola_bitti":        ("uzgun",  ["Mola bitti, çalışmaya dönme zamanı."]),
    "mola_basla_beklet": ("mutlu",  ["{sure} mola başladı. Çalışman bekliyor, {kalan} kaldı."]),
    "mola_bitti_devam":  ("mutlu",  ["Mola bitti! Çalışmaya kaldığın yerden devam ediyoruz, {kalan} kaldı."]),
    "mola_bitir_devam":  ("mutlu",  ["Molayı bitirdim. Çalışmaya devam, {kalan} kaldı."]),
    "devam":             ("mutlu",  ["Tamam, çalışmaya devam. {kalan} kaldı."]),
    "devam_zaten":       ("normal", ["Çalışman zaten devam ediyor, {kalan} kaldı."]),
    "devam_yok":         ("saskin", ["Devam ettirilecek bir çalışma yok."]),
    "duraklat":          ("normal", ["Çalışmayı durdurdum, {kalan} kaldı. Devam etmek için devam et demen yeterli."]),
    "duraklat_yok":      ("saskin", ["Duraklatılacak bir çalışma yok."]),
    "kalan_beklet":      ("normal", ["Molanın bitmesine {kalan}, çalışmanın bitmesine {bekleyen} kaldı."]),
    "kalan_duraklatildi":("normal", ["Çalışman duraklatıldı, {kalan} kaldı. Devam etmek için devam et de."]),
    "durdur":            ("normal", ["Tamam, sayacı kapattım."]),
    "mola_bitir":        ("normal", ["Molayı bitirdim."]),
    "sayac_yok":         ("saskin", ["Şu an çalışan bir sayaç yok."]),
    "kalan":             ("normal", ["{tur} bitmesine {kalan} kaldı."]),

    # --- hatırlatıcı (uyarı - İster 4)
    "hatirlatici_kur":   ("mutlu",  ["Tamam, {sure} sonra hatırlatacağım."]),
    "hatirlatici_sure_yok": ("saskin", ["Ne zaman hatırlatayım? Örneğin, on dakika sonra su içmeyi hatırlat diyebilirsin."]),
    "hatirlatma":        ("saskin", ["Hatırlatma! {mesaj}"]),
    "hatirlatma_bos":    ("saskin", ["Hatırlatma zamanı geldi!"]),
    "hatirlatici_iptal": ("normal", ["Hatırlatıcıları iptal ettim."]),
    "hatirlatici_yok":   ("saskin", ["Kurulu bir hatırlatıcı yok."]),

    # --- yüz ifadesi gösterme ("mutlu ol", "yüz ifadelerini göster")
    "yuz_mutlu":         ("mutlu",  ["Bak, ne kadar mutluyum!", "Çok mutluyum!"]),
    "yuz_uzgun":         ("uzgun",  ["Şu an biraz üzgünüm."]),
    "yuz_saskin":        ("saskin", ["Vay canına! Çok şaşırdım!"]),
    "yuz_uykulu":        ("uykulu", ["Uykum geldi..."]),
    "yuz_normal":        ("normal", ["Normal halim bu."]),
    "yuz_sinirli":       ("sinirli", ["Grr! Şu an çok sinirliyim!"]),
    "yuz_tanitim":       ("mutlu",  ["Sana yüz ifadelerimi göstereyim."]),

    # --- araştırma modu
    "arastirma_gir":     ("arastirma", ["Araştırma moduna geçtim. Sorunu sorabilirsin.",
                                     "Tamam, araştırma modundayım. Ne öğrenmek istersin?"]),
    "arastirma_cik":     ("normal", ["Normal moda döndüm."]),
    "arastiriyor":       ("dusunuyor", ["Hemen bakıyorum.", "Bir saniye, araştırıyorum."]),
    "arastirma_iptal":   ("arastirma", ["Tamam, vazgeçtim."]),
    "arastirma_ayar_yok":("uzgun",  ["Araştırma modu henüz ayarlanmadı."]),
    "arastirma_baglanti":("uzgun",  ["Şu an araştırma servisine ulaşamıyorum. İnternet bağlantısını kontrol eder misin?"]),
    "arastirma_yetki":   ("uzgun",  ["Araştırma servisi anahtarımı kabul etmedi."]),
    "arastirma_istek":   ("uzgun",  ["Araştırma ayarlarında bir sorun var. Terminaldeki hata mesajına bakmak gerekiyor."]),
    "arastirma_limit":   ("uzgun",  ["Araştırma servisinin kullanım sınırına ulaştık, biraz sonra tekrar dene."]),
    "arastirma_cevap":   ("saskin", ["Buna bir cevap alamadım, başka şekilde sorar mısın?"]),

    # --- anlaşılamayan / hata
    "anlamadim":         ("saskin", ["Anlayamadım, tekrar söyler misin?", "Bunu anlayamadım.",
                                     "Bunu bilmiyorum. Araştırmamı istersen araştırma moduna geç de."]),
    "hata":              ("uzgun",  ["Bir sorun oluştu."]),
}


def tepki_sec(olay, **degerler):
    """(yuz, metin) döner. Tabloda olmayan olay için şaşkın yüz + 'anlamadım'."""
    yuz, cumleler = TEPKILER.get(olay, TEPKILER["anlamadim"])
    metin = random.choice(cumleler)
    try:
        metin = metin.format(**degerler)
    except (KeyError, IndexError):
        pass
    return yuz, metin
