"""Présentation « Revue de littérature et état de l'art » du rapport de projet CF-DDF (skill latex-pdf-soutenance).

Usage : python rapport/outils/build_presentation.py rapport rapport/presentation_revue.pptx

- Informations lues dans config/infos.tex ; grandeurs du cycle lues dans
  figures/cycle_r404a_valeurs.tex (générées par CoolProp) : aucun chiffre n'est recopié à la main.
- Figures : schémas TikZ de figures/ compilés en PNG (outils/_build/), diagramme enthalpique de img/,
  schéma du circuit instrumenté de docs/schemas/_build/ (python docs/schemas/construire.py).
- Au plus 5 puces par diapositive ; le texte détaillé est dans les notes du présentateur.
"""
from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

import fitz  # PyMuPDF
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_CONNECTOR, MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Inches, Pt

SRC = Path(sys.argv[1]).resolve()
OUT = Path(sys.argv[2]).resolve()
BUILD = SRC / "outils" / "_build"
SCHEMAS = SRC.parent / "docs" / "schemas" / "_build"

VERT = RGBColor(0x2E, 0x7D, 0x32)
NUIT = RGBColor(0x1B, 0x4D, 0x1F)
MOYEN = RGBColor(0x66, 0xBB, 0x6A)
CLAIR = RGBColor(0xEE, 0xF6, 0xEC)
ORANGE = RGBColor(0xE6, 0x51, 0x00)
GRIS = RGBColor(0x5B, 0x67, 0x70)
TEXTE = RGBColor(0x22, 0x2B, 0x33)
BLANC = RGBColor(0xFF, 0xFF, 0xFF)
FONT = "Arial"
SECTIONS = ["Contexte", "Froid", "R404A et pannes", "État de l'art", "Synthèse"]


# ------------------------------------------------------------------ données
def nettoyer(val: str) -> str:
    val = re.sub(r"\\AC\{(.*)\}", r"[À COMPLÉTER : \1]", val)
    val = val.replace("{,}", ",").replace(r"\quad", " ").replace("~", " ").replace("--", "–")
    val = re.sub(r"\\[a-zA-Z]+", "", val)
    return val.replace("{", "").replace("}", "").strip()


def lire_macros(fichier: Path) -> dict[str, str]:
    txt = fichier.read_text(encoding="utf-8")
    return {m.group(1): nettoyer(m.group(2))
            for m in re.finditer(r"\\newcommand\{\\(\w+)\}\{(.*)\}\s*(?:%.*)?$", txt, re.M)}


I = lire_macros(SRC / "config" / "infos.tex")
C = lire_macros(SRC / "figures" / "cycle_r404a_valeurs.tex")


def compiler_figures() -> dict[str, Path]:
    """Compile chaque figure TikZ de figures/ en PNG via une classe standalone."""
    BUILD.mkdir(parents=True, exist_ok=True)
    out = {}
    for nom in ("cycle_frigorifique", "taxonomie_ddf"):
        doc = BUILD / f"{nom}_standalone.tex"
        doc.write_text(rf"""\documentclass[border=6pt]{{standalone}}
\usepackage[T1]{{fontenc}}\usepackage[utf8]{{inputenc}}\usepackage[french]{{babel}}
\usepackage[scaled=0.95]{{helvet}}\renewcommand{{\familydefault}}{{\sfdefault}}
\usepackage{{xcolor,tikz,amsmath,amssymb}}\usepackage[locale=FR]{{siunitx}}
\usetikzlibrary{{babel,arrows.meta,positioning,shapes.geometric,calc,fit,shadows,decorations.pathmorphing}}
\definecolor{{vertnuit}}{{HTML}}{{1B4D1F}}\definecolor{{vertfonce}}{{HTML}}{{2E7D32}}
\definecolor{{vertmoyen}}{{HTML}}{{66BB6A}}\definecolor{{vertclair}}{{HTML}}{{DCEFD9}}
\definecolor{{acompleter}}{{HTML}}{{E65100}}
\begin{{document}}\input{{figures/{nom}}}\end{{document}}
""", encoding="utf-8")
        subprocess.run(["pdflatex", "-interaction=nonstopmode", "-halt-on-error",
                        f"-output-directory={BUILD}", str(doc)], cwd=SRC,
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True)
        png = BUILD / f"{nom}.png"
        fitz.open(BUILD / f"{nom}_standalone.pdf")[0].get_pixmap(dpi=220).save(png)
        out[nom] = png
    return out


FIG = compiler_figures()

prs = Presentation()
prs.slide_width, prs.slide_height = Inches(13.333), Inches(7.5)
BLANK = prs.slide_layouts[6]


# ------------------------------------------------------------------ composants
def style_run(run, size, bold=False, color=TEXTE, italic=False):
    run.font.name = FONT
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.italic = italic
    run.font.color.rgb = color


