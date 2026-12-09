# -*- coding: utf-8 -*-
"""
Robot Masaüstü Yardımcısı - AYARLAR
Değiştirmek isteyeceğiniz her şey bu dosyada.
"""
import os

TEMEL_KLASOR = os.path.dirname(os.path.abspath(__file__))

# ---------------------------------------------------------------
# ROBOTUN ADI
# ---------------------------------------------------------------
ROBOT_ADI = "Bimo"

# ---------------------------------------------------------------
# UYANDIRMA (İster 1)
# ---------------------------------------------------------------
# Robot uykudayken sadece bu ifadeleri dinler. Küçük harfle yazın.
# Kelimeler Vosk Türkçe modelinin sözlüğünde olmalı. Sözlükte olmayan
# kelime içeren ifadeler açılışta uyarıyla birlikte devre dışı bırakılır
# (kontrol için: python3 dinle_test.py kelime1 kelime2).
#
# "bimo" sözlükte yok. Vosk, "Hey Bimo" denince bunu "hey bi mu" olarak
# yazıyor (dinle_test.py ile denendi), bu yüzden o yazılışı kullanıyoruz.
UYANDIRMA_IFADELERI = ["hey bi mu", "merhaba bi mu", "merhaba robot", "hey robot"]

# Son komuttan sonra robot kaç saniye uyanık kalsın (bu sürede
# uyandırma kelimesi söylemeden yeni komut verilebilir).
AKTIF_KALMA_SURESI = 15

# Robot konuşurken de mikrofon bu ifade için dinlenir; duyulursa robot susar.
# Kısa ve sık kullanılan kelimeler ("sus", "dur") başka sesler bu kelimeye benzetilip
# yanlışlıkla kesmeye yol açtığı için tek, iki kelimelik ve az kullanılan bir ifade seçildi.
# Kelimeler Vosk sözlüğünde olmalı (kontrol: python3 dinle_test.py konuşmayı durdur).
KESME_IFADELERI = ["konuşmayı durdur"]

# Ortamdaki konuşmaları komut sanmasın diye:
# - Uyandıktan sonraki İLK cümle anlaşılamazsa robot "Anlayamadım" der.
# - Sonraki cümlelerden komuta uymayanlar ve bu sınırdan uzun olanlar
#   sessizce yok sayılır (ilk cümle için sınırın iki katı geçerli).
ARKA_PLAN_KELIME_SINIRI = 8

# ---------------------------------------------------------------
# SES (mikrofon + hoparlör, USB ses kartı)
# ---------------------------------------------------------------
# 'aplay -l' çıktısında "card 2: Device [USB PnP Sound Device]" yazıyordu.
# Kart numarası (2) USB takılma sırasına göre değişebilir, bu yüzden
# kartın adını (Device) kullanıyoruz.
SES_KARTI = "plughw:CARD=Device,DEV=0"
ORNEKLEME_HIZI = 16000

VOSK_MODEL_YOLU = os.path.join(TEMEL_KLASOR, "modeller", "vosk-model-small-tr-0.3")

# Türkçe seslendirme (TTS): espeak-ng
ESPEAK_SES = "tr"
ESPEAK_HIZ = 150      # kelime/dakika
ESPEAK_PERDE = 60     # 0-99, yüksek değer daha ince ses

# ---------------------------------------------------------------
# EKRAN (2.8" ILI9341 SPI)
# ---------------------------------------------------------------
EKRAN_SPI_BUS = 0        # /dev/spidev0.0
EKRAN_SPI_CS = 0
EKRAN_DC_PIN = 31        # Jetson BOARD pin numarası
EKRAN_RESET_PIN = 29
EKRAN_SPI_HIZ = 8000000  # amfi gürültüsüne karşı 8 MHz (16000000 da çalışıyor)
EKRAN_TAZELEME_SN = 10   # ekran ayarları bu aralıkla yeniden gönderilir (beyaz/soluk ekrandan kurtarma)
EKRAN_YON = 0x28         # renkler ters ise 0x20, görüntü ters ise 0xE8

