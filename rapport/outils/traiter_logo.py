"""Traite la photo du logo du CFP La Vocation pour la couverture et la présentation.

Usage : python rapport/outils/traiter_logo.py
Entrée : rapport/img/v.jpeg (photo du panneau rond, basse résolution)
Sortie : rapport/img/logo_cfp.png (600 x 600, disque détouré sur fond transparent)

Étapes : recadrage carré centré sur le disque, agrandissement x4 (Lanczos), réduction du
bruit, contraste automatique, renforcement de la netteté et des couleurs, masque circulaire
anti-crénelé.
"""
from pathlib import Path

from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageOps

IMG = Path(__file__).resolve().parent.parent / "img"
TAILLE = 600
MARGE = 0  # pixels retirés du bord du disque
CENTRE_X, CENTRE_Y, RAYON = 92, 95, 84  # disque blanc, juste à l'intérieur de l'anneau photographié
ANNEAU = (27, 42, 94)  # bleu nuit du « V », redessiné net à la place de l'anneau flou
EPAISSEUR = 14         # en pixels sur l'image finale


def main() -> None:
    src = Image.open(IMG / "v.jpeg").convert("RGB")
    # Disque repéré sur la photo (anneau noir extérieur) : centre et rayon en pixels source
    cx, cy, r = CENTRE_X, CENTRE_Y, RAYON - MARGE
    carre = src.crop((cx - r, cy - r, cx + r, cy + r))

    grand = carre.resize((TAILLE, TAILLE), Image.LANCZOS)
    grand = grand.filter(ImageFilter.MedianFilter(3))                 # bruit de la photo
    grand = ImageOps.autocontrast(grand, cutoff=1)                    # blancs plus blancs
    grand = grand.filter(ImageFilter.UnsharpMask(radius=3, percent=160, threshold=2))
    grand = ImageEnhance.Color(grand).enhance(1.35)                   # bleu et orange
    grand = ImageEnhance.Contrast(grand).enhance(1.15)

    # Masque circulaire anti-crénelé (dessiné en 4x puis réduit)
    sur = 4
    masque = Image.new("L", (TAILLE * sur, TAILLE * sur), 0)
    ImageDraw.Draw(masque).ellipse((0, 0, TAILLE * sur - 1, TAILLE * sur - 1), fill=255)
    masque = masque.resize((TAILLE, TAILLE), Image.LANCZOS)

    # Anneau extérieur net (dessiné en 4x pour l'anti-crénelage)
    calque = Image.new("RGBA", (TAILLE * sur, TAILLE * sur), (0, 0, 0, 0))
    e = EPAISSEUR * sur
    ImageDraw.Draw(calque).ellipse((e // 2, e // 2, TAILLE * sur - 1 - e // 2, TAILLE * sur - 1 - e // 2),
                                   outline=ANNEAU + (255,), width=e)
    calque = calque.resize((TAILLE, TAILLE), Image.LANCZOS)

    logo = grand.convert("RGBA")
    logo.alpha_composite(calque)
    logo.putalpha(masque)
    logo.save(IMG / "logo_cfp.png")
    print(IMG / "logo_cfp.png", logo.size)


if __name__ == "__main__":
    main()