def add_runs(p, text, size, bold, color, italic=False):
    for part in re.split(r"(\[À COMPLÉTER : [^\]]*\])", text):
        if part:
            r = p.add_run()
            r.text = part
            style_run(r, size, bold, ORANGE if part.startswith("[À COMPLÉTER") else color, italic)


def textbox(slide, x, y, w, h, text, size=18, bold=False, color=TEXTE, align=PP_ALIGN.LEFT,
            anchor=MSO_ANCHOR.TOP, italic=False):
    box = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = box.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = anchor
    tf.margin_left = tf.margin_right = Inches(0.05)
    for i, line in enumerate(text.split("\n")):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        add_runs(p, line, size, bold, color, italic)
    return box


def bullets(slide, x, y, w, h, items, size=17, gap=6):
    box = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = box.text_frame
    tf.word_wrap = True
    for i, item in enumerate(items):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.space_after = Pt(gap)
        r = p.add_run()
        r.text = "◆  "
        style_run(r, size - 4, True, VERT)
        if isinstance(item, tuple):
            add_runs(p, item[0], size, True, NUIT)
            add_runs(p, item[1], size, False, TEXTE)
        else:
            add_runs(p, item, size, False, TEXTE)
    return box


def rect(slide, x, y, w, h, fill=CLAIR, line=None, shape=MSO_SHAPE.RECTANGLE):
    s = slide.shapes.add_shape(shape, Inches(x), Inches(y), Inches(w), Inches(h))
    s.fill.solid()
    s.fill.fore_color.rgb = fill
    if line is None:
        s.line.fill.background()
    else:
        s.line.color.rgb = line
        s.line.width = Pt(1.5)
    s.shadow.inherit = False
    return s


def card(slide, x, y, w, h, title, items, size=15, head=VERT):
    rect(slide, x, y, w, h, CLAIR)
    rect(slide, x, y, w, 0.09, head)
    textbox(slide, x + 0.15, y + 0.17, w - 0.3, 0.45, title, 17, True, NUIT if head == VERT else head)
    bullets(slide, x + 0.12, y + 0.7, w - 0.25, h - 0.8, items, size, gap=4)


def metric(slide, x, y, w, value, label, color=VERT):
    rect(slide, x, y, w, 1.3, BLANC, line=color, shape=MSO_SHAPE.ROUNDED_RECTANGLE)
    textbox(slide, x, y + 0.08, w, 0.65, value, 26, True, color, PP_ALIGN.CENTER)
    textbox(slide, x + 0.1, y + 0.75, w - 0.2, 0.5, label, 12, False, GRIS, PP_ALIGN.CENTER)


def image(slide, path, x, y, w, h):
    from PIL import Image
    with Image.open(path) as im:
        iw, ih = im.size
    r = min(w / iw, h / ih)
    nw, nh = iw * r, ih * r
    return slide.shapes.add_picture(str(path), Inches(x + (w - nw) / 2), Inches(y + (h - nh) / 2),
                                    Inches(nw), Inches(nh))


def table(slide, x, y, w, rows, col_w, size=14, row_h=0.5):
    nr, nc = len(rows), len(rows[0])
    t = slide.shapes.add_table(nr, nc, Inches(x), Inches(y), Inches(w), Inches(row_h * nr)).table
    for i, cw in enumerate(col_w):
        t.columns[i].width = Inches(cw)
    for r in range(nr):
        t.rows[r].height = Inches(row_h)
        for c in range(nc):
            cell = t.cell(r, c)
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            cell.margin_left = cell.margin_right = Inches(0.08)
            cell.margin_top = cell.margin_bottom = Inches(0.03)
            cell.fill.solid()
            cell.fill.fore_color.rgb = VERT if r == 0 else (CLAIR if r % 2 else BLANC)
            tf = cell.text_frame
            tf.clear()
            tf.word_wrap = True
            p = tf.paragraphs[0]
            p.alignment = PP_ALIGN.LEFT
            add_runs(p, str(rows[r][c]), size, r == 0 or c == 0, BLANC if r == 0 else TEXTE)


def banniere(slide, x, y, w, h, text, size=26):
    b = rect(slide, x, y, w, h, MOYEN, line=VERT, shape=MSO_SHAPE.ROUNDED_RECTANGLE)
    tf = b.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    for i, line in enumerate(text.split("\n")):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = PP_ALIGN.CENTER
        add_runs(p, line, size if i == 0 else size - 8, i == 0, BLANC)
    return b


def source(slide, text):
    textbox(slide, 0.5, 6.62, 12.3, 0.32, "Sources : " + text, 10, False, GRIS, italic=True)


