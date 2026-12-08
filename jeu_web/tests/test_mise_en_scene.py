"""US-H3.28 (PRD-8.9, priorité C), version légère (G38) : désigner sur la figure les organes déjà touchés ou regardés.

NJ14 : la fluidité passe avant la mise en scène. Repères fixes (rond plein = touché, anneau = regardé : la forme,
pas la couleur, NJ3), posés une fois au rendu et après chaque indice ; aucune animation, aucune boucle."""
import re
from pathlib import Path

import pytest
from django.urls import reverse

from .test_vues import _connecte, jouer

STATIQUE = Path(__file__).resolve().parent.parent / "enquetes/static/enquetes"


def test_les_reperes_sont_poses_par_la_figure_sans_animation():
    js = (STATIQUE / "jeu.js").read_text(encoding="utf-8")
    assert "function marquer()" in js and '"jeu-reperes"' in js
    corps = js.split("function marquer()", 1)[1].split("\n    }\n", 1)[0]
    assert "requestAnimationFrame" not in corps and "setInterval" not in corps and "setTimeout" not in corps
    css = (STATIQUE / "jeu.css").read_text(encoding="utf-8")
    regles = " ".join(re.findall(r"\.jeu-repere[^{]*\{[^}]*\}", css))
    assert regles and "animation" not in regles and "transition" not in regles
    assert '[data-famille="toucher"]' in regles and '[data-famille="visuel"]' in regles


@pytest.mark.django_db
def test_la_legende_explique_les_deux_reperes(client):
    client = _connecte(client)
    m = jouer(client, "N1")
    html = client.get(reverse("manche", args=[m.pk])).content.decode()
    assert '"repere_toucher"' in html and '"repere_visuel"' in html
