# Bimo — Masaüstü Yardımcı Robot

**Robot Masaüstü Yardımcısı** projesi · kod sürümü **v0.4.2** · 27 Kasım 2026

Bimo, masa üzerinde duran, sesli komutlarla çalışan küçük bir yardımcı robottur. Ekranında yüz ifadeleri gösterir, Türkçe konuşur; saati, hava durumunu, çalışma ve mola sürelerini takip eder. Bütün konuşma tanıma işi internetsiz olarak robotun üzerinde yapılır (yalnızca hava durumu için internet gerekir).

---

## İçindekiler

1. [Proje isterleri ve karşılanma durumu](#1-proje-isterleri-ve-karşılanma-durumu)
2. [Donanım](#2-donanım)
3. [Bağlantılar](#3-bağlantılar)
4. [Sıfırdan kurulum](#4-sıfırdan-kurulum)
5. [Çalıştırma](#5-çalıştırma)
6. [Komutlar](#6-komutlar)
7. [Yazılım yapısı](#7-yazılım-yapısı)
8. [Ayarlar (config.py)](#8-ayarlar-configpy)
9. [Karşılaşılan sorunlar ve çözümleri](#9-karşılaşılan-sorunlar-ve-çözümleri)
10. [Bilinen kısıtlar ve sıradaki adımlar](#10-bilinen-kısıtlar-ve-sıradaki-adımlar)
11. [Sürüm geçmişi](#11-sürüm-geçmişi)

---

## 1. Proje isterleri ve karşılanma durumu

| # | İster | Nasıl karşılandı | Durum |
|---|---|---|---|
| 1 | Robotun kullanıcı komutuyla aktif hale gelmesi | Mikrofon sürekli açık; robot uykudayken yalnızca **"Hey Bimo"** ifadesini dinler (Vosk, gramer modu) | ✅ |
| 2 | Mutlu, üzgün, şaşkın, uykulu, normal yüz ifadeleri | 2.8" TFT ekranda beş ifade + göz kırpma animasyonu (ek olarak **sinirli** ifadesi) | ✅ |
| 3 | Sesli komut alma, uygun yüzle tepki ve görevi yapma | Vosk ile konuşma → yazı; kural tabanlı komut tanıma; her komutun bir görevi ve yüzü var | ✅ |
| 4 | Selamlama, onay, uyarıda Türkçe sesli yanıt | espeak-ng ile Türkçe seslendirme | ✅ |
| 5 | Ekranda saat, hava, çalışma/mola süreleri; süre sonunda bildirim | Üst çubukta saat + hava, alt çubukta sayaç + ilerleme çubuğu; süre dolunca bip + sesli bildirim | ✅ |
| 6 | Yüz ifadesinin ve sesli yanıtın otomatik seçilmesi | `tepkiler.py`: her olay için yüz + cümle tablosu; robot bu tablodan otomatik seçer | ✅ |

![Yüz ifadeleri](onizleme/tum_yuzler.png)

_(Önizleme resmi `python3 yuz_onizleme.py` komutuyla `onizleme/` klasörüne üretilir.)_

---

## 2. Donanım

| Parça | Model / özellik | Not |
|---|---|---|
| İşlem birimi | **NVIDIA Jetson Nano 2GB Developer Kit** | JetPack 4.6.1 (Ubuntu 18.04, Python 3.6) |
| Güç | USB-C adaptör **5V ⎓ 3A** | Telefon adaptörü kullanılıyor; etikette 5V 3A yazmalı. Bilgisayarın USB portu yetmez |
| Depolama | microSD **32GB** | LLM'li sürüm için 64GB önerilir |
| İnternet | USB Wi-Fi adaptörü | 2GB modelde dahili Wi-Fi yok; sürücü kurmadan çalıştı (`wlan0`) |
| Ses kartı | USB ses kartı ("USB PnP Sound Device") | Jetson 2GB'de dahili ses çıkışı/girişi yok |
| Mikrofon | 3.5 mm PC mikrofonu | Fişi **3 bantlı (TRS)** olmalı |
| Amfi | **PAM8403** modülü (ses ayar düğmeli) | 5V, köprü (BTL) çıkışlı |
| Hoparlör | 4Ω 3W | Metal tırnaklı |
| Ekran | **2.8" TFT SPI 240x320, ILI9341** (kırmızı kart, V1.2, dokunmatikli) | Dokunmatik ve SD yuvası kullanılmıyor |
| Kablolar | Dişi-dişi, erkek-dişi, erkek-erkek jumper; krokodil kablolar; 3.5 mm erkek-erkek aux kablo | Amfi bağlantıları şimdilik lehimsiz |

---

## 3. Bağlantılar

### Jetson 40 pinli başlık

Pin 1'in yanında kartta "1" yazısı / üçgen işareti vardır. Tek numaralı pinler bir sırada, çift numaralılar diğer sıradadır.

```
Tek sıra:   1   3   5   7   9  11  13  15  17  19  21  23  25  27  29  31
Çift sıra:  2   4   6   8  10  12  14  16  18  20  22  24  26
```

### TFT ekran (dişi-dişi jumper)

| Ekran pini | Jetson pini | Görevi |
|---|---|---|
| VCC | **2** (5V) | Besleme |
| GND | **6** | Toprak |
| CS | **24** | SPI çip seçimi |
| RESET | **29** | Sıfırlama (GPIO) |
| DC | **31** | Veri/komut (GPIO) |
| SDI (MOSI) | **19** | SPI veri |
| SCK | **23** | SPI saat |
| LED | **17** (3.3V) | Arka ışık |
| SDO (MISO) | **21** | SPI veri (ekrandan) |
| T_IRQ, T_DO, T_DIN, T_CS, T_CLK, SD_* | — | Boş |

- Ekranın arkasındaki **J1** lehim noktaları **açık** olmalı (birleşik değil). Açıkken kart üzerindeki regülatör 5V'u 3.3V'a düşürür, VCC 5V'a bağlanabilir.
- **Pin 1 (3.3V) ile pin 2 (5V) yan yana** — VCC'nin pin 2'de olduğundan emin olun.

### Ses yolu

```
Mikrofon ──► USB ses kartı (mikrofon girişi, pembe)
                  │
                Jetson (USB)
                  │
USB ses kartı (KULAKLIK çıkışı, yeşil) ──aux kablo──► PAM8403 (L, G) ──► Hoparlör (L+, L−)
                                                       ▲
                                     Jetson pin 4 (5V) + pin 9 (GND)
```

| Bağlantı | Nereden | Nereye | 
|---|---|---|
| Aux kablo | Ses kartının **kulaklık** çıkışı | Serbest fişin **ucu** → amfi **L**, **gövdesi** → amfi **G** (ortadaki halka boş) |
| Amfi gücü | Jetson pin **4** (5V), pin **9** (GND) | Amfi **Power +**, **Power −** (erkek-dişi jumper) |
| Hoparlör | Amfi **L+**, **L−** | Hoparlörün + ve − tırnağı |

⚠️ **Uyarılar**
- PAM8403'ün çıkışı köprü tipidir: **L− toprak (GND) değildir.** Hoparlörün iki ucu yalnızca L+ ve L−'ye gider.
- Amfi girişi etiketleri kartta **L, G, B** yazıyor; **B = R** (sağ kanal) baskısıdır, kullanılmıyor.
- Aux kablo ses kartının **mikrofon** girişine takılırsa ses gelmez, yalnızca cızırtı olur.
- **Jetson pinlerine asla krokodil kablo takmayın** (komşu pine değip kartı bozabilir).

### Şu anki geçici bağlantı (lehimsiz)

Amfi modülünün deliklerinde pin yok. Test için erkek-erkek jumper'lar deliklere eğilerek bastırıldı ve bantlandı; aux fişi ve hoparlör tırnakları krokodil kablolarla bağlandı. Kalıcı kurulumda bu bağlantılar lehimlenecek.

---

## 4. Sıfırdan kurulum

### 4.1 İşletim sistemi (bilgisayarda)

1. NVIDIA Jetson Download Center'dan **Jetson Nano 2GB Developer Kit SD Card Image** (`jetson-nano-2gb-jp461-sd-card-image.zip`) indirilir. **4GB modelin imajı 2GB'de çalışmaz.**
2. SD kart **SD Card Formatter** ile biçimlendirilir, **balenaEtcher** ile imaj yazılır. Windows "biçimlendir" derse **İptal**.
3. Jetson'a SD kart, HDMI monitör, klavye, fare takılır; **monitör açıkken** güç en son verilir.
4. Kurulum sihirbazı: Türkçe klavye, kullanıcı adı (Türkçe karakter ve boşluk yok), APP Partition Size varsayılan (en büyük), **Create SWAP File** seçili, güç modu MAXN.
5. Kontrol: `free -h` → Swap satırı 0'dan büyük olmalı.

### 4.2 Wi-Fi

```bash
nmcli device                          # wlan0 görünmeli
nmcli device wifi list
sudo nmcli --ask device wifi connect "AĞ_ADI"
ping -c 3 google.com
```
Ucuz USB adaptörler çoğunlukla yalnızca 2.4 GHz destekler.

### 4.3 Güncelleme ve temel araçlar

```bash
sudo apt update && sudo apt upgrade -y        # yapılandırma sorusu çıkarsa: N
sudo apt install -y python3-pip git nano htop alsa-utils
sudo -H pip3 install -U jetson-stats          # jtop
sudo reboot
```

### 4.4 SPI'ı açma (ekran için)

Sistem dili Türkçe olduğu için araç `LC_ALL=C` ile çalıştırılmalı (bkz. [Sorunlar](#9-karşılaşılan-sorunlar-ve-çözümleri)):
```bash
sudo LC_ALL=C /opt/nvidia/jetson-io/jetson-io.py
```
Configure Jetson 40pin Header → Configure header pins manually → **spi1 (19,21,23,24,26)** (boşlukla seç) → Back → Save pin changes → Save and reboot.

Açılıştan sonra:
```bash
sudo modprobe spidev
echo spidev | sudo tee /etc/modules-load.d/spidev.conf   # her açılışta yüklensin
ls /dev/spidev*                                          # /dev/spidev0.0 görünmeli
grep DEFAULT /boot/extlinux/extlinux.conf                # DEFAULT JetsonIO
```

### 4.5 C++ kütüphanesi güncellemesi (Vosk için gerekli)

Vosk'un hazır paketi Ubuntu 18.04'ün C++ kütüphanesinden daha yenisini istiyor. Yalnızca `libstdc++6` güncellenir, sonra depo kaldırılır:
```bash
sudo add-apt-repository ppa:ubuntu-toolchain-r/test
sudo apt install --only-upgrade libstdc++6        # hiçbir paket KALDIRILMAMALI
sudo add-apt-repository --remove ppa:ubuntu-toolchain-r/test
strings /usr/lib/aarch64-linux-gnu/libstdc++.so.6 | grep GLIBCXX_3.4.2   # 3.4.26 ve üstü görünmeli
```
⚠️ Depo eklenmişken `sudo apt upgrade` çalıştırılmamalı (derleyiciler test deposundan güncellenmeye çalışır).

### 4.6 Robot yazılımı

Kod `~/ws_robot` klasöründe tutulur.
```bash
mkdir -p ~/ws_robot
unzip -q ~/İndirilenler/robot.zip -d /tmp/robot_yeni
cp -r /tmp/robot_yeni/robot/. ~/ws_robot/
cd ~/ws_robot
bash kurulum.sh
```
`kurulum.sh` şunları kurar: espeak-ng, python3-pil, python3-numpy, python3-dev, libffi-dev, pip 21.3.1 (Python 3.6'yı destekleyen son sürüm), spidev, vosk 0.3.45 ve **Vosk Türkçe modeli** (`vosk-model-small-tr-0.3`, ~35 MB → `modeller/`). Sonunda `vosk tamam` ve `spidev tamam` yazmalı.

Ses ayarı:
```bash
alsamixer -c 2        # F3: çalma seviyesi (~%50), F4: mikrofon (Mic ~%70, CAPTURE açık)
                      # Çalma görünümünde Mic sütunu MM (kapalı) olmalı, yoksa geri besleme olur
sudo alsactl store    # ayarları kalıcı yap
```

### 4.7 Güç ayarı

Robot çalışırken aşırı akım uyarıları (OC ALARM) ve ekranın beyazlaması görüldüğü için şu an **5W modu** kullanılıyor:
```bash
sudo nvpmodel -m 1    # 5W (MAXN için: -m 0)
sudo nvpmodel -q
```
Amfinin ses düğmesi yarının altında tutuluyor.

### 4.8 Dil modeli (isteğe bağlı)

kreier'in Jetson Nano için hazır derlenmiş, CUDA destekli llama.cpp'si:
```bash
sudo apt install -y curl
curl -fsSL https://kreier.github.io/llama.cpp-jetson.nano/install.sh | bash && source ~/.bashrc
llama-cli -hf Qwen/Qwen2.5-0.5B-Instruct-GGUF:Q4_K_M --n-gpu-layers 99 -c 1024   # deneme
```
Model ~1 GB RAM kullanıyor; İngilizcede iyi, **Türkçede zayıf**. Bu yüzden komutlar dil modeline bırakılmadı (bkz. [Yazılım yapısı](#7-yazılım-yapısı)).

---

## 5. Çalıştırma

```bash
cd ~/ws_robot
sudo python3 main.py              # sesli mod
sudo python3 main.py --klavye     # komutları klavyeden yaz (mikrofon/Vosk kullanmaz)
bash dil_modeli_baslat.sh         # isteğe bağlı, AYRI bir terminalde (llama-server, port 8080)
```

Bilgisayarda donanımsız deneme: `python3 main.py --klavye --ekransiz --sessiz`

Kapatmak: **Ctrl + C**.

### Yardımcı araçlar

| Komut | Ne yapar |
|---|---|
| `python3 dinle_test.py bimo robot` | Kelimeler Vosk sözlüğünde var mı? |
| `python3 dinle_test.py` | 20 saniye dinler, Vosk'un ne duyduğunu yazar (uyandırma kelimesi seçerken) |
| `python3 yuz_onizleme.py` | Yüz ifadelerini `onizleme/` klasörüne PNG olarak kaydeder |
| `sudo python3 yuz_onizleme.py --ekran` | Yüz ifadelerini TFT ekranda sırayla gösterir |
| `dmesg \| grep -c "OC ALARM"` | Aşırı akım uyarısı sayısı (güç sorunu takibi) |

### Kodu güncelleme

Yeni `robot.zip` indirildiğinde (eski zip önce silinmeli ki yeni dosya `robot (1).zip` adıyla inmesin):
```bash
YENI=$(ls -t ~/İndirilenler/robot*.zip | head -1)
rm -rf /tmp/robot_yeni && unzip -q "$YENI" -d /tmp/robot_yeni
cp -r /tmp/robot_yeni/robot/. ~/ws_robot/      # modeller/ klasörüne dokunmaz
```
Not: `config.py` da üzerine yazılır; elle yapılan ayarlar varsa tekrar yapılmalı.

---

## 6. Komutlar

### Uyandırma

| Durum | Söylenen | Robot |
|---|---|---|
| Uykudayken | **"Hey Bimo"** (ya da "merhaba robot", "hey robot") | "Efendim?" / "Seni dinliyorum." / "Buyur?" |
| Uyanıkken | Tekrar "Hey Bimo" | Yine "Efendim?" der, dinleme süresi yenilenir |

Robot konuşmasını **bitirdikten sonra** komut söylenmelidir (robot konuşurken mikrofonu dinlemez). Son komuttan 15 saniye sonra robot kendiliğinden uykuya döner.

### Komut listesi

| Komut | Örnek | Robot | Yüz |
|---|---|---|---|
| Saat | "saat kaç" | "Saat 20 36." | normal |
| Tarih | "bugün günlerden ne" | "Bugün 27 Kasım Cuma." | normal |
| Hava | "hava nasıl", "dışarısı soğuk mu" | "İstanbul için hava 14 derece, kapalı." | normal |
| Çalışma başlat | "25 dakika çalışma başlat", "derse başlıyorum" | "Tamam, 25 dakikalık çalışma başladı. Kolay gelsin!" (süre yoksa 25 dk) | mutlu |
| Mola | "on dakika mola", "molaya geç", "dinlenmek istiyorum", "ara ver" | "10 dakikalık mola başladı…" (süre yoksa 5 dk). Çalışma sürüyorsa çalışma **duraklatılır** | mutlu |
| Molayı bitir | "molayı bitir" | Mola biter, bekleyen çalışma kaldığı yerden sürer | mutlu |
| Duraklat | "çalışmayı durdur", "duraklat" | Çalışma duraklatılır (silinmez) | normal |
| Devam | "devam et", "çalışmaya devam" | Çalışma kaldığı yerden sürer | mutlu |
| Bitir | "çalışmayı bitir", "iptal et" | Sayaç tamamen kapanır | normal |
| Kalan süre | "ne kadar kaldı" | "Çalışmanın bitmesine 12 dakika kaldı." | normal |
| Hatırlatıcı | "on dakika sonra su içmeyi hatırlat" | "Tamam, 10 dakika sonra hatırlatacağım." | mutlu |
| Hatırlatıcı iptal | "hatırlatıcıyı iptal et" | "Hatırlatıcıları iptal ettim." | normal |
| Yüz göster | "mutlu ol", "üzgün yüz yap", "sinirli ol" | O ifadeyi gösterir | istenen |
| Tüm yüzler | "yüz ifadelerini göster" | Altı ifadeyi sırayla gösterir | sırayla |
| Kimlik | "sen kimsin", "adın ne" | "Ben Bimo, senin masaüstü yardımcınım." | mutlu |
| Selamlama | "merhaba", "naber", "nasılsın" | "Selam! Buradayım." | mutlu |
| Teşekkür | "teşekkürler", "sağ ol" | "Rica ederim!" | mutlu |
| Sinirlenme | "sen hiçbir şey anlamıyorsun", "aptal" | "Hey! Ben elimden geleni yapıyorum!" | **sinirli** |
| Uyku | "uyu", "uyku moduna geç", "kapat", "sus" | "Tamam, uyku moduna geçiyorum…" | uykulu |
| Diğer | — | Dil modeli çalışıyorsa ona sorar; değilse "Anlayamadım" | şaşkın |

**Süreler** rakamla ya da yazıyla söylenebilir: "yirmi beş dakika", "bi dakika", "yarım saat", "bir buçuk saat", "bir saat yirmi dakika", "90 saniye".

### Otomatik bildirimler

| Olay | Robot | Yüz |
|---|---|---|
| Çalışma süresi doldu | bip + "Çalışma süren doldu! 5 dakikalık mola başladı." | şaşkın |
| Mola doldu (bekleyen çalışma varsa) | bip + "Mola bitti! Çalışmaya kaldığın yerden devam ediyoruz…" | mutlu |
| Mola doldu | bip + "Mola bitti, çalışmaya dönme zamanı." | üzgün |
| Hatırlatma | bip + "Hatırlatma! su içmeyi" | şaşkın |

### Ortam konuşması filtresi

Uyandıktan sonraki **ilk** cümle anlaşılamazsa robot "Anlayamadım" der. Sonraki cümlelerden hiçbir komuta uymayanlar, 8 kelimeden uzun olanlar ve "… dedim", "demedim" gibi aktarma cümleleri **yok sayılır** (terminalde `[YOK SAYILDI]`). Böylece robotun yanındaki konuşmalar komut sanılmaz.

Ayrıntılı komut kuralları ve tetikleyen kelimelerin tam listesi `komutlar.py` içindedir.

### Ekran düzeni

```
┌──────────────────────────────────────┐
│ 20:36      ● Dinliyorum      ☁ 14°   │  ← saat, dinleme durumu, hava
├──────────────────────────────────────┤
│                                      │
│              ( yüz )                 │  ← 6 ifade, göz kırpma
│                                      │
├──────────────────────────────────────┤
│ altyazı / Çalışma 24:13 ▬▬▬ / tarih  │  ← robotun cümlesi, sayaç ya da tarih
└──────────────────────────────────────┘
```

---

## 7. Yazılım yapısı

```
 Dinleyici (mikrofon, Vosk) ─┐
 Sayaçlar (süre doldu)       ├──► olay kuyruğu ──► Robot (main.py, karar verir)
 Klavye (test modu)          ┘                         │
                                                       ├──► komutlar.py  (cümle → niyet)
                                                       ├──► tepkiler.py  (olay → yüz + cümle)
                                                       ├──► Arayüz → Ekran (yüz, saat, hava, sayaç)
                                                       └──► Seslendirici (espeak-ng → hoparlör)
```

| Dosya | Görevi | İster |
|---|---|---|
| `main.py` | Ana program; olayları alır, karar verir, uyku/uyanıklık | hepsi |
| `config.py` | **Bütün ayarlar** | — |
| `dinleyici.py` | Sürekli dinleme, uyandırma, konuşmayı yazıya çevirme (Vosk) | 1, 3 |
| `komutlar.py` | Cümleden komutu (niyeti) bulur; Türkçe sayıları okur | 3 |
| `tepkiler.py` | **Olay → yüz ifadesi + Türkçe cümle tablosu** | 4, 6 |
| `ses.py` | Türkçe seslendirme (espeak-ng) ve bildirim sesi | 4, 5 |
| `yuzler.py` | 6 yüz ifadesi, hava simgeleri, ekran çubukları | 2, 5 |
| `arayuz.py` | Ekranı ayrı thread'de günceller; göz kırpma; otomatik tazeleme | 2 |
| `ekran.py` | ILI9341 SPI ekran sürücüsü (kendi yazdığımız) | 2 |
| `hava.py` | Hava durumu (Open-Meteo, API anahtarı gerekmez) | 5 |
| `sayac.py` | Çalışma/mola sayacı, duraklatma/devam, hatırlatıcılar | 5 |
| `dil_modeli.py` | Tanımsız cümleleri llama-server'a sorar (isteğe bağlı) | 3 |
| `yardimci.py` | Türkçe tarih, süre metinleri | — |
| `dinle_test.py`, `yuz_onizleme.py` | Test araçları | — |
| `kurulum.sh`, `dil_modeli_baslat.sh` | Kurulum ve dil modeli başlatma | — |

### Tasarım kararları

- **Komut tanıma kural tabanlı.** Dil modeli (Qwen2.5-0.5B) Türkçede zayıf, saat/hava/sayaç gibi işleri zaten yapamaz (metin üretir, saati bilmez). Kurallar hızlı, güvenilir ve Türkçede sorunsuz. Dil modeli yalnızca hiçbir komuta uymayan sorular için kullanılıyor.
- **Uyandırma için Vosk gramer modu.** Uykudayken Vosk'a yalnızca uyandırma ifadeleri verilir; işlemci yükü ve yanlış uyanma azalır. Uyanınca serbest tanımaya geçilir.
- **"Bimo" Vosk sözlüğünde yok.** Vosk "Hey Bimo"yu "hey bi mu" diye yazdığı için uyandırma ifadesi bu yazılışla tanımlandı. Sözlükte olmayan kelime içeren ifadeler açılışta otomatik devre dışı kalır.
- **Robot konuşurken mikrofon yok sayılır** (kendi sesini komut sanmasın).
- **Mikrofon `arecord` ile okunur** (ek ses kütüphanesi gerekmez), 2 saniyelik tamponla.
- **Ekran:** Kütüphane yerine kendi küçük sürücümüz (spidev + Jetson.GPIO + PIL + numpy), Pillow 5.1 ile uyumlu çizim. Yalnızca değişen bölge SPI'a gönderilir. Ekran ayarları 20 saniyede bir ve her konuşmadan sonra yeniden gönderilir (beyaz ekrandan otomatik kurtarma).
- **"Durdur" geri alınabilir.** Vosk "duraklat"ı bazen "durdur" diye duyduğu için "durdur" çalışmayı silmez, duraklatır; tamamen kapatmak için "bitir/iptal" gerekir.
- **Ses kartı adıyla seçilir** (`plughw:CARD=Device,DEV=0`), çünkü kart numarası USB takılma sırasına göre değişebilir.
- Kod **Python 3.6 ve Pillow 5.1** ile uyumludur.

---

## 8. Ayarlar (`config.py`)

| Ayar | Değer | Açıklama |
|---|---|---|
| `ROBOT_ADI` | `"Bimo"` | Robotun kendini tanıtırken kullandığı ad |
| `UYANDIRMA_IFADELERI` | `["hey bi mu", "merhaba bi mu", "merhaba robot", "hey robot"]` | Uyandırma ifadeleri (Vosk yazılışıyla) |
| `AKTIF_KALMA_SURESI` | `15` | Son komuttan sonra uyanık kalma süresi (sn) |
| `ARKA_PLAN_KELIME_SINIRI` | `8` | Bundan uzun cümleler ortam konuşması sayılır |
| `SES_KARTI` | `"plughw:CARD=Device,DEV=0"` | USB ses kartı |
| `ESPEAK_SES`, `ESPEAK_HIZ`, `ESPEAK_PERDE` | `"tr"`, `150`, `60` | Robotun sesi |
| `EKRAN_SPI_HIZ` | `8000000` | 8 MHz (amfi gürültüsüne karşı) |
| `EKRAN_TAZELEME_SN` | `20` | Ekran ayarlarının yeniden gönderilme aralığı |
| `EKRAN_YON` | `0x28` | Renkler ters → `0x20`, görüntü ters → `0xE8` |
| `SEHIR_ADI`, `ENLEM`, `BOYLAM` | İstanbul, 41.0082, 28.9784 | Hava durumu konumu |
| `VARSAYILAN_CALISMA_DK`, `VARSAYILAN_MOLA_DK` | `25`, `5` | Süre söylenmezse |
| `CALISMADAN_SONRA_OTOMATIK_MOLA` | `True` | Çalışma bitince mola otomatik başlasın |
| `DIL_MODELI_ACIK` | `True` | llama-server çalışmıyorsa robot "Anlayamadım" der |

Yeni cümle ya da yüz eşleştirmesi eklemek için `tepkiler.py`, yeni komut eklemek için `komutlar.py` düzenlenir.

---

## 9. Karşılaşılan sorunlar ve çözümleri

| Sorun | Sebep | Çözüm |
|---|---|---|
| İlk açılışta kurulum sihirbazı yerine "complete setup on the serial port" mesajı | Monitör açılışta algılanmadı | Monitör açık ve bağlıyken gücü yeniden verdik |
| Hoparlörden ses yok, sadece cızırtı | Aux kablo ses kartının **mikrofon** girişine takılıydı | Kulaklık girişine takıldı |
| `aplay: command not found` | alsa-utils kurulu değildi | `sudo apt install alsa-utils` |
| `jetson-io.py` menü açmadan kapanıyor | **Türkçe dil ayarı** (`lsblk: unknown column: mountpoint`; küçük i → büyük İ) | `sudo LC_ALL=C /opt/nvidia/jetson-io/jetson-io.py` |
| `/dev/spidev*` yok | spidev modülü otomatik yüklenmiyor | `sudo modprobe spidev` + `/etc/modules-load.d/spidev.conf` |
| `import vosk` → Segmentation fault | Asıl hata gizleniyordu: Ubuntu'nun hata raporlayıcısı (apport) Türkçe dil ayarında kendisi çöküyor | Hata `try/except` ile görüldü; `main.py`'de `sys.excepthook` düzeltildi |
| `libvosk.so: undefined symbol ..._cxx11...ostringstream` | Vosk paketi Ubuntu 18.04'ün libstdc++'ından yeni bir sürüm istiyor (pip'te Python 3.6 için yalnızca 0.3.43–0.3.45 var, hepsi aynı) | `libstdc++6` toolchain deposundan güncellendi (bkz. 4.5) |
| "bimo" sözlükte yok | Uydurma isim | `dinle_test.py` ile Vosk'un yazılışı bulundu: "hey bi mu" |
| Ekran zaman zaman bembeyaz | **Güç yetersizliği**: `dmesg`'de çok sayıda `soctherm: OC ALARM` (aşırı akım). Amfi + Jetson aynı 5V 3A adaptörde | 5W modu, amfi sesi kısıldı, SPI 8 MHz, ekranın otomatik tazelenmesi → uyarılar neredeyse kesildi, beyaz ekran görülmedi |
| `overrun!!!` mesajları (ses kaybı) | 5W modunda konuşma tanıma anlık geride kalıyor | arecord'a 2 sn tampon (`-B 2000000`) |
| Robot ortamdaki konuşmaları komut sandı | Uyanık kalınan sürede her şey dinleniyor | Ortam konuşması filtresi, uyanık kalma 15 sn |
| "Duraklat" deyince çalışma silindi | Vosk "duraklat"ı "durdur" diye duydu | "Durdur" artık duraklatıyor, "bitir" siliyor |
| Uyanıkken "Hey Bimo" deyince cevap yok | Yankı sanılıp yok sayılıyordu; serbest tanımada "hey amigo" gibi yazılıyor | Uyanıkken uyandırma ifadesi ya da "hey + tek kelime" → "Efendim?" |
| Ctrl+C'de `arecord: read error` | arecord Ctrl+C'yi kendisi yakalıyordu | Ses programları ayrı oturumda başlatılıyor |
| `grep` takıldı | `$(find ...)` boş dönünce grep klavyeden girdi bekledi | Ctrl+C |
| Güncelleme sonrası eski kod açıldı | İndirilenler'de birden fazla zip / klasör karışıklığı | Sabit çalışma klasörü `~/ws_robot` ve zip sürümünü önce kontrol eden güncelleme yöntemi |

**Genel ipucu:** Anlamsız bir hata çıkarsa önce komutun başına `LC_ALL=C` ekleyip deneyin.

---

## 10. Bilinen kısıtlar ve sıradaki adımlar

- [ ] **Amfi bağlantılarını lehimlemek** (havya + lehim teli gerekir)
- [ ] **Açılışta otomatik başlatma** (systemd servisi)
- [ ] **Kutu tasarımı**: ekran penceresi, mikrofon deliği (köpükle yalıtılmış), hoparlör delikleri, soğutucu hizasında hava deliği
- [ ] **Fan** (kapalı kutuda önerilir)
- [ ] Güç: sorun tekrar ederse amfiyi ayrı 5V kaynaktan beslemek ya da amfi girişine kondansatör eklemek
- [ ] Daha doğal Türkçe ses (Piper; Ubuntu 18.04 uyumu kontrol edilmeli)
- [ ] Türkçe için daha büyük dil modeli (5W modda ve 2GB RAM'de zor)
- [ ] Sesli komutla ses seviyesi ayarı
- [ ] Eski `~/robot` klasörünün silinmesi

Kısıtlar:
- espeak-ng sesi robotik.
- Küçük Türkçe Vosk modeli bazı kelimeleri yanlış yazabiliyor ("molaya" → "olaya", "duraklat" → "durdur"); kurallar bunlara göre genişletildi.
- 5W modunda dil modeli yavaş çalışır.

---

## 11. Sürüm geçmişi

| Sürüm | Değişiklikler |
|---|---|
| v0.1 | İlk ana kod: 5 yüz, saat, hava, çalışma/mola sayacı, hatırlatıcı, Vosk ile uyandırma ("merhaba robot"), espeak-ng, tepki tablosu, klavye modu |
| v0.1.1 | Sözlük kontrolü, apport hatasının giderilmesi |
| v0.2 | Ortam konuşması filtresi, yüz ifadesi komutları, "sus / sessiz ol", ekranın otomatik tazelenmesi, uyanık kalma 15 sn |
| v0.3 | Robotun adı **Bimo**, **sinirli** yüz ifadesi, kimlik soruları, sinirlenme tepkisi, mikrofon tamponu, SPI 8 MHz |
| v0.3.1 | "Hey Bimo" uyandırması ("hey bi mu"), "bi" = bir |
| v0.4 | Molaya geçince çalışmanın duraklatılması ve kaldığı yerden devam; "duraklat", "devam et", "kapat", "uyku moduna geç" |
| v0.4.1 | "Durdur" = duraklat, "bitir" = kapat; mola eş anlamlıları ("dinlen", "ara ver"); aktarma cümlelerinin yok sayılması |
| v0.4.2 | Uyanıkken tekrar "Hey Bimo" denince cevap; selamlama eklemeleri; Ctrl+C düzeltmesi |