def nouvelle(title, section=None, notes=""):
    s = prs.slides.add_slide(BLANK)
    rect(s, 0, 0, 13.333, 0.32, RGBColor(0xDD, 0xE1, 0xF0))
    textbox(s, 0.4, 0.02, 6.5, 0.3, I["InfoThemeCourt"], 10, True, NUIT, italic=True)
    if section:
        nav = s.shapes.add_textbox(Inches(6.3), Inches(0.02), Inches(6.7), Inches(0.3))
        p = nav.text_frame.paragraphs[0]
        p.alignment = PP_ALIGN.RIGHT
        for i, name in enumerate(SECTIONS):
            r = p.add_run()
            r.text = name
            style_run(r, 10, name == section, ORANGE if name == section else GRIS)
            if i < len(SECTIONS) - 1:
                r = p.add_run()
                r.text = "  ·  "
                style_run(r, 10, False, GRIS)
    textbox(s, 0.5, 0.5, 12.3, 0.8, title, 28, True, NUIT, anchor=MSO_ANCHOR.MIDDLE)
    rect(s, 0.55, 1.28, 1.3, 0.07, VERT)
    s.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, Inches(0.5), Inches(6.98), Inches(12.85),
                           Inches(6.98)).line.color.rgb = RGBColor(0xC8, 0xD8, 0xC8)
    textbox(s, 0.5, 7.02, 9, 0.35, f"{I['InfoEtudiantCourt']}  —  {I['InfoCFPSigle']}, {I['InfoSession']}",
            11, True, GRIS, italic=True)
    if notes:
        s.notes_slide.notes_text_frame.text = notes
    return s


def numeroter():
    total = len(prs.slides)
    for i, s in enumerate(prs.slides, 1):
        if i in (1, total):
            continue
        r = rect(s, 12.0, 7.02, 0.85, 0.32, VERT)
        tf = r.text_frame
        tf.vertical_anchor = MSO_ANCHOR.MIDDLE
        p = tf.paragraphs[0]
        p.alignment = PP_ALIGN.CENTER
        run = p.add_run()
        run.text = f"{i} / {total}"
        style_run(run, 11, True, BLANC)


# ------------------------------------------------------------------ 1. Couverture
s = prs.slides.add_slide(BLANK)
rect(s, 0, 0, 13.333, 7.5, BLANC)
rect(s, 0.25, 0.25, 12.833, 7.0, BLANC, line=VERT)
textbox(s, 0.6, 0.45, 5.5, 0.9, "RÉPUBLIQUE DU CAMEROUN\nMinistère de l'Emploi et de la Formation professionnelle", 11, True, GRIS)
textbox(s, 7.2, 0.45, 5.5, 0.9, "REPUBLIC OF CAMEROON\nMinistry of Employment and Vocational Training", 11, True, GRIS, PP_ALIGN.RIGHT)
image(s, SRC / "img" / "logo_cfp.png", 0.75, 1.3, 1.25, 1.25)
textbox(s, 2.3, 1.5, 8.7, 0.5, f"{I['InfoCFP']} — {I['InfoCFPLieu']}", 15, True, NUIT, PP_ALIGN.CENTER)
textbox(s, 2.3, 2.0, 8.7, 0.5, "Rapport de projet — revue de littérature et état de l'art", 17, False, GRIS, PP_ALIGN.CENTER)
banniere(s, 1.0, 2.75, 11.3, 1.75, f"{I['InfoTheme']}\n{I['InfoSousTheme']}", 26)
textbox(s, 0.8, 4.7, 11.7, 0.5, f"Spécialité : {I['InfoSpecialite']} — {I['InfoApproche']}", 15, True, NUIT, PP_ALIGN.CENTER)
textbox(s, 0.8, 5.3, 5.6, 1.0, f"Présenté par\n{I['InfoEtudiant']}", 15, True, TEXTE, PP_ALIGN.CENTER)
textbox(s, 6.9, 5.3, 5.6, 1.0, f"Encadreur\n{I['InfoEncadreur']}", 15, True, TEXTE, PP_ALIGN.CENTER)
textbox(s, 0.8, 6.5, 11.7, 0.4, f"Année de formation {I['InfoSession']}", 13, True, VERT, PP_ALIGN.CENTER)
s.notes_slide.notes_text_frame.text = (
    "Bonjour. Nous présentons la première partie de notre rapport de projet : la revue de littérature sur le froid "
    "par compression de vapeur et l'état de l'art de la détection et du diagnostic de défauts, qui justifient "
    "la méthode retenue pour notre système CF-DDF.")

# ------------------------------------------------------------------ 2. Plan
s = nouvelle("Plan de la présentation", notes="La présentation suit les chapitres 1 et 2 du rapport de projet.")
plan = [("Contexte et problème", "Pourquoi surveiller une armoire négative ?"),
        ("Le froid par compression de vapeur", "Cycle, grandeurs du frigoriste, diagramme enthalpique"),
        ("Le R404A et les pannes", "Fluide, réglementation, dix classes de défauts"),
        ("État de l'art de la DDF", "Règles, modèles physiques, données, embarqué"),
        ("Synthèse et positionnement", "Méthode retenue, lacunes, suite du travail")]
