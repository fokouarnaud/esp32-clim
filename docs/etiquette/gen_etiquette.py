"""Étiquette du coffret : deux QR codes pour ouvrir le tableau de bord sans rien taper (US-E1).

Usage : python docs/etiquette/gen_etiquette.py

QR 1 : rejoindre le WiFi « CF-DDF » (format WIFI: lu par l'appareil photo d'Android 10+ et d'iOS 11+).
QR 2 : ouvrir http://192.168.4.1 (si la page ne s'est pas ouverte d'elle-même par le portail captif).

Le mot de passe est lu dans firmware/include/secrets.h (ignoré par git) :
  -> docs/etiquette/_build/etiquette_coffret.png (non versionnée, à imprimer et coller À L'INTÉRIEUR
     de la porte du coffret).
Sans secrets.h, le mot de passe d'exemple de secrets.example.h est utilisé et l'étiquette est marquée
« EXEMPLE » : docs/etiquette/etiquette_exemple.png (versionnée, pour le rapport).
"""
import re
from pathlib import Path

import qrcode
from PIL import Image, ImageDraw, ImageFont

RACINE = Path(__file__).resolve().parents[2]
INCLUDE = RACINE / "firmware" / "include"
ICI = Path(__file__).resolve().parent
SSID = "CF-DDF"            # ddf::SSID_AP (firmware/lib/ddf_core/src/ddf/web/reseau.h)
URL = "http://192.168.4.1"  # ddf::IP_AP
DPI = 300
L, H = int(105 / 25.4 * DPI), int(74 / 25.4 * DPI)  # format A7 paysage, 105 x 74 mm


def mot_de_passe():
    for nom, exemple in (("secrets.h", False), ("secrets.example.h", True)):
        f = INCLUDE / nom
        if f.exists():
            m = re.search(r'#define\s+CF_MDP_AP\s+"([^"]*)"', f.read_text(encoding="utf-8"))
            if m:
                return m.group(1), exemple
    raise SystemExit("CF_MDP_AP introuvable dans firmware/include/secrets(.example).h")


def echapper_wifi(s):
    """Caractères réservés du format WIFI: (\\ ; , : ")."""
    return re.sub(r'([\\;,:"])', r"\\\1", s)


def qr(texte, cote):
    q = qrcode.QRCode(error_correction=qrcode.constants.ERROR_CORRECT_M, box_size=10, border=2)
    q.add_data(texte)
    q.make(fit=True)
    return q.make_image(fill_color="black", back_color="white").convert("RGB").resize((cote, cote), Image.NEAREST)


def police(taille, gras=False):
    for nom in (("arialbd.ttf" if gras else "arial.ttf"), "DejaVuSans.ttf"):
        try:
            return ImageFont.truetype(nom, taille)
        except OSError:
            continue
    return ImageFont.load_default()


def main():
    mdp, exemple = mot_de_passe()
    img = Image.new("RGB", (L, H), "white")
    d = ImageDraw.Draw(img)
    vert = (46, 125, 50)
    d.rectangle([0, 0, L - 1, 110], fill=vert)
    d.text((L // 2, 55), "CF-DDF : surveillance de l'armoire", font=police(52, True), fill="white", anchor="mm")
    cote = 430
    for i, (texte, titre, sous) in enumerate((
            (f"WIFI:T:WPA;S:{echapper_wifi(SSID)};P:{echapper_wifi(mdp)};;", "1. Scanner : WiFi « CF-DDF »",
             "puis « Se connecter au réseau »"),
            (URL, "2. Si la page ne s'ouvre pas", URL))):
        x = 70 + i * (L // 2)
        img.paste(qr(texte, cote), (x, 150))
        d.text((x + cote // 2, 610), titre, font=police(30, True), fill="black", anchor="mm")
        d.text((x + cote // 2, 650), sous, font=police(28), fill=(70, 70, 70), anchor="mm")
    d.text((L // 2, H - 95), f"Réseau : {SSID}   Mot de passe : {mdp}", font=police(30), fill="black", anchor="mm")
    d.text((L // 2, H - 45), "Lecture libre ; réglages, acquittement et bypass : compte administrateur.",
           font=police(24), fill=(90, 90, 90), anchor="mm")
    if exemple:
        d.text((L // 2, 712), "EXEMPLE : mot de passe fictif de secrets.example.h", font=police(34, True), fill=(230, 81, 0), anchor="mm")
        sortie = ICI / "etiquette_exemple.png"
    else:
        (ICI / "_build").mkdir(exist_ok=True)
        sortie = ICI / "_build" / "etiquette_coffret.png"
    img.save(sortie, dpi=(DPI, DPI))
    print(f"OK  {sortie.relative_to(RACINE)} ({'mot de passe d EXEMPLE' if exemple else 'mot de passe de secrets.h'})")


if __name__ == "__main__":
    main()
