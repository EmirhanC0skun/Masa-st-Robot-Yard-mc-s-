# -*- coding: utf-8 -*-
"""
Yüz ifadeleri ve ekran düzeni (İster 2 ve 5).

Ekran 320x240, üç bölgeye ayrılır:
  ÜST BAR  (y 0-34)   : saat | dinliyor işareti | hava durumu
  YÜZ      (y 34-206) : mutlu, üzgün, şaşkın, uykulu, normal
  ALT BAR  (y 206-240): konuşma altyazısı / çalışma-mola sayacı / tarih

Sadece Pillow'un eski sürümlerinde (5.1) de bulunan çizim fonksiyonları
kullanılır: ellipse, rectangle, polygon, line, text.
"""
from PIL import Image, ImageDraw, ImageFont

W, H = 320, 240
UST_Y = 34
ALT_Y = 206

BOLGELER = {
    "ust": (0, 0, W, UST_Y),
    "yuz": (0, UST_Y, W, ALT_Y),
    "alt": (0, ALT_Y, W, H),
}

IFADELER = ["normal", "mutlu", "uzgun", "saskin", "uykulu", "sinirli"]
ARASTIRMA_IFADELERI = ["arastirma", "dusunuyor", "anlatiyor"]

# ---------------- renkler ----------------
SIYAH = (0, 0, 0)
BEYAZ = (255, 255, 255)
YUZ_RENGI = (120, 220, 255)      # gözler ve ağız (açık camgöbeği)
YANAK = (255, 110, 150)
GOZYASI = (70, 150, 255)
GRI = (130, 130, 130)
KOYU_GRI = (45, 45, 45)
YESIL = (90, 220, 110)
TURUNCU = (255, 170, 60)
SARI = (255, 205, 40)
MAVI = (80, 160, 255)
KIRMIZI = (255, 75, 60)
MOR = (190, 130, 255)

# ---------------- yüz geometrisi ----------------
CX = W // 2
GOZ_Y = 102
GOZ_ARALIK = 54          # merkezden göze uzaklık
GOZ_W, GOZ_H = 46, 58
SOL_GOZ = CX - GOZ_ARALIK
SAG_GOZ = CX + GOZ_ARALIK

# ---------------- yazı tipi ----------------
_FONT_YOLLARI = [
    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    "/usr/share/fonts/TTF/DejaVuSans.ttf",
    "/usr/share/fonts/dejavu/DejaVuSans.ttf",
]
_font_onbellek = {}


def font(boyut):
    if boyut not in _font_onbellek:
        f = None
        for yol in _FONT_YOLLARI:
            try:
                f = ImageFont.truetype(yol, boyut)
                break
            except (IOError, OSError):
                continue
        if f is None:
            f = ImageFont.load_default()   # Türkçe karakterleri göstermeyebilir
        _font_onbellek[boyut] = f
    return _font_onbellek[boyut]


def yazi_boyutu(d, metin, f):
    """Hem eski (textsize) hem yeni (textbbox) Pillow ile çalışır."""
    if hasattr(d, "textbbox"):
        b = d.textbbox((0, 0), metin, font=f)
        return b[2] - b[0], b[3] - b[1]
    return d.textsize(metin, font=f)


def _sigdir(d, metin, f, maks_genislik):
    """Metin sığmıyorsa sonunu '…' ile kısaltır."""
    if yazi_boyutu(d, metin, f)[0] <= maks_genislik:
        return metin
    while metin and yazi_boyutu(d, metin + "…", f)[0] > maks_genislik:
        metin = metin[:-1]
    return metin.rstrip() + "…"