for i, (t, d) in enumerate(plan):
    y = 1.65 + i * 1.0
    b = rect(s, 0.9, y, 0.7, 0.7, VERT if i % 2 == 0 else MOYEN, shape=MSO_SHAPE.ROUNDED_RECTANGLE)
    tf = b.text_frame
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    p = tf.paragraphs[0]
    p.alignment = PP_ALIGN.CENTER
    r = p.add_run()
    r.text = f"{i + 1}"
    style_run(r, 20, True, BLANC)
    textbox(s, 1.85, y - 0.02, 10, 0.4, t, 20, True, NUIT)
    textbox(s, 1.85, y + 0.36, 10, 0.35, d, 14, False, GRIS)

# ------------------------------------------------------------------ 3. Contexte
s = nouvelle("Contexte : le froid, maillon de la sécurité alimentaire", "Contexte", notes=(
    "Selon l'Institut international du froid, environ 13 % de la production alimentaire mondiale est perdue "
    "faute de réfrigération ; ces 475 millions de tonnes pourraient nourrir 950 millions de personnes par an. "
    "Les pertes sont plus élevées dans les pays en développement. Au Cameroun, les armoires froides sont "
    "souvent anciennes, sur un réseau électrique instable, et les pannes sont découvertes trop tard."))
metric(s, 0.6, 1.7, 3.0, "13 %", "de la production alimentaire perdue faute de froid")
metric(s, 0.6, 3.2, 3.0, "475 Mt", "de nourriture perdue par an")
metric(s, 0.6, 4.7, 3.0, "950 M", "de personnes qui pourraient être nourries", ORANGE)
card(s, 4.0, 1.7, 8.8, 4.3, "Le problème", [
    "Une panne qui dégrade le froid est souvent découverte trop tard",
    "L'exploitant n'a qu'un thermomètre ; le technicien arrive sans historique",
    "Réseau électrique instable, internet coûteux ou absent",
    ("Question : ", "détecter tôt, à faible coût et sans internet, le défaut probable d'une armoire négative ?")], 16)
source(s, "Institut international du froid, 6e note d'information Froid et alimentation (2020).")

# ------------------------------------------------------------------ 4. Objectif
s = nouvelle("Le système CF-DDF et l'armoire étudiée", "Contexte", notes=(
    "L'armoire étudiée est une armoire négative inox avec un groupe Electrolux MR22T au R404A, détente par "
    "capillaire et dégivrage électrique. L'ESP32 surveille sans réguler : il calcule les grandeurs du frigoriste, "
    "reconnaît le défaut parmi dix classes, alerte par SMS et ne coupe le compresseur que sur trois défauts graves."))
card(s, 0.5, 1.6, 6.0, 5.0, "L'armoire", [("Groupe : ", "Electrolux MR22T, fluide R404A"),
     ("Détente : ", "tube capillaire"), ("Dégivrage : ", "résistance électrique"),
     ("Consigne : ", "environ −18 °C"), "Thermostat, pressostats et contacteurs existants"])
card(s, 6.8, 1.6, 6.0, 5.0, "Ce que fait CF-DDF (ESP32)", ["Mesure températures, HP/BP, courants, tension",
     "Calcule Tsat, surchauffe, sous-refroidissement", "Reconnaît le défaut parmi F1 à F10",
     "Alerte : SMS, appel, buzzer, page web locale", "Coupe seulement sur HP, surintensité, sous-tension"], head=ORANGE)

# ------------------------------------------------------------------ 5. Cycle
s = nouvelle("Le cycle frigorifique et les grandeurs du frigoriste", "Froid", notes=(
    "Quatre organes : évaporateur, compresseur, condenseur, capillaire. Le frigoriste raisonne sur des écarts "
    "aux températures de saturation : la surchauffe à l'aspiration, le sous-refroidissement en sortie de "
    "condenseur, l'approche du condenseur. Avec un capillaire, la charge est critique et les pressions "
    "s'équilibrent à l'arrêt : les défauts marquent nettement ces grandeurs."))
image(s, FIG["cycle_frigorifique"], 0.4, 1.55, 7.0, 4.9)
card(s, 7.7, 1.6, 5.15, 4.9, "Grandeurs dérivées", [("SH = ", "T_asp − Tsat,ev(BP)"),
     ("SC = ", "Tsat,cd(HP) − T_liq"), ("Approche = ", "Tsat,cd − T_air,cd"),
     "Capillaire : charge critique", "Pressions équilibrées à l'arrêt"], 15)
source(s, "Stoecker et Jones (1982) ; ASHRAE Handbook Refrigeration (2022).")

