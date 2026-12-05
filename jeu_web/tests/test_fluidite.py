"""Fluidité sur téléphone : la figure (809 tracés) ne doit pas occuper le fil principal en continu.

Mesuré le 05/12/2026 (Chrome, 360 px, processeur ralenti ×6) : avec l'animation CSS des flux (60 images/s)
et les hélices (22 images/s), le fil principal était occupé à 100 % au repos et la page ne suivait le doigt
qu'après ~600 ms. Règle : une seule horloge JavaScript à cadence limitée, en pause quand le doigt touche
l'écran, pendant le défilement et quand la figure est hors de l'écran."""
import re
from pathlib import Path

STATIQUE = Path(__file__).resolve().parent.parent / "enquetes" / "static" / "enquetes"
CSS = (STATIQUE / "jeu.css").read_text(encoding="utf-8")
JS = (STATIQUE / "jeu.js").read_text(encoding="utf-8")


def test_aucune_animation_css_sans_fin():
    assert "infinite" not in CSS


def test_une_seule_horloge_a_cadence_limitee():
    m = re.search(r"const IMAGE_MS = (\d+);", JS)
    assert m and int(m.group(1)) >= 60  # au plus ~16 images/s pour la figure
    assert JS.count("requestAnimationFrame(tourner)") == 0


def test_la_figure_se_met_en_pause_au_toucher_au_defilement_et_hors_ecran():
    for evenement in ("touchstart", "scroll"):
        assert re.search(rf'addEventListener\("{evenement}", [^\n]*passive: true', JS), evenement
    assert "IntersectionObserver" in JS and "visibilitychange" in JS


def test_aucun_ecouteur_tactile_bloquant():
    """Un écouteur touch/wheel non passif oblige le navigateur à attendre le script avant de défiler."""
    for m in re.finditer(r'addEventListener\("(touchstart|touchmove|wheel)"[^\n]*', JS):
        assert "passive: true" in m.group(0)
