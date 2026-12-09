# Bimo — Masaüstü Yardımcı Robot

**Robot Masaüstü Yardımcısı** projesi · kod sürümü **v0.7.1** · 30 Kasım 2026

Bimo, masa üzerinde duran, sesli komutlarla çalışan küçük bir yardımcı robottur. Ekranında yüz ifadeleri gösterir, Türkçe konuşur; saati, hava durumunu, çalışma ve mola sürelerini takip eder. **Araştırma modunda** sorulan soruları internetteki bir dil modeline (Google Gemini) sorup cevabı sesli okur.

Konuşma tanıma internetsiz olarak robotun üzerinde yapılır. İnternet yalnızca hava durumu ve araştırma modu için gerekir. Robotun üzerinde dil modeli (LLM) çalışmaz. Jetson açılınca robot kendiliğinden başlar.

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
| 1 | Robotun kullanıcı komutuyla aktif hale gelmesi | Mikrofon sürekli açık; robot uykudayken yalnızca **"Hey Bimo"** ifadesini dinler (Vosk, gramer modu). Jetson açılınca program kendiliğinden başlar | ✅ |
| 2 | Mutlu, üzgün, şaşkın, uykulu, normal yüz ifadeleri | 2.8" TFT ekranda beş ifade + göz kırpma (ek olarak **sinirli** ve araştırma moduna özel üç **gözlüklü** ifade) | ✅ |
| 3 | Sesli komut alma, uygun yüzle tepki ve görevi yapma | Vosk ile konuşma → yazı; kural tabanlı komut tanıma; her komutun bir görevi ve yüzü var. Tanımlı olmayan sorular için araştırma modu | ✅ |
| 4 | Selamlama, onay, uyarıda Türkçe sesli yanıt | espeak-ng ile Türkçe seslendirme | ✅ |
| 5 | Ekranda saat, hava, çalışma/mola süreleri; süre sonunda bildirim | Üst çubukta saat + hava, alt çubukta sayaç + ilerleme çubuğu; süre dolunca bip + sesli bildirim | ✅ |
| 6 | Yüz ifadesinin ve sesli yanıtın otomatik seçilmesi | `tepkiler.py`: her olay için yüz + cümle tablosu; robot bu tablodan otomatik seçer | ✅ |

![Yüz ifadeleri](onizleme/tum_yuzler.png)

_(Önizleme resmi `python3 yuz_onizleme.py` komutuyla `onizleme/` klasörüne üretilir. Alt satır: araştırma modu yüzleri.)_

---

## 2. Donanım

| Parça | Model / özellik | Not |
|---|---|---|
| İşlem birimi | **NVIDIA Jetson Nano 2GB Developer Kit** | JetPack 4.6.1 (Ubuntu 18.04, Python 3.6) |
| Güç | USB-C adaptör **5V ⎓ 3A** | Telefon adaptörü kullanılıyor; etikette 5V 3A yazmalı. Bilgisayarın USB portu yetmez |
| Depolama | microSD **32GB** | |
| İnternet | USB Wi-Fi adaptörü | 2GB modelde dahili Wi-Fi yok; sürücü kurmadan çalıştı (`wlan0`) |
| Ses kartı | USB ses kartı ("USB PnP Sound Device") | Jetson 2GB'de dahili ses çıkışı/girişi yok |
| Mikrofon | 3.5 mm PC mikrofonu | Fişi **3 bantlı (TRS)** olmalı |
| Amfi | **PAM8403** modülü (ses ayar düğmeli) | 5V, köprü (BTL) çıkışlı |
| Hoparlör | 4Ω 3W | Metal tırnaklı |
| Ekran | **2.8" TFT SPI 240x320, ILI9341** (kırmızı kart, V1.2, dokunmatikli) | Dokunmatik ve SD yuvası kullanılmıyor |
| Kablolar | Dişi-dişi, erkek-dişi, erkek-erkek jumper; krokodil kablolar; 3.5 mm erkek-erkek aux kablo | |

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
- Amfinin güç kabloları (pin 4 ve 9) ekranınkilerin (pin 2 ve 6) yanında; amfi takılıp çıkarılırken ekran kabloları yerinden oynayabilir.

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
| Amfi gücü | Jetson pin **4** (5V), pin **9** (GND) | Amfi **Power +**, **Power −** |
| Hoparlör | Amfi **L+**, **L−** | Hoparlörün + ve − tırnağı |

