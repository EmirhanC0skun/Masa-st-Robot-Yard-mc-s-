#!/bin/bash
# Bimo'yu Jetson açılınca otomatik başlatan systemd servisini kurar.
# Kullanım:  bash servis_kur.sh
set -e
KLASOR="$(cd "$(dirname "$0")" && pwd)"

echo "Servis kuruluyor: $KLASOR/main.py"
sudo tee /etc/systemd/system/bimo.service > /dev/null <<EOF
[Unit]
Description=Bimo masaustu yardimci robot
After=network-online.target sound.target
Wants=network-online.target

[Service]
Type=simple
WorkingDirectory=$KLASOR
# USB ses kartı ve ekranın hazır olması için kısa bekleme
ExecStartPre=/bin/sleep 5
ExecStart=/usr/bin/python3 -u $KLASOR/main.py --servis
Restart=on-failure
RestartSec=5
Environment=PYTHONIOENCODING=utf-8
Environment=LANG=C.UTF-8

[Install]
WantedBy=multi-user.target
EOF

sudo systemctl daemon-reload
sudo systemctl enable bimo.service
echo
echo "Kuruldu. Jetson bir sonraki açılışta Bimo'yu otomatik başlatacak."
echo "Şimdi başlatmak için:   sudo systemctl start bimo"
echo "Durumu görmek için:     systemctl status bimo"
echo "Çıktıyı izlemek için:   journalctl -u bimo -f"
echo "Durdurmak için:         sudo systemctl stop bimo"
echo "Otomatik açılışı kapatmak için:  bash servis_kaldir.sh"
