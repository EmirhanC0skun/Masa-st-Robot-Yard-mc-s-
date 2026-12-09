#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Vosk test aracı.

Kelimeler sözlükte var mı?
    python3 dinle_test.py bimo hey robot

Mikrofonu 20 saniye dinleyip Vosk'un ne duyduğunu yazar
(ör. "Bimo" dediğinizde Vosk bunu nasıl yazıyor?):
    python3 dinle_test.py
"""
import json
import subprocess
import sys
import time

import config
from yardimci import tr_kucuk

import vosk
from vosk import Model, KaldiRecognizer, SetLogLevel

SetLogLevel(-1)
model = Model(config.VOSK_MODEL_YOLU)

if len(sys.argv) > 1:
    for kelime in sys.argv[1:]:
        kelime = tr_kucuk(kelime)
        var = vosk._c.vosk_model_find_word(model._handle, kelime.encode("utf-8")) >= 0
        print("{:15s} {}".format(kelime, "VAR" if var else "YOK"))
    sys.exit(0)

tanima = KaldiRecognizer(model, config.ORNEKLEME_HIZI)
surec = subprocess.Popen(["arecord", "-q", "-D", config.SES_KARTI, "-f", "S16_LE",
                          "-r", str(config.ORNEKLEME_HIZI), "-c", "1", "-t", "raw"],
                         stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
print("20 saniye dinliyorum, konuşun... (Ctrl+C ile erken bitirebilirsiniz)")
bitis = time.time() + 20
try:
    while time.time() < bitis:
        veri = surec.stdout.read(4000)
        if not veri:
            break
        if tanima.AcceptWaveform(veri):
            metin = json.loads(tanima.Result()).get("text", "")
            if metin:
                print("DUYULAN:", metin)
    metin = json.loads(tanima.FinalResult()).get("text", "")
    if metin:
        print("DUYULAN:", metin)
except KeyboardInterrupt:
    pass
finally:
    surec.terminate()
print("Bitti.")