# ------------------------------------------------------------------ 6. Diagramme enthalpique
s = nouvelle("Le diagramme enthalpique du R404A", "Froid", notes=(
    f"Cycle théorique de l'armoire calculé avec CoolProp : évaporation à {C['CyTev']} °C, condensation à "
    f"{C['CyTcd']} °C, surchauffe {C['CySH']} °C, sous-refroidissement {C['CySC']} °C. Le taux de compression est "
    f"de {C['CyTaux']}, le refoulement atteint {C['CyTref']} °C et le COP vaut {C['CyCOP']} : c'est typique du "
    "froid négatif. Le cycle mesuré sera tracé sur le même diagramme au chapitre 5."))
image(s, SRC / "img" / "diagramme_ph_r404a.png", 0.4, 1.5, 8.2, 5.1)
metric(s, 8.9, 1.6, 1.9, C["CyCOP"], "COP théorique")
metric(s, 10.95, 1.6, 1.9, C["CyTaux"], "taux de compression")
metric(s, 8.9, 3.1, 1.9, f"{C['CyTref']} °C", "refoulement", ORANGE)
metric(s, 10.95, 3.1, 1.9, f"{C['CyQev']} kJ/kg", "production frigorifique")
textbox(s, 8.9, 4.65, 3.95, 1.8, f"Hypothèses : évaporation {C['CyTev']} °C, condensation {C['CyTcd']} °C, "
        f"SH {C['CySH']} °C, SC {C['CySC']} °C, rendement isentropique {C['CyEtaIs']}", 12, False, GRIS)
source(s, "Bell et al. (2014), bibliothèque CoolProp.")

# ------------------------------------------------------------------ 7. Applications
s = nouvelle("Les applications du froid", "Froid", notes=(
    "Le même cycle sert la réfrigération positive, la congélation, la climatisation et les chambres froides. "
    "Notre armoire est un équipement de froid négatif : givrage rapide, dégivrage électrique, taux de "
    "compression élevé."))
table(s, 0.5, 1.6, 12.35, [["Application", "Températures", "Équipement", "Particularité"],
      ["Réfrigération", "0 à +8 °C", "réfrigérateur, armoire positive", "dégivrage naturel"],
      ["Congélation", "−18 à −25 °C", "congélateur, armoire négative", "givrage rapide, dégivrage électrique"],
      ["Climatisation", "local 22–26 °C", "split, groupe d'eau glacée", "confort, déshumidification"],
      ["Chambre froide", "positive ou négative", "local isolé, de 3 m³ à plus", "régulateur électronique"]],
      [2.6, 2.6, 3.6, 3.55], 15, 0.75)
textbox(s, 0.5, 5.6, 12.3, 0.6, "Notre cas : armoire négative à capillaire, régulée par thermostat et minuterie de dégivrage",
        16, True, VERT)
source(s, "ASHRAE Handbook Refrigeration (2022) ; dossier technique du cours, CFP La Vocation.")

# ------------------------------------------------------------------ 8. R404A
s = nouvelle("Le fluide R404A : performant, mais à fort impact climatique", "R404A et pannes", notes=(
    f"Le R404A est un mélange de R125, R143a et R134a, quasi azéotropique : glissement d'environ "
    f"{C['CyGlissement']} °C. Classé A1, ébullition à {C['FluTeb']} °C. Son PRP vaut 3922 ; le règlement européen "
    "2024/573 interdit depuis 2025 le fluide neuf de PRP supérieur à 2500 pour l'entretien. Une fuite est donc "
    "à la fois une panne et une émission à fort impact ; le fluide de CF-DDF est configurable."))
metric(s, 0.6, 1.7, 2.8, "3 922", "PRP (× CO₂)", ORANGE)
metric(s, 3.6, 1.7, 2.8, "A1", "ininflammable, faible toxicité")
metric(s, 6.6, 1.7, 2.8, f"{C['FluTeb']} °C", "ébullition à 1 atm")
metric(s, 9.6, 1.7, 2.8, f"{C['CyGlissement']} °C", "glissement (quasi azéotrope)")
card(s, 0.6, 3.3, 5.9, 3.15, "Réglementation", ["Kigali (2016) : réduction mondiale des HFC",
     "UE 2024/573 : pas de fluide neuf PRP > 2 500 pour l'entretien depuis 2025"], 15)
card(s, 6.8, 3.3, 5.6, 3.15, "Conséquences pour le projet", ["Fuite (F1) = panne + émission",
     "Fluide configurable : R404A, R507A, R134a, R290…"], 15, head=ORANGE)
source(s, "ISO 817 ; règlements (UE) 517/2014 et 2024/573 ; PNUE (2016) ; CoolProp.")

# ------------------------------------------------------------------ 9. Pannes
s = nouvelle("Dix classes de défauts « mauvais refroidissement »", "R404A et pannes", notes=(
    "Liste construite à partir des pannes les plus fréquentes relevées par Breuker et Braun, des défauts étudiés "
    "par le NIST et par Wichman et Braun sur les chambres froides. Plusieurs défauts partagent une partie de leur "
    "signature, par exemple F1 et F6, F4 et F5 : il faut combiner plusieurs grandeurs."))