⚠️ **Uyarılar**
- PAM8403'ün çıkışı köprü tipidir: **L− toprak (GND) değildir.** Hoparlörün iki ucu yalnızca L+ ve L−'ye gider.
- Amfi girişi etiketleri kartta **L, G, B** yazıyor; **B = R** (sağ kanal) baskısıdır, kullanılmıyor.
- Aux kablo ses kartının **mikrofon** girişine takılırsa ses gelmez, yalnızca cızırtı olur.
- **Jetson pinlerine asla krokodil kablo takmayın** (komşu pine değip kartı bozabilir).

---

## 4. Sıfırdan kurulum

### 4.1 İşletim sistemi (bilgisayarda)

1. NVIDIA Jetson Download Center'dan **Jetson Nano 2GB Developer Kit SD Card Image** (`jetson-nano-2gb-jp461-sd-card-image.zip`) indirilir. **4GB modelin imajı 2GB'de çalışmaz.**
2. SD kart **SD Card Formatter** ile biçimlendirilir, **balenaEtcher** ile imaj yazılır. Windows "biçimlendir" derse **İptal**.
3. Jetson'a SD kart, HDMI monitör, klavye, fare takılır; **monitör açıkken** güç en son verilir.
4. Kurulum sihirbazı: Türkçe klavye, kullanıcı adı (Türkçe karakter ve boşluk yok), APP Partition Size varsayılan (en büyük), **Create SWAP File** seçili.
5. Kontrol: `free -h` → Swap satırı 0'dan büyük olmalı.

### 4.2 Wi-Fi (açılışta oturum açmadan bağlanacak şekilde)

