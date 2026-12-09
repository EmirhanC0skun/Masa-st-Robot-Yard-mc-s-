#!/bin/bash
# Bimo'nun açılışta otomatik başlamasını kapatır ve servisi siler.
# Kullanım:  bash servis_kaldir.sh
sudo systemctl stop bimo 2>/dev/null
sudo systemctl disable bimo 2>/dev/null
sudo rm -f /etc/systemd/system/bimo.service
sudo systemctl daemon-reload
echo "Bimo servisi kaldırıldı. Robot artık açılışta otomatik başlamayacak."
echo "Elle çalıştırmak için:  cd $(cd "$(dirname "$0")" && pwd) && sudo python3 main.py"