table(s, 0.5, 1.55, 12.35, [["Code", "Défaut", "Signature principale"],
      ["F1", "Manque de fluide (fuite)", "BP et HP basses, SH élevée, SC faible"],
      ["F2 / F3", "Surcharge / mauvaise condensation", "HP élevée ; SC élevé (F2), approche élevée (F3)"],
      ["F4 / F5", "Évaporateur givré / ventilateur HS", "BP basse, SH faible ; courant ventilateur nul (F5)"],
      ["F6 / F7", "Capillaire obstrué / compresseur usé", "SH et SC élevés (F6) ; faible écart HP−BP (F7)"],
      ["F8 / F9", "Porte, isolation / sous-tension", "enceinte chaude (F8) ; tension basse (F9)"],
      ["F10", "Défaut de capteur", "mesure absente, hors plage, incohérente"]], [1.4, 4.6, 6.35], 14, 0.62)
source(s, "Breuker et Braun (1998) ; Kim et al., NIST SP 1087 (2008) ; Wichman et Braun (2009).")

# ------------------------------------------------------------------ 10. DDF : définitions
s = nouvelle("Détection et diagnostic de défauts : définitions", "État de l'art", notes=(
    "Un défaut est un écart non admis par rapport au fonctionnement normal ; il ne provoque pas forcément l'arrêt, "
    "contrairement à une panne. Katipamula et Brambley décomposent la DDF en quatre étapes : détection, diagnostic, "
    "évaluation de l'impact, décision."))
etapes = [("1. Détection", "le système ne fonctionne plus normalement"), ("2. Diagnostic", "quel défaut ? quelle gravité ?"),
          ("3. Évaluation", "impact sur produits, énergie, machine"), ("4. Décision", "alerter, intervenir, mettre en sécurité")]
for i, (t, d) in enumerate(etapes):
    x = 0.5 + i * 3.12
    rect(s, x, 1.8, 2.9, 2.2, CLAIR)
    rect(s, x, 1.8, 2.9, 0.09, VERT if i < 2 else ORANGE)
    textbox(s, x + 0.1, 2.0, 2.7, 0.5, t, 18, True, NUIT, PP_ALIGN.CENTER)
    textbox(s, x + 0.15, 2.6, 2.6, 1.3, d, 15, False, TEXTE, PP_ALIGN.CENTER)
textbox(s, 0.5, 4.4, 12.3, 1.6, "Défaut ≠ panne : un condenseur encrassé produit encore du froid,\n"
        "mais consomme plus et finit par perdre la température.", 18, True, VERT, PP_ALIGN.CENTER)
source(s, "Isermann (2006) ; Katipamula et Brambley (2005, parties I et II).")

# ------------------------------------------------------------------ 11. Taxonomie
s = nouvelle("Trois familles de méthodes", "État de l'art", notes=(
    "Classification de Katipamula et Brambley : méthodes à modèle quantitatif (physique), à modèle qualitatif "
    "(règles, seuils) et fondées sur l'historique des données. CF-DDF se place en v1 sur les règles avec une "
    "référence apprise sur site, et en v2 sur un petit modèle de données embarqué."))
image(s, FIG["taxonomie_ddf"], 0.5, 1.5, 12.3, 5.0)
source(s, "Katipamula et Brambley (2005) ; Venkatasubramanian et al. (2003).")

# ------------------------------------------------------------------ 12. Règles
s = nouvelle("Méthodes à base de règles : SRB et graphe du NIST", "État de l'art", notes=(
    "Rossi et Braun ont proposé la méthode statistique à règles : un modèle du fonctionnement normal, des résidus, "
    "un test statistique pour la détection et des règles sur le sens de variation des résidus pour le diagnostic. "
    "Le NIST, texte intégral lu, ajoute un détecteur de régime permanent : on n'évalue que si l'écart-type de chaque "
    "grandeur sur une fenêtre glissante reste sous trois fois sa valeur saine. Chaque résidu est classé hausse, baisse "
    "ou neutre avec un seuil à 99 % de confiance. Le détendeur thermostatique masque une partie des défauts, contrairement "
    "à une détente fixe comme notre capillaire."))
card(s, 0.5, 1.6, 6.05, 4.85, "SRB (1997) et NIST (2008)", ["Résidu = mesure − modèle normal",
     "Hausse / neutre / baisse, seuil à 99 %", "Régime permanent : σ < 3 σ sain",
     "Graphe de règles : défaut le plus probable", "Températures seules (+ humidité)"], 15)
card(s, 6.8, 1.6, 6.05, 4.85, "Atouts et limites", [("+ ", "explicable, peu de calcul"), ("+ ", "peu de données nécessaires"),
     ("− ", "un seul défaut à la fois"), ("− ", "seuils à adapter à chaque machine"),
     ("Capillaire : ", "défauts plus visibles qu'avec un détendeur")], 15, head=ORANGE)