# ---------------- çizim yardımcıları ----------------
def _kutu(x, y, w, h):
    return (x - w // 2, y - h // 2, x + w // 2, y + h // 2)


def _hilal(d, kutu, kalinlik, yon, renk=YUZ_RENGI, zemin=SIYAH):
    """
    Kalın yay çizer (Pillow 5.1'de arc'ın kalınlık parametresi yok).
    yon="alt": gülümseme şekli (‿), yon="ust": kemer şekli (⌒).
    """
    x0, y0, x1, y1 = kutu
    d.ellipse(kutu, fill=renk)
    if yon == "alt":
        d.ellipse((x0 - 1, y0 - kalinlik, x1 + 1, y1 - kalinlik), fill=zemin)
    else:
        d.ellipse((x0 - 1, y0 + kalinlik, x1 + 1, y1 + kalinlik), fill=zemin)


def _kapali_goz(d, x, y):
    d.rectangle((x - GOZ_W // 2, y - 3, x + GOZ_W // 2, y + 3), fill=YUZ_RENGI)


# ---------------- ifadeler ----------------
def _normal(d, kirp, adim):
    for x in (SOL_GOZ, SAG_GOZ):
        if kirp:
            _kapali_goz(d, x, GOZ_Y)
        else:
            d.ellipse(_kutu(x, GOZ_Y, GOZ_W, GOZ_H), fill=YUZ_RENGI)
    _hilal(d, (CX - 24, 150, CX + 24, 176), 6, "alt")


def _mutlu(d, kirp, adim):
    # ^ ^ şeklinde gülen gözler
    for x in (SOL_GOZ, SAG_GOZ):
        _hilal(d, _kutu(x, GOZ_Y + 4, 52, 46), 11, "ust")
    # yanaklar
    d.ellipse((SOL_GOZ - 40, 128, SOL_GOZ - 14, 142), fill=YANAK)
    d.ellipse((SAG_GOZ + 14, 128, SAG_GOZ + 40, 142), fill=YANAK)
    # kocaman gülümseme
    _hilal(d, (CX - 48, 132, CX + 48, 190), 13, "alt")


def _uzgun(d, kirp, adim):
    y = GOZ_Y + 6
    for x, sol in ((SOL_GOZ, True), (SAG_GOZ, False)):
        if kirp:
            _kapali_goz(d, x, y + 8)
            continue
        d.ellipse(_kutu(x, y, 44, 50), fill=YUZ_RENGI)
        # dışa doğru düşen göz kapağı
        if sol:
            kapak = [(x - 30, y - 34), (x + 30, y - 34), (x + 30, y - 26), (x - 30, y - 2)]
        else:
            kapak = [(x - 30, y - 34), (x + 30, y - 34), (x + 30, y - 2), (x - 30, y - 26)]
        d.polygon(kapak, fill=SIYAH)
    # gözyaşı
    gx, gy = SOL_GOZ - 18, y + 30
    d.polygon([(gx, gy - 10), (gx - 6, gy + 2), (gx + 6, gy + 2)], fill=GOZYASI)
    d.ellipse((gx - 6, gy - 4, gx + 6, gy + 8), fill=GOZYASI)
    # aşağı kıvrık ağız
    _hilal(d, (CX - 34, 160, CX + 34, 196), 8, "ust")


def _saskin(d, kirp, adim):
    y = GOZ_Y - 2
    for x in (SOL_GOZ, SAG_GOZ):
        # kalkık kaşlar
        _hilal(d, (x - 28, y - 60, x + 28, y - 36), 6, "ust")
        if kirp:
            _kapali_goz(d, x, y)
        else:
            d.ellipse(_kutu(x, y, 60, 60), fill=YUZ_RENGI)
            d.ellipse(_kutu(x, y, 18, 18), fill=SIYAH)   # göz bebeği
    # "O" şeklinde ağız
    d.ellipse((CX - 13, 150, CX + 13, 184), fill=YUZ_RENGI)
    d.ellipse((CX - 7, 157, CX + 7, 177), fill=SIYAH)


def _uykulu(d, kirp, adim):
    # kapalı gözler (‿)
    for x in (SOL_GOZ, SAG_GOZ):
        _hilal(d, _kutu(x, GOZ_Y + 6, 50, 30), 7, "alt")
    # küçük ağız
    d.ellipse((CX - 8, 160, CX + 8, 172), fill=YUZ_RENGI)
    # Z z z (her saniye bir tane daha)
    harfler = [(236, 70, 26), (262, 52, 20), (282, 38, 15)]
    for i in range(adim % 3 + 1):
        x, y, boyut = harfler[i]
        d.text((x, y), "Z", font=font(boyut), fill=GRI)


def _sinirli(d, kirp, adim):
    y = GOZ_Y + 4
    for x, sol in ((SOL_GOZ, True), (SAG_GOZ, False)):
        if kirp:
            d.rectangle((x - 22, y + 2, x + 22, y + 8), fill=KIRMIZI)
            continue
        d.ellipse(_kutu(x, y, 46, 50), fill=KIRMIZI)
        # içe doğru çatık göz kapağı (V şekli)
        if sol:
            kapak = [(x - 30, y - 32), (x + 30, y - 32), (x + 30, y + 2), (x - 30, y - 22)]
        else:
            kapak = [(x - 30, y - 32), (x + 30, y - 32), (x + 30, y - 22), (x - 30, y + 2)]
        d.polygon(kapak, fill=SIYAH)
        # çatık kaş
        if sol:
            d.line([(x - 26, y - 34), (x + 24, y - 18)], fill=KIRMIZI, width=7)
        else:
            d.line([(x - 24, y - 18), (x + 26, y - 34)], fill=KIRMIZI, width=7)
    # sıkılmış ağız (aşağı kıvrık, kalın)
    _hilal(d, (CX - 30, 162, CX + 30, 194), 9, "ust", renk=KIRMIZI)


# ---------------- araştırma modu yüzleri (gözlüklü) ----------------
GOZLUK_R = 32


def _gozluk(d):
    """Mor çerçeveli yuvarlak gözlük."""
    r = GOZLUK_R
    for x in (SOL_GOZ, SAG_GOZ):
        d.ellipse((x - r, GOZ_Y - r, x + r, GOZ_Y + r), fill=MOR)
        d.ellipse((x - r + 5, GOZ_Y - r + 5, x + r - 5, GOZ_Y + r - 5), fill=SIYAH)
    d.line([(SOL_GOZ + r - 2, GOZ_Y - 6), (SAG_GOZ - r + 2, GOZ_Y - 6)], fill=MOR, width=5)   # köprü
    d.line([(SOL_GOZ - r, GOZ_Y - 8), (SOL_GOZ - r - 20, GOZ_Y - 16)], fill=MOR, width=5)     # sap
    d.line([(SAG_GOZ + r, GOZ_Y - 8), (SAG_GOZ + r + 20, GOZ_Y - 16)], fill=MOR, width=5)


def _gozluk_gozleri(d, kirp, dx=0, dy=0, w=28, h=36):
    for x in (SOL_GOZ, SAG_GOZ):
        if kirp:
            d.rectangle((x - 14, GOZ_Y - 2, x + 14, GOZ_Y + 3), fill=YUZ_RENGI)
        else:
            d.ellipse(_kutu(x + dx, GOZ_Y + dy, w, h), fill=YUZ_RENGI)


def _arastirma(d, kirp, adim):
    """Araştırma modunun bekleme yüzü: gözlüklü, meraklı (bir kaş kalkık)."""
    _gozluk(d)
    _gozluk_gozleri(d, kirp)
    _hilal(d, (SAG_GOZ - 26, GOZ_Y - 62, SAG_GOZ + 26, GOZ_Y - 40), 6, "ust")    # kalkık kaş
    _hilal(d, (CX - 20, 152, CX + 20, 174), 6, "alt")                             # hafif gülümseme


def _dusunuyor(d, kirp, adim):
    """Cevap beklenirken: gözler yukarı-yana bakıyor, ağız yana kaymış, '...' baloncuğu."""
    _gozluk(d)
    _gozluk_gozleri(d, False, dx=7, dy=-9, w=22, h=26)
    d.rectangle((CX - 2, 166, CX + 26, 172), fill=YUZ_RENGI)                     # yana kaymış ağız
    for i in range(adim % 4):                                                     # düşünme noktaları
        x = 252 + i * 16
        d.ellipse((x - 5, 56 - 5, x + 5, 56 + 5), fill=MOR)


def _anlatiyor(d, kirp, adim):
    """Cevap okunurken: gözlüklü, ağız konuşuyormuş gibi açılıp kapanıyor."""
    _gozluk(d)
    _gozluk_gozleri(d, kirp)
    if adim % 2 == 0:
        d.ellipse((CX - 20, 150, CX + 20, 184), fill=YUZ_RENGI)
        d.ellipse((CX - 13, 157, CX + 13, 177), fill=SIYAH)
    else:
        _hilal(d, (CX - 26, 150, CX + 26, 178), 7, "alt")


_CIZICILER = {
    "normal": _normal,
    "mutlu": _mutlu,
    "uzgun": _uzgun,
    "saskin": _saskin,
    "uykulu": _uykulu,
    "sinirli": _sinirli,
    "arastirma": _arastirma,
    "dusunuyor": _dusunuyor,
    "anlatiyor": _anlatiyor,
}

# göz kırpma hangi ifadelerde olsun
KIRPAN_IFADELER = ("normal", "uzgun", "saskin", "sinirli", "arastirma", "anlatiyor")


def yuz_ciz(d, ifade, kirp=False, adim=0):
    _CIZICILER.get(ifade, _normal)(d, kirp, adim)


# ---------------- hava durumu simgeleri ----------------
def _bulut(d, x, y, s, renk=(200, 200, 205)):
    d.ellipse((x, y + int(s * .40), x + int(s * .55), y + int(s * .85)), fill=renk)
    d.ellipse((x + int(s * .25), y + int(s * .18), x + int(s * .80), y + int(s * .75)), fill=renk)
    d.ellipse((x + int(s * .50), y + int(s * .40), x + s, y + int(s * .85)), fill=renk)
    d.rectangle((x + int(s * .25), y + int(s * .55), x + int(s * .80), y + int(s * .85)), fill=renk)


def _gunes(d, x, y, s, gunduz=True):
    if gunduz:
        d.ellipse((x, y, x + s, y + s), fill=SARI)
    else:  # hilal ay
        d.ellipse((x, y, x + s, y + s), fill=(230, 230, 200))
        d.ellipse((x + s // 3, y - s // 6, x + s + s // 3, y + s - s // 6), fill=SIYAH)


def hava_simgesi(d, x, y, s, simge, gunduz=True):
    if simge == "gunes":
        _gunes(d, x + 2, y + 2, s - 4, gunduz)
    elif simge == "az_bulut":
        _gunes(d, x, y, int(s * .6), gunduz)
        _bulut(d, x + int(s * .2), y + int(s * .25), int(s * .8))
    elif simge == "bulut":
        _bulut(d, x, y + 2, s)
    elif simge == "yagmur":
        _bulut(d, x, y - 2, s)
        for i in range(3):
            xx = x + 6 + i * 7
            d.line([(xx, y + s - 6), (xx - 3, y + s + 2)], fill=MAVI, width=2)
    elif simge == "kar":
        _bulut(d, x, y - 2, s)
        for i in range(3):
            xx = x + 6 + i * 7
            d.ellipse((xx - 2, y + s - 4, xx + 2, y + s), fill=BEYAZ)
    elif simge == "sis":
        for i in range(3):
            yy = y + 6 + i * 7
            d.line([(x + 2, yy), (x + s - 2, yy)], fill=(180, 180, 180), width=3)
    elif simge == "firtina":
        _bulut(d, x, y - 2, s, renk=(150, 150, 160))
        d.polygon([(x + 13, y + s - 8), (x + 8, y + s + 1), (x + 13, y + s + 1),
                   (x + 10, y + s + 8), (x + 19, y + s - 3), (x + 14, y + s - 3)], fill=SARI)


# ---------------- barlar ----------------
def _ust_bar(d, durum):
    d.text((8, 5), durum.get("saat", "--:--"), font=font(22), fill=BEYAZ)

    hava = durum.get("hava")
    if hava:
        metin = "{}°".format(int(round(hava["sicaklik"])))
        f = font(20)
        w, _ = yazi_boyutu(d, metin, f)
        d.text((W - 8 - w, 6), metin, font=f, fill=BEYAZ)
        hava_simgesi(d, W - 8 - w - 34, 4, 26, hava["simge"], hava.get("gunduz", True))
    else:
        f = font(20)
        w, _ = yazi_boyutu(d, "--°", f)
        d.text((W - 8 - w, 6), "--°", font=f, fill=GRI)

    if durum.get("mod") == "arastirma" or durum.get("dinliyor"):
        arastirma = durum.get("mod") == "arastirma"
        f = font(15)
        metin = "Araştırma" if arastirma else "Dinliyorum"
        renk = MOR if arastirma else YESIL
        w, _ = yazi_boyutu(d, metin, f)
        x = CX - (w + 16) // 2
        d.ellipse((x, 11, x + 11, 22), fill=renk)
        d.text((x + 16, 8), metin, font=f, fill=renk)

    d.line([(0, UST_Y - 1), (W, UST_Y - 1)], fill=KOYU_GRI)


def _satirlara_bol(d, metin, f, genislik):
    satirlar, satir = [], ""
    for k in metin.split():
        aday = (satir + " " + k).strip()
        if not satir or yazi_boyutu(d, aday, f)[0] <= genislik:
            satir = aday
        else:
            satirlar.append(satir)
            satir = k
    if satir:
        satirlar.append(satir)
    return satirlar


def _altyazi_ust_satir(satirlar, ilerleme):
    """Konuşmanın ilerlemesine göre gösterilecek ilk satır (harf sayısıyla orantılı)."""
    if ilerleme is None or len(satirlar) <= 2:
        return 0
    toplam = float(sum(len(s) for s in satirlar)) or 1.0
    hedef, birikim = ilerleme * toplam, 0
    for i, s in enumerate(satirlar):
        birikim += len(s)
        if birikim >= hedef:
            return min(i, len(satirlar) - 2)
    return len(satirlar) - 2


def _alt_bar(d, durum):
    d.line([(0, ALT_Y), (W, ALT_Y)], fill=KOYU_GRI)
    altyazi = durum.get("altyazi")
    sayac = durum.get("sayac")

    if altyazi:
        f = font(16)
        if yazi_boyutu(d, altyazi, f)[0] <= W - 16:
            satirlar, y0, aralik = [altyazi], ALT_Y + 8, 0
        else:
            # iki satırlık pencere; uzun metin konuşmayla birlikte satır satır kayar
            f = font(13)
            tum = _satirlara_bol(d, altyazi, f, W - 16)
            ust = _altyazi_ust_satir(tum, durum.get("altyazi_ilerleme"))
            satirlar = tum[ust:ust + 2]
            y0, aralik = ALT_Y + 2, 16
            if ust + 2 < len(tum):                       # devamı var: küçük ok
                d.polygon([(W - 9, H - 8), (W - 3, H - 8), (W - 6, H - 3)], fill=GRI)
        for i, satir in enumerate(satirlar):
            w, _ = yazi_boyutu(d, satir, f)
            d.text(((W - w) // 2, y0 + i * aralik), satir, font=f, fill=BEYAZ)
    elif sayac:
        tur, kalan, toplam = sayac
        renk = TURUNCU if tur == "calisma" else YESIL
        etiket = "Çalışma" if tur == "calisma" else "Mola"
        from yardimci import sayac_metni
        metin = "{}  {}".format(etiket, sayac_metni(kalan))
        bekleyen = durum.get("bekleyen")
        if bekleyen and tur == "mola":
            # molada: duraklatılan çalışmanın kalan süresi de görünsün
            f = font(18)
            ek = "   Çalışma {}".format(sayac_metni(bekleyen[0]))
            w1, _ = yazi_boyutu(d, metin, f)
            w2, _ = yazi_boyutu(d, ek, f)
            x = (W - w1 - w2) // 2
            d.text((x, ALT_Y + 4), metin, font=f, fill=renk)
            d.text((x + w1, ALT_Y + 4), ek, font=f, fill=GRI)
        else:
            f = font(20)
            w, _ = yazi_boyutu(d, metin, f)
            d.text(((W - w) // 2, ALT_Y + 3), metin, font=f, fill=renk)
        # ilerleme çubuğu
        oran = 0.0 if toplam <= 0 else max(0.0, min(1.0, 1.0 - kalan / float(toplam)))
        d.rectangle((10, H - 6, W - 10, H - 3), fill=KOYU_GRI)
        d.rectangle((10, H - 6, 10 + int((W - 20) * oran), H - 3), fill=renk)
    elif durum.get("bekleyen"):
        from yardimci import sayac_metni
        f = font(18)
        metin = "Çalışma {} (duraklatıldı)".format(sayac_metni(durum["bekleyen"][0]))
        w, _ = yazi_boyutu(d, metin, f)
        d.text(((W - w) // 2, ALT_Y + 6), metin, font=f, fill=GRI)
    else:
        f = font(16)
        metin = durum.get("tarih", "")
        w, _ = yazi_boyutu(d, metin, f)
        d.text(((W - w) // 2, ALT_Y + 8), metin, font=f, fill=GRI)


def ekran_ciz(durum):
    """
    durum sözlüğü:
      yuz, kirp, adim, saat, tarih, hava (dict/None),
      dinliyor (bool), altyazi (str/None), sayac ((tur, kalan, toplam)/None)
    """
    img = Image.new("RGB", (W, H), SIYAH)
    d = ImageDraw.Draw(img)
    yuz_ciz(d, durum.get("yuz", "normal"), durum.get("kirp", False), durum.get("adim", 0))
    # yüz çizimleri bar alanlarına taşmasın diye barları sonra çiziyoruz
    d.rectangle(BOLGELER["ust"], fill=SIYAH)
    d.rectangle(BOLGELER["alt"], fill=SIYAH)
    _ust_bar(d, durum)
    _alt_bar(d, durum)
    return img
