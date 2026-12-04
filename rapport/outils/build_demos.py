"""Présentation des démonstrations vidéo (OBS) du projet CF-DDF, classées pour la soutenance.

Usage : python rapport/outils/build_demos.py
Entrées : rapport/videos/NN_*.mp4 (rapport/outils/enregistrer_demos.py), rapport/config/infos.tex
Sorties : rapport/presentation_demonstrations.pptx (vidéos intégrées, ignorée par git car volumineuse)
          docs/demos.md (index versionné : ordre de passage, durée, ce qu'il faut observer)
La vignette de chaque vidéo est l'image prise au moment du résultat (ffmpeg).
"""
from __future__ import annotations

import re
import subprocess
from pathlib import Path

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Inches, Pt

RACINE = Path(__file__).resolve().parents[2]
SRC = RACINE / "rapport"
VIDEOS = SRC / "videos"
VIGNETTES = VIDEOS / "vignettes"
SORTIE = SRC / "presentation_demonstrations.pptx"
INDEX = RACINE / "docs" / "demos.md"

VERT, NUIT, MOYEN = RGBColor(0x2E, 0x7D, 0x32), RGBColor(0x1B, 0x4D, 0x1F), RGBColor(0x66, 0xBB, 0x6A)
CLAIR, ORANGE, GRIS = RGBColor(0xEE, 0xF6, 0xEC), RGBColor(0xE6, 0x51, 0x00), RGBColor(0x5B, 0x67, 0x70)
TEXTE, BLANC = RGBColor(0x22, 0x2B, 0x33), RGBColor(0xFF, 0xFF, 0xFF)

# (fichier, titre, partie, ce qu'il faut observer, résultat attendu, instant de la vignette en s depuis la fin)
DEMOS = [
    ("01_tests_unitaires", "Tests unitaires du firmware", "Tests",
     "pio test -e native : le cœur ddf_core (grandeurs, diagnostic, sûreté, alertes, journal) testé sur PC.",
     "379 tests sur 379 réussis", 4),
    ("02_campagne_simulation", "Campagne de simulation", "Tests",
     "Le vrai contrôleur rejoue 11 scénarios × 20 graines et 7 jours sains par graine, référence apprise sur 24 h.",
     "200/200 défauts bien classés, 0 fausse alarme sur 140 jours", 4),
    ("03_velxio_NORMAL", "velxio.dev — fonctionnement sain", "Velxio",
     "Banc complet, firmware de l'armoire : inhibition 5 min, puis surveillance jusqu'à t = 5400 s.",
     "etat=AUCUN, aucune alarme, relais au repos", 4),
    ("04_velxio_F1", "velxio.dev — F1 manque de fluide", "Velxio",
     "Défaut injecté à t = 3600 s : la surchauffe monte, l'enceinte se réchauffe.",
     "SUSPECT puis CONFIRME F1 à t = 3970 s (+370 s)", 9),
    ("05_velxio_F2", "velxio.dev — F2 surcharge", "Velxio",
     "Défaut injecté à t = 3600 s : HP et sous-refroidissement montent, surchauffe baisse.",
     "CONFIRME F2 à t = 3970 s (+370 s)", 9),
    ("06_velxio_F3", "velxio.dev — F3 mauvaise condensation", "Velxio",
     "Défaut injecté à t = 3600 s : HP et approche du condenseur montent.",
     "CONFIRME F3 à t = 3940 s (+340 s)", 9),
    ("07_velxio_F4", "velxio.dev — F4 évaporateur givré", "Velxio",
     "Défaut injecté à t = 3600 s : BP et surchauffe baissent, l'enceinte se réchauffe.",
     "CONFIRME F4 à t = 3970 s (+370 s)", 9),
    ("08_velxio_F5", "velxio.dev — F5 ventilateur évaporateur arrêté", "Velxio",
     "Même signature que F4, mais courant du ventilateur nul : la matrice les distingue.",
     "CONFIRME F5 à t = 3970 s (+370 s)", 9),
    ("09_velxio_F6", "velxio.dev — F6 capillaire obstrué", "Velxio",
     "Défaut injecté à t = 3600 s : surchauffe et sous-refroidissement montent ensemble.",
     "CONFIRME F6 à t = 3950 s (+350 s)", 9),
    ("10_velxio_F7", "velxio.dev — F7 compresseur inefficace", "Velxio",
     "Défaut injecté à t = 3600 s : BP haute, HP basse, courant faible.",
     "CONFIRME F7 à t = 3970 s (+370 s)", 9),
    ("11_velxio_F8", "velxio.dev — F8 porte ou isolation", "Velxio",
     "Défaut injecté à t = 3600 s : charge thermique accrue, BP et surchauffe montent.",
     "CONFIRME F8 à t = 3970 s (+370 s)", 9),
    ("12_velxio_F9", "velxio.dev — F9 sous-tension, coupure de sûreté", "Velxio",
     "Tension secteur à 175 V : la sûreté coupe le compresseur avant même le diagnostic.",
     "relais=COUPE dès t = 3900 s, CONFIRME F9 à t = 3940 s", 9),
    ("13_velxio_F10", "velxio.dev — F10 défaut de capteur", "Velxio",
     "Transmetteur BP débranché : la mesure devient invalide (SH = -999), jamais 0.",
     "CONFIRME F10 à t = 3890 s (+290 s), aucun faux F1–F9", 9),
    ("14_tests_surete", "Cas de test de sûreté", "Sûreté",
     "test_surete et test_controleur en détail : coupure HP, surintensité, sous-tension, anti-court-cycle, "
     "verrouillage, bypass ; relais jamais commandé par F1–F8 et F10 ; capteur de tension débranché : "
     "F10, jamais de coupure U_MIN.",
     "12/12, 18/18 et 17/17 cas réussis", 3),
    ("15_banc_capteurs_coupure_hp", "velxio.dev — banc de capteurs, coupure HP", "Sûreté",
     "Banc complet en direct (le firmware de l'armoire lit les capteurs du banc) ; on tourne le "
     "potentiomètre qui remplace le transmetteur HP au-delà de 26 bar.",
     "18,1 bar sain ; relais=COUPE dès HP = 26,3 bar (sûreté HP_MAX), diagnostic toujours etat=AUCUN", 6),
    ("16_tableau_smartphone", "Tableau de bord sur smartphone", "Interface web",
     "Page servie par l'ESP32 (ici par le banc PC avec le vrai contrôleur), ouverte dans Chrome (thème clair) sur un "
     "Infinix X6525D (Android 14) ; défaut F3 rejoué, mise à jour en direct par WebSocket.",
     "« En direct » ; normal, puis Défaut suspecté F3, puis Défaut confirmé F3 avec la fiche « Que faire ? »", 3),
    ("17_alertes_sms", "Alertes sans internet : SMS, appel, SMS ETAT", "Alertes",
     "Vrai contrôleur, vraie gestion des notifications et vrai pilote AT ; seul le SIM800L est simulé. "
     "Un contact envoie « ETAT », un numéro inconnu est ignoré, puis F3 est confirmé.",
     "SMS d'alerte au cycle de confirmation (t = 3940 s), appel et escalade après 600 s, « OK » acquitte", 3),
]