source(s, "Rossi et Braun (1997) ; Breuker et Braun (1998) ; Kim et al., NIST (2008).")

# ------------------------------------------------------------------ 13. Modèle physique et données
s = nouvelle("Modèles physiques et apprentissage sur données", "État de l'art", notes=(
    "Li et Braun ont introduit des caractéristiques découplées et des capteurs virtuels qui permettent de "
    "diagnostiquer plusieurs défauts simultanés ; Wichman et Braun les ont appliqués aux chambres froides. "
    "Les méthodes d'apprentissage progressent, mais exigent beaucoup de données couvrant tous les régimes "
    "(Soltani et al.) ; dans le froid commercial, la DDF est encore jeune et les jeux de données manquent (Behfar et al.)."))
card(s, 0.5, 1.6, 6.05, 4.85, "Modèle physique", ["Caractéristiques découplées, capteurs virtuels",
     "Plusieurs défauts simultanés", "Appliqué aux chambres froides (2009)", ("− ", "modèle à paramétrer pour chaque machine")], 15)
card(s, 6.8, 1.6, 6.05, 4.85, "Apprentissage sur données", [("Soltani (2022) : ", "20 défauts, R134a, 14 grandeurs"),
     ("Régime connu : ", "SVM 99,6 %, LDA 99,8 %"), ("Régime nouveau : ", "SVM 76 %, 92 % faux positifs"),
     ("Leçon : ", "couvrir tous les régimes"), ("− ", "pas de jeu public pour petites armoires")], 15, head=ORANGE)
source(s, "Li et Braun (2007) ; Wichman et Braun (2009) ; Soltani et al. (2022) ; Behfar et al. (2017) ; Granderson et al. (2023).")

# ------------------------------------------------------------------ 14. Embarqué
s = nouvelle("Embarqué, TinyML et modèles de fondation", "État de l'art", notes=(
    "L'ESP32 offre Wi-Fi, Bluetooth et convertisseurs analogiques à très bas coût. Le TinyML permet de faire tourner "
    "de petits modèles sur microcontrôleur ; MLPerf Tiny en standardise l'évaluation et inclut la détection "
    "d'anomalies. Les modèles de fondation pour séries temporelles, Chronos, MOMENT, TimesFM, prévoient sans "
    "entraînement spécifique, mais leur taille les réserve au cloud : ce sera la phase 3."))
card(s, 0.5, 1.6, 4.0, 4.85, "ESP32", ["Wi-Fi, Bluetooth, CAN", "Très bas coût", "Diagnostic hors ligne"], 15)
card(s, 4.67, 1.6, 4.0, 4.85, "TinyML (phase 2)", ["MLPerf Tiny : exactitude, latence, énergie",
     "Anomalie : autoencodeur ≈ 270 Ko", "Objectif AUC ≥ 0,85", "Règles conservées en secours"], 15)
card(s, 8.83, 1.6, 4.0, 4.85, "Fondation (phase 3)", ["Chronos : 20 à 710 M param.", "MOMENT : anomalies, 40 à 385 M",
     "TimesFM : 200 M, « zero-shot »", "Trop gros pour l'ESP32 : cloud"], 15, head=ORANGE)
source(s, "Ibrahim (2019) ; Warden et Situnayake (2019) ; Banbury et al. (2021) ; Ansari et al. ; Goswami et al. ; Das et al. (2024).")

# ------------------------------------------------------------------ 14 bis. Travaux et niveau de lecture
s = nouvelle("Travaux analysés et niveau de lecture", "Synthèse", notes=(
    "Le tableau 4 du rapport récapitule seize travaux. Dix ont été lus en texte intégral : Li et Braun 2004, le rapport NIST, "
    "Soltani et al., Behfar et al., Granderson et al., CoolProp, MLPerf Tiny et les trois modèles de fondation. Les autres, publiés chez des éditeurs fermés, ont été lus sur "
    "résumé et notice ; leurs textes intégraux seront consultés en bibliothèque pour la version finale."))
table(s, 0.5, 1.55, 12.35, [["Travail", "Méthode", "Apport pour CF-DDF", "Lecture"],
      ["Rossi et Braun (1997)", "règles sur résidus (SRB)", "codage hausse / baisse", "résumé"],
      ["Li et Braun (2004, terrain)", "découplage, données constructeur", "71 % en défaut ; charge, restriction", "intégral"],
      ["Li et Braun (2007) ; Wichman et Braun (2009)", "découplage, capteurs virtuels", "grandeurs physiques ; froid commercial", "résumé"],
      ["Kim et al., NIST (2008)", "modèle, régime permanent, règles", "zone neutre 99 %, inhibitions", "intégral"],
      ["Soltani et al. (2022)", "5 classifieurs, 20 défauts", "couvrir tous les régimes", "intégral"],
      ["Bell et al. (2014), CoolProp", "équations d'état", "R404A pseudo-pur, bulle / rosée", "intégral"],
      ["MLPerf Tiny ; Chronos, MOMENT, TimesFM", "TinyML ; fondation", "phase 2 embarquée ; phase 3 cloud", "intégral"]],
      [3.9, 3.0, 3.85, 1.6], 13, 0.6)