```bash
nmcli device                          # wlan0 görünmeli
nmcli device wifi list
sudo nmcli --ask device wifi connect "AĞ_ADI"
ping -c 3 google.com
```
Robot oturum açılmadan başladığı için bağlantı **sisteme ait** olmalı:
```bash
nmcli -f connection.autoconnect,connection.permissions,802-11-wireless-security.psk-flags connection show "AĞ_ADI"
# olması gereken: autoconnect yes, permissions -- (boş), psk-flags 0
sudo nmcli connection modify "AĞ_ADI" connection.autoconnect yes connection.permissions "" 802-11-wireless-security.psk-flags 0
sudo nmcli connection modify "AĞ_ADI" wifi-sec.psk "WIFI_ŞİFRESİ"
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
⚠️ Depo eklenmişken `sudo apt upgrade` çalıştırılmamalı.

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

### 4.7 Araştırma modu (Google Gemini API)

1. **aistudio.google.com** adresine **kişisel** Google hesabıyla girilir (okul hesaplarında kapalı olabilir) → **Get API key / Create API key**.
2. Anahtar robota kaydedilir (koda yazılmaz, zip'e girmez, güncellemelerde silinmez):
   ```bash
   nano ~/ws_robot/api_anahtari.txt        # yalnızca anahtar, tek satır
   chmod 600 ~/ws_robot/api_anahtari.txt
   ```
3. Test:
   ```bash
   cd ~/ws_robot && python3 arastirma_test.py
   ```
   `>>> Araştırma servisi çalışıyor.` yazmalı. `HATA (istek)` → model adı geçersiz (`config.py` → `ARASTIRMA_MODEL`, ör. `"gemini-2.5-flash"`); `HATA (yetki)` → anahtar yanlış.

Gemini API'nin ücretsiz katmanı kullanılıyor. **Ücretsiz katmanda gönderilen içerik Google tarafından ürün geliştirme için kullanılabilir**; robota kişisel bilgi sorulmamalı. Anahtar sızarsa AI Studio'dan silinip yenisi oluşturulur.

### 4.8 Açılışta otomatik başlatma

```bash
cd ~/ws_robot
bash servis_kur.sh
sudo systemctl start bimo
```
Robot `bimo` adlı bir systemd servisi olarak **root** yetkisiyle çalışır; açılışta şifre ya da oturum açma gerekmez. Program hata ile kapanırsa 5 saniye sonra yeniden başlatılır. Kaldırmak için: `bash servis_kaldir.sh`.

### 4.9 Güç modu

`config.py` → `GUC_MODU`. Program her başladığında bu modu ayarlar:
- **`"5W"` (şu an kullanılan):** 2 çekirdek, daha az akım. Aşırı akım uyarıları ve ekranın beyazlaması yüzünden seçildi.
- `"MAXN"`: 4 çekirdek, tam hız. Konuşma tanıma geride kalırsa ("overrun") denenebilir; denerken `dmesg | grep -c "OC ALARM"` ve ekran izlenmeli.
- `None`: dokunma.

Amfinin ses düğmesi yarının altında tutuluyor.

---

## 5. Çalıştırma

Robot Jetson açılınca kendiliğinden başlar (servis). Servis komutları:

| İşlem | Komut |
|---|---|
| Durdur | `sudo systemctl stop bimo` |
| Başlat / yeniden başlat | `sudo systemctl start bimo` / `sudo systemctl restart bimo` |
| Durum | `systemctl status bimo` |
| Çıktıyı izle | `journalctl -u bimo -f` (bu açılıştan beri: `journalctl -u bimo -b`) |

Elle çalıştırmak için **önce servis durdurulmalı** (iki program aynı anda mikrofonu ve ekranı kullanamaz):
```bash
sudo systemctl stop bimo
cd ~/ws_robot
sudo python3 main.py              # sesli mod
sudo python3 main.py --klavye     # komutları klavyeden yaz (mikrofon/Vosk kullanmaz)
```
Bilgisayarda donanımsız deneme: `python3 main.py --klavye --ekransiz --sessiz`. Kapatmak: **Ctrl + C**.

### Yardımcı araçlar

| Komut | Ne yapar |
|---|---|
| `python3 arastirma_test.py ["soru"]` | Araştırma servisine bağlantıyı dener |
| `python3 dinle_test.py bimo robot` | Kelimeler Vosk sözlüğünde var mı? |
| `python3 dinle_test.py` | 20 saniye dinler, Vosk'un ne duyduğunu yazar |
| `sudo python3 ekran_tanilama.py [--hiz 4000000] [--ses]` | Yalnızca ekranı test eder: yön/renk deseni + sayaç; `--ses` ile aynı anda hoparlörü zorlar; aşırı akım uyarılarını sayar |
| `sudo python3 ~/ekran_test.py` | İlk günkü en basit renk testi (koddan bağımsız) |
| `python3 yuz_onizleme.py` / `sudo python3 yuz_onizleme.py --ekran` | Yüzleri PNG'ye kaydeder / ekranda sırayla gösterir |
| `dmesg \| grep -c "OC ALARM"` | Aşırı akım uyarısı sayısı |

### Kodu güncelleme

```bash
sudo systemctl stop bimo
rm ~/İndirilenler/robot.zip            # YENİSİNİ İNDİRMEDEN ÖNCE (yoksa "robot (1).zip" olur)
# tarayıcıdan yeni robot.zip indirilir
YENI=$(ls -t ~/İndirilenler/robot*.zip | head -1)
rm -rf /tmp/robot_yeni && unzip -q "$YENI" -d /tmp/robot_yeni
cp -r /tmp/robot_yeni/robot/. ~/ws_robot/      # modeller/ ve api_anahtari.txt'ye dokunmaz
sudo systemctl start bimo
```
Not: `config.py` da üzerine yazılır; elle yapılan ayarlar varsa tekrar yapılmalı.

---

## 6. Komutlar

### Uyandırma

| Durum | Söylenen | Robot |
|---|---|---|
| Uykudayken | **"Hey Bimo"** (ya da "merhaba robot", "hey robot") | "Efendim?" / "Seni dinliyorum." / "Buyur?" |
| Uyanıkken | Tekrar "Hey Bimo" | Yine "Efendim?" der, dinleme süresi yenilenir |

Son komuttan 15 saniye sonra (araştırma modunda 60 saniye) robot kendiliğinden uykuya döner.

### Robot konuşurken kesme

Robot konuşurken **"konuşmayı durdur"** denirse hemen susar ve ekranda "Tamam, dinliyorum." yazar. Robot o sırada kendi cümlesinde de aynı ifadeyi söylüyorsa bu kendi yankısı sayılıp yok sayılır.

### Normal mod komutları

| Komut | Örnek | Robot | Yüz |
|---|---|---|---|
| Saat | "saat kaç" | "Saat 20 36." | normal |
| Tarih | "bugün günlerden ne" | "Bugün 27 Kasım Cuma." | normal |
| Hava | "hava nasıl", "dışarısı soğuk mu" | "İstanbul için hava 14 derece, kapalı." | normal |
| Çalışma başlat | "25 dakika çalışma başlat", "derse başlıyorum" | "Tamam, 25 dakikalık çalışma başladı. Kolay gelsin!" (süre yoksa 25 dk) | mutlu |
| Mola | "on dakika mola", "molaya geç", "dinlenmek istiyorum", "ara ver" | Mola başlar (süre yoksa 5 dk). Çalışma sürüyorsa çalışma **duraklatılır** | mutlu |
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
| Sinirlenme | "sen hiçbir şey anlamıyorsun", "aptal" | "Hey! Ben elimden geleni yapıyorum!" | sinirli |
| **Araştırma modu** | "**araştırma moduna geç**", "kara delikleri araştır" | Araştırma moduna geçer (sorulu cümlede soruyu hemen sorar) | araştırmacı |
| Uyku | "uyu", "uyku moduna geç", "kapat", "sus" | "Tamam, uyku moduna geçiyorum…" | uykulu |
| Diğer | — | "Anlayamadım" / "Bunu bilmiyorum. Araştırmamı istersen araştırma moduna geç de." | şaşkın |

**Süreler** rakamla ya da yazıyla söylenebilir: "yirmi beş dakika", "bi dakika", "yarım saat", "bir buçuk saat".

### Araştırma modu

| Ne zaman | Robot | Yüz |
|---|---|---|
| Moda girince | "Araştırma moduna geçtim. Sorunu sorabilirsin." Üst çubukta mor **"Araştırma"** yazar | araştırmacı (gözlüklü, bir kaşı kalkık) |
| Soru sorulunca | "Hemen bakıyorum." → soru Gemini'ye gönderilir | düşünüyor (gözler yukarıda, "…" noktaları) |
| Cevap gelince | Cevabı sesli okur, altyazı konuşmayla birlikte kayar | anlatıyor (ağız açılıp kapanır) |
| Devam sorusu | Son 3 soru-cevap hatırlanır ("Peki ya ikinci kim?") | |
| Beklerken iptal | "**vazgeç**", "iptal" ya da "konuşmayı durdur" → "Tamam, vazgeçtim." | |
| Moddan çıkış | "**normal moda dön**", "araştırmadan çık", "moddan çık", "araştırmayı bitir", tek başına "çık" | normal |
| Uyku | "uyu", "uyku moduna geç", "kapat" (araştırma modunda "sus" uyutmaz) | uykulu |

- Bu modda söylenen her cümle (çıkış ve uyku komutları hariç) soru olarak gider. Normal mod komutları (saat, sayaç…) bu modda çalışmaz.
- Soru içinde kısa duraklamalar Vosk'un cümleyi bölmesine yol açar; **1,5 saniye** içinde gelen devam parçaları aynı soruya eklenir.
- Çıkış komutları yalnızca kısa cümlelerde geçerlidir: "dur, yeter, kes gibi kelimelerin geçtiği bir cümle söyle" gibi sorular moddan çıkarmaz.
- Hata durumlarında (internet yok, anahtar geçersiz, kullanım sınırı, yanlış model) robot bunu Türkçe söyler.

### Otomatik bildirimler

| Olay | Robot | Yüz |
|---|---|---|
| Açılış | "Merhaba, ben Bimo. Hazırım." | mutlu |
| Çalışma süresi doldu | bip + "Çalışma süren doldu! 5 dakikalık mola başladı." | şaşkın |
| Mola doldu (bekleyen çalışma varsa) | bip + "Mola bitti! Çalışmaya kaldığın yerden devam ediyoruz…" | mutlu |
| Mola doldu | bip + "Mola bitti, çalışmaya dönme zamanı." | üzgün |
| Hatırlatma | bip + "Hatırlatma! su içmeyi" | şaşkın |

### Ortam konuşması filtresi (normal mod)

Uyandıktan sonraki **ilk** cümle anlaşılamazsa robot "Anlayamadım" der. Sonraki cümlelerden hiçbir komuta uymayanlar, 8 kelimeden uzun olanlar ve "… dedim", "demedim" gibi aktarma cümleleri **yok sayılır** (`[YOK SAYILDI]`).

Ayrıntılı komut kuralları `komutlar.py` içindedir.

### Ekran düzeni

```
┌──────────────────────────────────────┐
│ 20:36  ● Dinliyorum / ● Araştırma ☁14°│  ← saat, mod, hava
├──────────────────────────────────────┤
│                                      │
│              ( yüz )                 │  ← 6 ifade + 3 araştırma yüzü, göz kırpma
│                                      │
├──────────────────────────────────────┤
│ altyazı (kayan) / Çalışma 24:13 / tarih│ ← robotun cümlesi, sayaç ya da tarih
└──────────────────────────────────────┘
```

---

## 7. Yazılım yapısı

```
 Dinleyici (mikrofon, Vosk) ─┐   (robot konuşurken: "konuşmayı durdur" → Seslendirici.kes())
 Sayaçlar (süre doldu)       ├──► olay kuyruğu ──► Robot (main.py, karar verir)
 Klavye (test modu)          ┘                         │
                                                       ├──► komutlar.py   (cümle → niyet)
                                                       ├──► tepkiler.py   (olay → yüz + cümle)
                                                       ├──► arastirma.py  (soru → Gemini API → cevap)
                                                       ├──► Arayüz → Ekran (yüz, saat, hava, sayaç, kayan altyazı)
                                                       └──► Seslendirici (espeak-ng → hoparlör, kesilebilir)
