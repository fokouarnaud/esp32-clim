"""US-H3.16 (PRD-8.9, P-11) : la grille de symptômes, comme la grille de dépannage du terrain.

- Dans les paires, l'élève remplit BP, HP, SH, SC, I_CMP en ↑ / = / ↓ avant de conclure (un appui par grandeur).
- Au résultat (paires et tournées N1–N10, où « comparer » est déjà la grille), sa grille est mise en face du codage
  du moteur sur la série et des lignes de la matrice du firmware (panne réelle, panne choisie) ; chaque tendance a
  icône **et** texte (NJ3). Les étoiles ne changent pas : la grille sert à raisonner, elle est corrigée à l'écran."""
import re

import pytest
from django.urls import reverse

from enquetes import donnees
from enquetes.logique.notation import ACTION_AUCUNE
from enquetes.presentation import GRILLE
from enquetes.services import enquete

from .test_vues import _connecte, jouer

pytestmark = pytest.mark.django_db


@pytest.fixture
def client(client):
    return _connecte(client)


def _grille_html(html):
    m = re.search(r'<section class="grille-symptomes".*?</section>', html, re.S)
    return m.group(0) if m else ""


def test_la_grille_porte_les_grandeurs_du_tableau_de_terrain():
    assert GRILLE == ("BP", "HP", "SH", "SC", "I_CMP")


def test_une_paire_fait_remplir_la_grille_avant_de_conclure(client):
    m = jouer(client, "P1")
    html = client.get(reverse("manche", args=[m.pk])).content.decode()
    form = re.search(r'<form class="conclusion".*?</form>', html, re.S).group(0)
    for g in GRILLE:
        valeurs = re.findall(rf'<input type="radio" name="grille_{g}" value="([HNB])" required>', form)
        assert valeurs == ["H", "N", "B"], g
    assert form.index("grille_BP") < form.index('name="defaut"')  # la grille avant le défaut


def test_la_grille_saisie_est_gardee_et_ne_change_pas_les_etoiles(client):
    m = jouer(client, "P1")
    cas = enquete(m).tiree.diagnostic_attendu
    action = donnees.defaut(cas)["actions_depannage"][0]
    m2 = type(m).objects.create(niveau_code="P1", graine=m.graine, utilisateur=m.utilisateur)
    client.post(reverse("reponse", args=[m.pk]), {"defaut": cas, "action": action, **{f"grille_{g}": "H" for g in GRILLE}})
    client.post(reverse("reponse", args=[m2.pk]), {"defaut": cas, "action": action})
    m.refresh_from_db(); m2.refresh_from_db()
    assert m.calculs["grille"] == {g: "H" for g in GRILLE}
    assert m.etoiles == m2.etoiles


def test_le_resultat_d_une_paire_compare_la_grille_au_moteur_et_a_la_matrice(client):
    m = jouer(client, "P1")
    e = enquete(m)
    cas = e.tiree.diagnostic_attendu
    autre = "F6" if cas == "F1" else "F1"
    grille = {g: "N" for g in GRILLE}
    client.post(reverse("reponse", args=[m.pk]), {"defaut": autre, "action": "x", **{f"grille_{g}": v for g, v in grille.items()}})
    bloc = _grille_html(client.get(reverse("resultat", args=[m.pk])).content.decode())
    assert bloc, "grille absente du résultat"
    lignes = re.findall(r'<tr data-grandeur="([A-Z_]+)"(.*?)</tr>', bloc, re.S)
    assert [g for g, _ in lignes] == list(GRILLE)
    matrice_cas = donnees.defaut(cas)["symptomes"]
    for g, ligne in lignes:
        cellules = re.findall(r'<td data-t="([HNBX])"[^>]*>(.*?)</td>', ligne, re.S)
        vous, mesure, panne, choisie = [c[0] for c in cellules]
        assert vous == "N" and mesure == e.tendances[g] and panne == matrice_cas[g]
        assert choisie == donnees.defaut(autre)["symptomes"][g]
        for _, texte in cellules:  # icône ET texte
            assert re.search(r"[↑↓=?·]", texte) and re.search(r"[a-z]", texte)
    # la ligne juste / fausse de l'élève est signalée sans couleur seule
    assert "✗" in bloc or "✓" in bloc


def test_en_tournee_la_ligne_comparer_tient_lieu_de_grille(client):
    """Revue UX du 08/12/2026 : en tournée, la ligne « Comparer à la mise en service » corrige déjà chaque tendance,
    valeurs comprises ; la grille la répéterait. La grille reste au résultat des paires."""
    from tests.aide_tournee import pages_tournee
    m = jouer(client, "N1")
    pages_tournee(client, m)  # étapes validées (vides) jusqu'à « conclure »
    cas = enquete(m).tiree.diagnostic_attendu
    client.post(reverse("reponse", args=[m.pk]), {"defaut": cas, "action": donnees.defaut(cas)["actions_depannage"][0]})
    bloc = _grille_html(client.get(reverse("resultat", args=[m.pk])).content.decode())
    assert not bloc
    assert "Comparer à la mise en service" in client.get(reverse("resultat", args=[m.pk])).content.decode()


def test_n0_et_l_examen_n_ont_pas_de_grille(client):
    m = jouer(client, "N0")
    from tests.aide_tournee import pages_tournee
    pages_tournee(client, m)
    client.post(reverse("reponse", args=[m.pk]), {"defaut": "NORMAL", "action": ACTION_AUCUNE})
    assert not _grille_html(client.get(reverse("resultat", args=[m.pk])).content.decode())
    client.post(reverse("examen"))
    from enquetes.models import Manche
    ex = Manche.objects.latest("debut")
    assert 'name="grille_' not in client.get(reverse("manche", args=[ex.pk])).content.decode()


def test_f10_n_est_compatible_que_si_une_voie_est_invalide():
    """F10 a toute sa ligne « indifférent » : il s'accorderait avec n'importe quelle grille. Il ne se lit qu'à une
    voie invalide (écran du CF-DDF, US-B3) : on ne le propose que si une grandeur est invalide (X)."""
    from enquetes.presentation import _compatibles
    assert "F10" not in _compatibles({"BP": "B", "HP": "B", "SH": "H", "SC": "B", "I_CMP": "B"})
    assert "F1" in _compatibles({"BP": "B", "HP": "B", "SH": "H", "SC": "B", "I_CMP": "B"})
    assert "F10" in _compatibles({"BP": "X", "HP": "B", "SH": "H", "SC": "B", "I_CMP": "B"})