source(s, "Chapitre 2, tableau 4 (synthèse des travaux de recherche analysés).")

# ------------------------------------------------------------------ 15. Synthèse
s = nouvelle("Synthèse comparative", "Synthèse", notes=(
    "Sans modèle constructeur ni historique de défauts, et sur un microcontrôleur à bas coût, les règles sur résidus "
    "offrent le meilleur compromis entre explicabilité, coût et fiabilité."))
table(s, 0.5, 1.55, 12.35, [["Critère", "Règles (SRB)", "Modèle physique", "Données (ML)"],
      ["Données d'entraînement", "faibles", "faibles + modèle", "importantes"],
      ["Explicabilité", "élevée", "élevée", "faible à moyenne"],
      ["Calcul sur ESP32", "très faible", "moyen", "faible à impossible"],
      ["Défauts simultanés", "difficile", "possible", "si appris"],
      ["Autre armoire", "réapprendre la référence", "refaire le modèle", "réentraîner"]],
      [3.35, 3.0, 3.0, 3.0], 15, 0.72)
source(s, "Chapitre 2, tableau de comparaison.")

# ------------------------------------------------------------------ 16. Positionnement
s = nouvelle("Méthode retenue et lacunes de la littérature", "Synthèse", notes=(
    "Nous retenons une méthode à base de connaissances dans l'esprit SRB : référence saine apprise sur site en 24 à "
    "48 heures, codage hausse, normal, baisse à k écarts-types, matrice symptômes-défauts avec score, persistance et "
    "inhibitions, et priorité au défaut de capteur. Lacunes : petites armoires à capillaire peu étudiées, alerte hors "
    "ligne peu traitée, pas de jeu de données public adapté."))
card(s, 0.5, 1.6, 6.6, 4.85, "CF-DDF phase 1", ["Référence saine apprise sur site (24–48 h)",
     "Symptômes ↑ / = / ↓ à k écarts-types", "Matrice symptômes → défauts + score",
     "Persistance, inhibition démarrage et dégivrage", "F10 (capteur) traité en priorité"], 15)
card(s, 7.35, 1.6, 5.5, 4.85, "Lacunes identifiées", ["Petites armoires à capillaire peu étudiées",
     "Alerte hors ligne (SMS) peu traitée", "Aucun jeu de données public adapté",
     ("→ ", "CF-DDF journalise ses données dès la phase 1")], 15, head=ORANGE)

# ------------------------------------------------------------------ 17. Conclusion
s = nouvelle("Conclusion et suite du travail", "Synthèse", notes=(
    "La revue établit les grandeurs à mesurer et les signatures des défauts ; l'état de l'art justifie une méthode à "
    "règles avec référence apprise. Limite : revue non systématique, plusieurs articles lus sur résumé seulement. "
    "Suite : conception (schémas, nomenclature, déjà rédigés au chapitre 3), réalisation, essais sur site."))
card(s, 0.5, 1.6, 4.0, 4.85, "Acquis", ["Grandeurs à mesurer", "Signatures des 10 défauts", "Méthode justifiée"])
card(s, 4.67, 1.6, 4.0, 4.85, "Limites de la revue", ["Pas de protocole PRISMA", "10 travaux sur 16 lus en intégral",
     "Sources camerounaises à ajouter"], head=ORANGE)
card(s, 8.83, 1.6, 4.0, 4.85, "Suite", ["Ch. 3 : schémas, nomenclature", "Ch. 4 : firmware, simulation", "Ch. 5 : essais sur site"])

# ------------------------------------------------------------------ 18. Merci
s = prs.slides.add_slide(BLANK)
rect(s, 0, 0, 13.333, 7.5, VERT)
rect(s, 5.67, 4.05, 2.0, 0.06, BLANC)
textbox(s, 0.6, 2.3, 12.1, 1.2, "Merci pour votre attention", 44, True, BLANC, PP_ALIGN.CENTER, MSO_ANCHOR.MIDDLE)
textbox(s, 0.6, 3.35, 12.1, 0.6, "Questions et échanges", 24, False, CLAIR, PP_ALIGN.CENTER)
rect(s, 2.7, 4.35, 7.9, 0.6, BLANC, shape=MSO_SHAPE.ROUNDED_RECTANGLE)
textbox(s, 2.7, 4.38, 7.9, 0.55, I["InfoEtudiant"], 18, True, NUIT, PP_ALIGN.CENTER)
s.notes_slide.notes_text_frame.text = "Merci pour votre attention ; nous sommes disponibles pour vos questions."

numeroter()
OUT.parent.mkdir(parents=True, exist_ok=True)
prs.save(OUT)
print(OUT, len(prs.slides), "diapositives")