def infos() -> dict[str, str]:
    txt = (SRC / "config" / "infos.tex").read_text(encoding="utf-8")
    out = {}
    for m in re.finditer(r"\\newcommand\{\\(Info\w+)\}\{(.*)\}\s*(?:%.*)?$", txt, re.M):
        v = m.group(2).replace(r"\quad", " ").replace("--", "–").replace("~", " ")
        out[m.group(1)] = re.sub(r"[{}\\]", "", v).strip()
    return out


def duree(f: Path) -> float:
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(f)],
                       capture_output=True, text=True, check=True)
    return float(r.stdout.strip())


def vignette(f: Path, avant_fin: float) -> Path:
    VIGNETTES.mkdir(parents=True, exist_ok=True)
    png = VIGNETTES / f"{f.stem}.png"
    t = max(0.0, duree(f) - avant_fin)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{t:.2f}", "-i", str(f), "-frames:v", "1", str(png)],
                   check=True)
    return png


def boite(s, x, y, w, h, texte, taille, gras=False, couleur=TEXTE, align=PP_ALIGN.LEFT, fond=None):
    forme = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h)) if fond else \
        s.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    if fond:
        forme.fill.solid(); forme.fill.fore_color.rgb = fond; forme.line.fill.background()
        forme.shadow.inherit = False
    tf = forme.text_frame; tf.word_wrap = True; tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    for i, ligne in enumerate(texte.split("\n")):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        r = p.add_run(); r.text = ligne
        r.font.name = "Arial"; r.font.size = Pt(taille); r.font.bold = gras; r.font.color.rgb = couleur
    return forme