```

| Dosya | Görevi | İster |
|---|---|---|
| `main.py` | Ana program; olayları alır, karar verir; uyku/uyanıklık, normal/araştırma modu, güç modu | hepsi |
| `config.py` | **Bütün ayarlar** | — |
| `dinleyici.py` | Sürekli dinleme, uyandırma, konuşmayı yazıya çevirme, konuşurken kesme sözü dinleme (Vosk) | 1, 3 |
| `komutlar.py` | Cümleden komutu (niyeti) bulur; Türkçe sayıları okur; araştırma modu çıkış ve iptal kuralları | 3 |
| `tepkiler.py` | **Olay → yüz ifadesi + Türkçe cümle tablosu** | 4, 6 |
| `arastirma.py` | Araştırma modu istemcisi (OpenAI uyumlu API; konuşma geçmişi; cevabı sesli okumaya uygun hale getirir) | 3 |
| `ses.py` | Türkçe seslendirme (espeak-ng), bildirim sesi, konuşmayı kesme, yankı kontrolü | 4, 5 |
| `yuzler.py` | Yüz ifadeleri, hava simgeleri, ekran çubukları, kayan altyazı | 2, 5 |
| `arayuz.py` | Ekranı ayrı thread'de günceller; göz kırpma, animasyonlar; ekranın kendini toparlaması | 2 |
| `ekran.py` | ILI9341 SPI ekran sürücüsü (kendi yazdığımız) | 2 |
| `hava.py` | Hava durumu (Open-Meteo, API anahtarı gerekmez) | 5 |
| `sayac.py` | Çalışma/mola sayacı, duraklatma/devam, hatırlatıcılar | 5 |
| `yardimci.py` | Türkçe tarih, süre metinleri | — |
| `arastirma_test.py`, `dinle_test.py`, `ekran_tanilama.py`, `yuz_onizleme.py` | Test araçları | — |
| `kurulum.sh` | Paket ve model kurulumu | — |
| `servis_kur.sh`, `servis_kaldir.sh` | Açılışta otomatik başlatma servisini kurar / kaldırır | 1 |

### Tasarım kararları

- **Komut tanıma kural tabanlı.** Robotta denenen yerel dil modeli (Qwen2.5-0.5B) Türkçede zayıftı; saat/hava/sayaç gibi işler zaten kodla yapılmalı. Kurallar hızlı, güvenilir ve Türkçede sorunsuz.
- **Robotta dil modeli yok; araştırma modu internetten.** Ekip GitHub Copilot API'sini düşündü; ancak GitHub'ın resmi model API'si (GitHub Models) 30 Temmuz 2026'da kapatılmış, Copilot'u API gibi kullanan araçlar ise resmi olmayan proxy'ler (hesap kısıtlaması riski, Ubuntu 18.04'te çalıştırma güçlüğü). Bunun yerine **Google Gemini API'nin ücretsiz katmanı** seçildi. Kod OpenAI uyumlu her servisle çalışır; servis değiştirmek `config.py`'deki adres + model değişikliğidir.
- **Uyandırma için Vosk gramer modu.** Uykudayken Vosk'a yalnızca uyandırma ifadeleri verilir. **"Bimo" sözlükte yok**; Vosk "Hey Bimo"yu "hey bi mu" diye yazdığı için uyandırma ifadesi bu yazılışla tanımlı.
- **Konuşurken kesme ("barge-in").** Robot konuşurken Vosk'a yalnızca kesme ifadesi verilir. Kısa kelimeler ("sus", "dur") başka seslere benzetildiği için tek, uzun ve nadir bir ifade seçildi: **"konuşmayı durdur"**. Ara sonuçta 3 kez üst üste görülmesi gerekir; robotun kendi cümlesinde de geçiyorsa yankı sayılır.
- **"Durdur" geri alınabilir.** Vosk "duraklat"ı bazen "durdur" diye duyduğu için "durdur" çalışmayı silmez, duraklatır; tamamen kapatmak için "bitir/iptal".
- **Mikrofon `arecord` ile okunur** (ek ses kütüphanesi gerekmez), 2 saniyelik tamponla.
- **Ekran:** Kendi küçük sürücümüz (spidev + Jetson.GPIO + PIL + numpy), Pillow 5.1 ile uyumlu çizim; yalnızca değişen bölge gönderilir. Yön ve renk ayarı her karede yeniden gönderilir; ayarlar 10 saniyede bir tazelenir; **açılış bitince ve sistem kayıtlarında yeni bir aşırı akım uyarısı görülünce ekran donanımsal olarak sıfırlanır**.
- **Ses kartı adıyla seçilir** (`plughw:CARD=Device,DEV=0`), çünkü kart numarası değişebilir.
- **Servis root olarak çalışır**: SPI, GPIO ve güç modu için yetki gerekir; açılışta şifre sorulmaz.
- Kod **Python 3.6 ve Pillow 5.1** ile uyumludur.

---

## 8. Ayarlar (`config.py`)

| Ayar | Değer | Açıklama |
|---|---|---|
| `ROBOT_ADI` | `"Bimo"` | Robotun kendini tanıtırken kullandığı ad |
| `UYANDIRMA_IFADELERI` | `["hey bi mu", "merhaba bi mu", "merhaba robot", "hey robot"]` | Uyandırma ifadeleri (Vosk yazılışıyla) |
| `AKTIF_KALMA_SURESI` | `15` | Normal modda son komuttan sonra uyanık kalma (sn) |
| `KESME_IFADELERI` | `["konuşmayı durdur"]` | Robot konuşurken onu susturan ifade |
| `ARKA_PLAN_KELIME_SINIRI` | `8` | Bundan uzun cümleler ortam konuşması sayılır |
| `SES_KARTI` | `"plughw:CARD=Device,DEV=0"` | USB ses kartı |
| `ESPEAK_SES`, `ESPEAK_HIZ`, `ESPEAK_PERDE` | `"tr"`, `150`, `60` | Robotun sesi |
| `EKRAN_SPI_HIZ` | `8000000` | 8 MHz (16 MHz de çalışıyor) |
| `EKRAN_TAZELEME_SN` | `10` | Ekran ayarlarının yeniden gönderilme aralığı |
| `EKRAN_YON` | `0x28` | Renkler ters → `0x20`, görüntü ters → `0xE8` |
| `GUC_MODU` | `"5W"` | `"5W"`, `"MAXN"` ya da `None` |
| `SEHIR_ADI`, `ENLEM`, `BOYLAM` | İstanbul, 41.0082, 28.9784 | Hava durumu konumu |
| `VARSAYILAN_CALISMA_DK`, `VARSAYILAN_MOLA_DK` | `25`, `5` | Süre söylenmezse |
| `CALISMADAN_SONRA_OTOMATIK_MOLA` | `True` | Çalışma bitince mola otomatik başlasın |
| `ARASTIRMA_API_ADRESI` | Gemini OpenAI uyumlu adresi | Araştırma servisi |
| `ARASTIRMA_MODEL` | `"gemini-3.5-flash-lite"` | Model (hata verirse ör. `"gemini-2.5-flash"`) |
| `ARASTIRMA_EK_PARAMETRELER` | `{"reasoning_effort": "low"}` | Gemini'nin "düşünme" süresini kısaltır |
| `ARASTIRMA_ANAHTAR_DOSYASI` | `api_anahtari.txt` | API anahtarı dosyası |
| `ARASTIRMA_MAKS_TOKEN` | `1024` | Cevap sınırı (kısalığı sistem mesajı sağlar) |
| `ARASTIRMA_AKTIF_KALMA_SURESI` | `60` | Araştırma modunda soru bekleme süresi (sn) |
| `ARASTIRMA_BIRLESTIRME_SN` | `1.5` | Bölünen soru parçalarını birleştirme süresi |
| `ARASTIRMA_GECMIS_UZUNLUGU` | `6` | Hatırlanan mesaj sayısı (3 soru + 3 cevap) |
| `ARASTIRMA_SISTEM_MESAJI` | — | Türkçe, kısa (3-4 cümle), sesli okumaya uygun cevap talimatı |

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
| `libvosk.so: undefined symbol ..._cxx11...ostringstream` | Vosk paketi Ubuntu 18.04'ün libstdc++'ından yeni bir sürüm istiyor | `libstdc++6` toolchain deposundan güncellendi (bkz. 4.5) |
| "bimo" sözlükte yok | Uydurma isim | `dinle_test.py` ile Vosk'un yazılışı bulundu: "hey bi mu" |
| Ekran zaman zaman bembeyaz / soluk, çizgili, ayna gibi ters, renkler sarı | **Güç** (`dmesg`'de `soctherm: OC ALARM`; amfi + Jetson aynı 5V 3A adaptörde, özellikle açılışta) ve **gevşek jumper teması** (ekran elle tutulup oynatılınca bozuluyordu) | 5W modu, amfi sesi kısıldı, SPI 8 MHz; ayarların her karede gönderilmesi, açılışta ve aşırı akımda donanımsal sıfırlama; ekranı sabitleme; `ekran_tanilama.py` ile test |
| `overrun!!!` mesajları (ses kaybı) | 5W modunda konuşma tanıma anlık geride kalıyor | arecord'a 2 sn tampon (`-B 2000000`) |
| Robot ortamdaki konuşmaları komut sandı | Uyanık kalınan sürede her şey dinleniyor | Ortam konuşması filtresi, uyanık kalma 15 sn |
| "Duraklat" deyince çalışma silindi | Vosk "duraklat"ı "durdur" diye duydu | "Durdur" artık duraklatıyor, "bitir" siliyor |
| Uyanıkken "Hey Bimo" deyince cevap yok | Yankı sanılıp yok sayılıyordu; serbest tanımada "hey amigo" gibi yazılıyor | Uyanıkken uyandırma ifadesi ya da "hey + tek kelime" → "Efendim?" |
| GitHub Copilot API'si kullanılamadı | GitHub Models 30 Temmuz 2026'da kapatıldı; Copilot proxy'leri resmi değil ve Node.js 20+ istiyor | Google Gemini API (ücretsiz katman) |
| Araştırma modunda "dur, yeter, kes… geçen bir cümle söyle" deyince robot moddan çıktı | "yeter" her cümlede çıkış sayılıyordu; Vosk soruyu duraklamada bölüp ilk parçayı ayrı gönderdi | Çıkış yalnızca kısa, açık komutlarla; 1,5 sn içinde gelen parçalar birleştiriliyor |
| Robot konuşurken kendiliğinden susuyordu | Kesme sözleri ("sus", "dur", "kes") kısa olduğu için başka sesler bunlara benzetiliyordu | Tek, uzun kesme ifadesi: "konuşmayı durdur"; daha temkinli algılama |
| Wi-Fi oturum açılmadan bağlanmayabilir | Bağlantı kullanıcıya ait ya da şifre anahtarlıkta olabilir | `connection.permissions ""`, `psk-flags 0` (bkz. 4.2) — açılış testinde Wi-Fi bağlandı |
| Ctrl+C'de `arecord: read error` | arecord Ctrl+C'yi kendisi yakalıyordu | Ses programları ayrı oturumda başlatılıyor |
| Güncelleme sonrası eski kod açıldı | İndirilenler'de birden fazla zip / klasör karışıklığı | Sabit çalışma klasörü `~/ws_robot`; eski zip yenisi indirilmeden önce silinir |

**Genel ipucu:** Anlamsız bir hata çıkarsa önce komutun başına `LC_ALL=C` ekleyip deneyin.

---

## 10. Bilinen kısıtlar ve sıradaki adımlar

- [x] Amfi bağlantılarını kalıcı hale getirmek (amfiye pin header lehimlendi, 30 Kasım)
- [x] Kutulama (robot kutuya yerleştirildi, proje tamamlandı — Aralık 2026)
- [ ] **Fan** (kapalı kutuda önerilir)
- [ ] Güç: sorun tekrar ederse amfiyi ayrı 5V kaynaktan beslemek ya da amfi girişine kondansatör eklemek (sonra MAXN denenebilir)
- [ ] Masaüstü arayüzünü kapatıp bellek kazanmak (`sudo systemctl set-default multi-user.target`)
- [ ] Daha doğal Türkçe ses (Piper; Ubuntu 18.04 uyumu kontrol edilmeli)
- [ ] Sesli komutla ses seviyesi ayarı
- [ ] Eski `~/robot` klasörünün silinmesi

Kısıtlar:
- espeak-ng sesi robotik.
- Küçük Türkçe Vosk modeli serbest cümlelerde kelimeleri karıştırabiliyor (araştırma sorularında belirgin); komutlarda kurallar bunlara göre genişletildi. Sorular net ve mikrofona yakın söylenmeli.
- Araştırma modu internet ve Gemini ücretsiz katmanının sınırlarına bağlı; ücretsiz katmanda içerik Google tarafından kullanılabilir.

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
| v0.4.1 | "Durdur" = duraklat, "bitir" = kapat; mola eş anlamlıları; aktarma cümlelerinin yok sayılması |
| v0.4.2 | Uyanıkken tekrar "Hey Bimo" denince cevap; selamlama eklemeleri; Ctrl+C düzeltmesi |
| v0.5 | **Araştırma modu** (uzaktaki dil modeli, OpenAI uyumlu API); robottaki yerel dil modeli kaldırıldı |
| v0.5.1 | Google Gemini ayarları, `arastirma_test.py` |
| v0.5.2 | Ekranın kendini toparlaması: ayarlar her karede, açılışta ve aşırı akımda donanımsal sıfırlama; `ekran_tanilama.py` |
| v0.6 | Konuşurken kesme, beklerken iptal, **kayan altyazı**, araştırma modu **gözlüklü yüzleri** |
| v0.6.1 | Araştırma modunda çıkış kuralları sıkılaştırıldı, bölünen soru parçalarının birleştirilmesi |
| v0.6.2 | Kesme ifadesi tek: **"konuşmayı durdur"** |
| v0.7 | **Açılışta otomatik başlatma** (systemd servisi `bimo`) |
| v0.7.1 | Güç modunun `config.py`'den seçilmesi (`GUC_MODU`) |