# ---------------------------------------------------------------
# GÜÇ MODU (program başlarken ayarlanır, sudo / servis ile çalışırken)
# ---------------------------------------------------------------
# "5W"  : 2 çekirdek, daha az akım. Aşırı akım (OC ALARM) ve beyaz ekran sorunları
#         yüzünden şu an önerilen mod.
# "MAXN": 4 çekirdek, tam hız. Konuşma tanıma geride kalıyorsa ("overrun") denenebilir;
#         denerken `dmesg | grep -c "OC ALARM"` sayısını ve ekranı izleyin.
# None  : programa dokunma, Jetson'ın o anki modu kalsın.
GUC_MODU = "5W"

# ---------------------------------------------------------------
# HAVA DURUMU (Open-Meteo, API anahtarı gerekmez)
# ---------------------------------------------------------------
SEHIR_ADI = "İstanbul"
ENLEM = 41.0082
BOYLAM = 28.9784
HAVA_GUNCELLEME_DK = 30

# ---------------------------------------------------------------
# ÇALIŞMA / MOLA SAYAÇLARI (İster 5)
# ---------------------------------------------------------------
VARSAYILAN_CALISMA_DK = 25
VARSAYILAN_MOLA_DK = 5
CALISMADAN_SONRA_OTOMATIK_MOLA = True

# ---------------------------------------------------------------
# ARAŞTIRMA MODU (uzaktaki dil modeli; robotun üzerinde LLM çalışmaz)
# ---------------------------------------------------------------
# "Araştırma moduna geç" denince robot soruları bu servise gönderir.
# OpenAI uyumlu "chat completions" adresi olmalı. Örnekler:
#   GitHub Copilot (copilot-api proxy'si):  "http://<proxy-ip>:4141/v1/chat/completions"
#   Google Gemini:  "https://generativelanguage.googleapis.com/v1beta/openai/chat/completions"
# Boş bırakılırsa araştırma modu "henüz ayarlanmadı" der, normal mod etkilenmez.
#
# Seçilen servis: Google Gemini API (ücretsiz katman, anahtar Google AI Studio'dan).
ARASTIRMA_API_ADRESI = "https://generativelanguage.googleapis.com/v1beta/openai/chat/completions"
# Ücretsiz katmandaki hızlı bir model. Hata verirse ör. "gemini-2.5-flash" deneyin;
# güncel model adları: aistudio.google.com
ARASTIRMA_MODEL = "gemini-3.5-flash-lite"
# Servise özel ek parametreler. Gemini'nin yeni modelleri cevap vermeden önce "düşünür";
# "low" bu süreyi kısaltır (robotun daha hızlı cevap vermesi için).
ARASTIRMA_EK_PARAMETRELER = {"reasoning_effort": "low"}

# API anahtarı koda yazılmaz; bu dosyanın içine tek satır olarak yazılır.
ARASTIRMA_ANAHTAR_DOSYASI = os.path.join(TEMEL_KLASOR, "api_anahtari.txt")
ARASTIRMA_ANAHTAR_BASLIGI = "Authorization"   # Azure OpenAI için "api-key"

ARASTIRMA_ZAMAN_ASIMI = 30          # saniye
# Gemini'de "düşünme" de bu sınırdan harcanabildiği için cömert tutuluyor;
# cevapları kısa tutan, sistem mesajındaki "en fazla 3-4 cümle" talimatı.
ARASTIRMA_MAKS_TOKEN = 1024
ARASTIRMA_AKTIF_KALMA_SURESI = 60   # araştırma modunda soru beklenecek süre (sn)
# Soru sorarken verilen kısa duraklamalarda cümle parçalanmasın diye, bu kadar saniye
# içinde gelen devam parçaları aynı soruya eklenir.
ARASTIRMA_BIRLESTIRME_SN = 1.5
ARASTIRMA_GECMIS_UZUNLUGU = 6       # hatırlanacak mesaj sayısı (3 soru + 3 cevap)
ARASTIRMA_SISTEM_MESAJI = (
    "Sen Bimo adında, masaüstünde duran küçük ve sevimli bir yardımcı robotsun. "
    "Cevapların hoparlörden sesli okunacak. Her zaman Türkçe, sade ve kısa cevap ver: "
    "en fazla 3-4 kısa cümle. Madde işareti, başlık, tablo, emoji, bağlantı veya kod kullanma. "
    "Emin olmadığın bilgileri uydurma, bilmediğini söyle."
)