def main() -> None:
    I = infos()
    prs = Presentation()
    prs.slide_width, prs.slide_height = Inches(13.333), Inches(7.5)
    vide = prs.slide_layouts[6]

    s = prs.slides.add_slide(vide)
    boite(s, 0, 0, 13.333, 7.5, "", 10, fond=VERT)
    boite(s, 0.6, 1.9, 12.1, 1.0, "Démonstrations vidéo", 42, True, BLANC, PP_ALIGN.CENTER)
    boite(s, 0.6, 2.95, 12.1, 0.8, I["InfoThemeCourt"] + " — tests et simulations", 22, False, CLAIR, PP_ALIGN.CENTER)
    boite(s, 0.6, 4.2, 12.1, 1.2, f"{I['InfoEtudiant']}\n{I['InfoCFPSigle']}, {I['InfoSession']}", 18, True, BLANC,
          PP_ALIGN.CENTER)
    boite(s, 0.6, 5.8, 12.1, 0.8, "Cliquer sur une vidéo pour la lancer. Vidéos muettes : commentaire en direct.",
          14, False, CLAIR, PP_ALIGN.CENTER)

    lignes_index = []
    presentes = [x for x in DEMOS if (VIDEOS / f"{x[0]}.mp4").exists()]
    for x in DEMOS:
        if x not in presentes:
            print("vidéo absente, démo ignorée :", x[0])
    for k, (nom, titre, partie, observer, attendu, avant_fin) in enumerate(presentes, 1):
        f = VIDEOS / f"{nom}.mp4"
        d = duree(f)
        s = prs.slides.add_slide(vide)
        boite(s, 0, 0, 13.333, 0.32, f"{I['InfoThemeCourt']}  ·  Démonstrations  ·  {partie}", 10, True, NUIT,
              fond=RGBColor(0xDD, 0xE1, 0xF0))
        boite(s, 0.45, 0.42, 12.4, 0.7, f"Démo {k} — {titre}", 26, True, NUIT)
        mov = s.shapes.add_movie(str(f), Inches(0.45), Inches(1.25), Inches(9.1), Inches(5.12),
                                 poster_frame_image=str(vignette(f, avant_fin)), mime_type="video/mp4")
        mov.name = nom
        boite(s, 9.75, 1.25, 3.15, 0.45, "À observer", 15, True, BLANC, fond=VERT)
        boite(s, 9.75, 1.7, 3.15, 2.2, observer, 13, False, TEXTE, fond=CLAIR)
        boite(s, 9.75, 4.05, 3.15, 0.45, "Résultat attendu", 15, True, BLANC, fond=ORANGE)
        boite(s, 9.75, 4.5, 3.15, 1.87, attendu, 13, True, NUIT, fond=CLAIR)
        boite(s, 0.45, 6.55, 12.4, 0.4, f"Fichier : rapport/videos/{nom}.mp4  ·  durée {d:.0f} s  ·  "
              f"enregistré avec OBS Studio", 10, False, GRIS)
        boite(s, 12.0, 7.02, 0.85, 0.32, f"{k + 1} / {len(presentes) + 2}", 11, True, BLANC, PP_ALIGN.CENTER, fond=VERT)
        s.notes_slide.notes_text_frame.text = f"{observer} Résultat : {attendu}."
        lignes_index.append(f"| {k} | {titre} | `{nom}.mp4` | {d:.0f} s | {observer} | {attendu} |")

    s = prs.slides.add_slide(vide)
    boite(s, 0, 0, 13.333, 7.5, "", 10, fond=VERT)
    boite(s, 0.6, 2.2, 12.1, 1.2, "Bilan des démonstrations", 40, True, BLANC, PP_ALIGN.CENTER)
    boite(s, 1.2, 3.5, 10.9, 1.8, "326/326 tests · 200/200 défauts simulés bien classés · 0 fausse alarme sur 140 jours\n"
          "velxio.dev : 10/10 défauts confirmés en 290 à 370 s · seul F9 coupe le compresseur",
          18, False, CLAIR, PP_ALIGN.CENTER)
    prs.save(SORTIE)

    INDEX.write_text(
        "# Démonstrations vidéo CF-DDF (OBS Studio)\n\n"
        "Ordre de passage pendant la soutenance. Vidéos dans `rapport/videos/` (ignoré par git, "
        "régénérables) ; présentation `rapport/presentation_demonstrations.pptx` "
        "(`python rapport/outils/build_demos.py`).\n"
        "**Reproduire les résultats** : [`reproduire_demos.md`](reproduire_demos.md) ; banc de "
        "capteurs en ligne : <https://velxio.dev/fokouarnaud/esp32clim/>.\n"
        "Enregistrement :`rapport/outils/enregistrer_demos.py` (OBS WebSocket) et "
        "`rapport/outils/demos/demo_console.ps1` ; scénarios Velxio pilotés par Playwright MCP "
        "(skill `enregistrer-demos`).\n\n"
        "| Démo | Titre | Fichier | Durée | À observer | Résultat attendu |\n|---|---|---|---|---|---|\n"
        + "\n".join(lignes_index) + "\n", encoding="utf-8")
    print(SORTIE, len(prs.slides), "diapositives", f"{SORTIE.stat().st_size / 1e6:.0f} Mo")
    print(INDEX)


if __name__ == "__main__":
    main()
