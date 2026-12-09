#!/bin/bash
# Robot Masaüstü Yardımcısı - kurulum (Jetson Nano, JetPack 4.6)
# Kullanım:  bash kurulum.sh
set -e
cd "$(dirname "$0")"

echo "=== 1/4 Sistem paketleri ==="
sudo apt update
sudo apt install -y espeak-ng alsa-utils python3-pil python3-numpy python3-dev \
    libffi-dev unzip wget fonts-dejavu-core

echo "=== 2/4 pip güncelleniyor (Python 3.6'yı destekleyen son sürüm) ==="
sudo -H python3 -m pip install -U "pip<22"

echo "=== 3/4 Python paketleri (spidev, vosk) ==="
sudo -H python3 -m pip install spidev vosk

echo "=== 4/4 Vosk Türkçe modeli (~35 MB) ==="
mkdir -p modeller
if [ ! -d modeller/vosk-model-small-tr-0.3 ]; then
    wget -O /tmp/vosk-tr.zip https://alphacephei.com/vosk/models/vosk-model-small-tr-0.3.zip
    unzip -q /tmp/vosk-tr.zip -d modeller
    rm -f /tmp/vosk-tr.zip
else
    echo "Model zaten var."
fi

echo
echo "=== Kontrol ==="
python3 -c "import vosk; print('vosk tamam')" || echo "!!! vosk yüklenemedi, hata mesajını gönderin"
python3 -c "import spidev; print('spidev tamam')"
espeak-ng --version
echo
echo "Kurulum bitti. Önce klavye moduyla deneyin:  sudo python3 main.py --klavye"
