#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Araştırma servisi bağlantı testi (mikrofon, ekran, hoparlör gerekmez).
    python3 arastirma_test.py
    python3 arastirma_test.py "Ay'a ilk kim gitti?"
"""
import os
import sys

import config
from arastirma import Arastirmaci

print("Adres :", config.ARASTIRMA_API_ADRESI)
print("Model :", config.ARASTIRMA_MODEL)
dosya = config.ARASTIRMA_ANAHTAR_DOSYASI
if os.path.exists(dosya):
    with open(dosya, encoding="utf-8") as f:
        anahtar = f.read().strip()
    print("Anahtar dosyası: var ({} karakter, {}...)".format(len(anahtar), anahtar[:4]))
else:
    print("Anahtar dosyası: YOK ->", dosya)

a = Arastirmaci(config.ARASTIRMA_API_ADRESI, config.ARASTIRMA_MODEL, dosya,
                config.ARASTIRMA_ANAHTAR_BASLIGI, config.ARASTIRMA_ZAMAN_ASIMI,
                config.ARASTIRMA_MAKS_TOKEN, config.ARASTIRMA_SISTEM_MESAJI,
                config.ARASTIRMA_GECMIS_UZUNLUGU,
                getattr(config, "ARASTIRMA_EK_PARAMETRELER", None))
soru = sys.argv[1] if len(sys.argv) > 1 else "Merhaba, kendini bir cümleyle tanıtır mısın?"
print("Soru  :", soru)
try:
    print("Cevap :", a.sor(soru))
    print(">>> Araştırma servisi çalışıyor.")
except Exception as hata:
    print(">>> HATA ({}): {}".format(getattr(hata, "tur", "?"), hata))
