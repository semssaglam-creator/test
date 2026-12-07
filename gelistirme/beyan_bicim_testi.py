#!/usr/bin/env python3
"""Beyan blogu ayristiricisini her iki satir bicimiyle dener.

Sistem kopyalama goruntusunu degistirdi; artik tablo Excel olarak aliniyor ve
indirimler blogunun basi farkli. O bicim taninmazsa `onceki_donem_devreden`
SIFIR kalir - devir zinciri sessizce yanlis hesaplanir, ekranda hicbir hata
gorunmez. Bu test onu yakalar.

    python3 gelistirme/beyan_bicim_testi.py
"""
import os
import sys

KOK = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
UYG = os.path.join(KOK, "linux", "kdv_inceleme_calismasi")
sys.path.insert(0, os.path.join(UYG, "lib"))
sys.path.insert(0, UYG)

from app.paste_parser import beyan_ayristir          # noqa: E402
from app.satirlar import AYLAR_BUYUK, BEYAN_SATIRLARI  # noqa: E402

ORNEK = os.path.join(KOK, "gelistirme", "ornek_dokumler",
                     "beyan_excel_yeni_bicim.txt")
hatalar = []


def denetle(ad, kosul, ayrinti=""):
    print("  %-52s %s" % (ad, "TAMAM" if kosul else "HATA"))
    if not kosul:
        hatalar.append("%s %s" % (ad, ayrinti))


def yeni_bicim():
    print("YENI BICIM (sistemin Excel ciktisi)")
    with open(ORNEK, encoding="utf-8") as f:
        metin = "\n".join(s for s in f.read().split("\n")
                          if s.strip() and not s.startswith("#"))
    s = beyan_ayristir(metin)
    d = s["degerler"]
    denetle("uyari cikmadi", not s["uyarilar"], s["uyarilar"])
    denetle("12 ay okundu", s["ay_sayisi"] == 12, s["ay_sayisi"])
    # Devir satiri: bos kalirsa butun hesap yanlis olur
    denetle("onceki_donem_devreden dolu",
            any(abs(v) > 0.005 for v in d["onceki_donem_devreden"]),
            d["onceki_donem_devreden"])
    denetle("onceki_donemden_indirilecek dolu",
            any(abs(v) > 0.005 for v in d["onceki_donemden_indirilecek"]))
    # Indirimler toplami = onceki devir + bu donem + 103..105
    sapan = [ay + 1 for ay in range(12)
             if abs(d["onceki_donem_devreden"][ay] + d["bu_donem_indirilecek"][ay]
                    + d["diger_indirimler_toplami"][ay]
                    - d["indirimler_toplami"][ay]) > 0.005]
    denetle("indirimler toplami tutuyor", not sapan, "sapan aylar %s" % sapan)
    # Devir zinciri: bir ayin sonraki devri, ertesi ayin onceki devri
    kopuk = [ay + 2 for ay in range(11)
             if abs(d["sonraki_donem_devreden"][ay]
                    - d["onceki_donem_devreden"][ay + 1]) > 0.005]
    denetle("devir zinciri tutarli", not kopuk, "kopuk aylar %s" % kopuk)
    # Satirlar karismamis: her satirin kendi yer tutucusu yerinde
    denetle("matrah dogru satirdan okundu",
            all(abs(v - 100000) < 0.005 for v in d["matrah_toplami"]))
    denetle("yurtici alim dogru satirdan okundu",
            all(abs(v - 25000) < 0.005 for v in d["yurtici_alim_kdv"]))


def eski_bicim():
    """Eski sorgu goruntusu: her satira ayri bir yer tutucu, karisma yakalanir."""
    print("\nESKI BICIM (onceki sorgu goruntusu)")
    satirlar = ["DÖNEMİ\t" + "\t".join(AYLAR_BUYUK)]
    beklenen, sayac = {}, 100.0
    for kod, etiket, baslik in BEYAN_SATIRLARI:
        if baslik:
            satirlar.append(etiket)
            continue
        sayac += 1
        beklenen[kod] = sayac
        satirlar.append(etiket + "\t" + "\t".join(["%.2f" % sayac] * 12))
    s = beyan_ayristir("\n".join(satirlar))
    denetle("uyari cikmadi", not s["uyarilar"], s["uyarilar"])
    yanlis = [k for k, v in beklenen.items()
              if any(abs(x - v) > 0.005 for x in s["degerler"][k])]
    denetle("her satir kendi degerini tasiyor", not yanlis, yanlis)


if __name__ == "__main__":
    yeni_bicim()
    eski_bicim()
    print("\n%s" % ("Tum denetimler gecti." if not hatalar
                    else "BASARISIZ:\n  - " + "\n  - ".join(map(str, hatalar))))
    sys.exit(1 if hatalar else 0)
