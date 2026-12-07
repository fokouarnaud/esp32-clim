"""Ordre du terrain (G30, 07/12/2026, demande de l'utilisateur) : regarder, toucher, puis mesurer ; plus de courbes.

Sur une petite armoire à capillaire, la charge de fluide est faible : chaque raccordement du manifold en perd un
peu et peut faire entrer de l'humidité. Le technicien regarde d'abord (givre, ventilateurs, condenseur, porte),
touche ensuite les tubes, et ne raccorde le manifold qu'en dernier. Les courbes temporelles n'existent pas sur le
terrain (aucun enregistreur dans la trousse) : la famille d'indices est retirée."""
import json
import re

import pytest
from django.urls import reverse

from enquetes import donnees
from enquetes.logique.modele import FAMILLES_INDICE
from enquetes.models import IndiceOuvert

from .test_vues import _aide, _connecte, jouer

pytestmark = pytest.mark.django_db
ORDRE = ["visuel", "toucher", "mesure"]


@pytest.fixture
def client(client):
    return _connecte(client)


def _onglets(html):
    return re.findall(r'<a class="onglet" role="tab" id="onglet-([a-z]+)"', html)


def test_les_familles_suivent_l_ordre_du_terrain_sans_courbes():
    assert list(FAMILLES_INDICE) == ORDRE


@pytest.mark.parametrize("code", ["N0", "N3", "P1"])
def test_les_onglets_s_ouvrent_sur_regarder(client, code):
    m = jouer(client, code)
    html = client.get(reverse("manche", args=[m.pk])).content.decode()
    assert _onglets(html) == ORDRE
    assert re.search(r'id="onglet-visuel"[^>]*aria-selected="true"', html)
    assert 'id="contenu-courbe"' not in html and "Courbe" not in html


def test_un_indice_courbe_est_refuse(client):
    m = jouer(client, "P1")
    assert client.post(reverse("indice", args=[m.pk]), {"famille": "courbe", "cible": "SH"}).status_code == 400


def test_les_regles_n_ont_plus_de_cout_de_courbe():
    assert list(donnees.regles()["cout_par_famille"]) == ORDRE
    assert "courbe" not in json.dumps(donnees.regles())


def test_le_releve_de_tournee_commence_par_l_oeil(client):
    m = jouer(client, "N1")
    html = client.get(reverse("manche", args=[m.pk])).content.decode()
    conclusion = re.search(r'<form class="conclusion".*?</form>', html, re.S).group(0)
    assert conclusion.index("À l'œil") < conclusion.index("Au toucher")


def test_les_consignes_disent_regarder_toucher_mesurer(client):
    html = client.get(reverse("carte")).content.decode()
    aide = _aide(html)
    assert "courbe" not in aide.lower()
    assert "regardez, touchez, mesurez" in aide.lower()
    assert "Regardez, touchez puis mesurez" in html  # accroche de la carte


def test_une_ancienne_courbe_ouverte_ne_casse_pas_la_manche(client):
    """Manches commencées avant le retrait : l'indice reste compté (points déjà dépensés) mais n'est plus affiché."""
    m = jouer(client, "P1")
    IndiceOuvert.objects.create(manche=m, ordre=0, famille="courbe", cible="SH", cout=12)
    r = client.get(reverse("manche", args=[m.pk]))
    assert r.status_code == 200 and "Courbe" not in r.content.decode()


def test_une_paire_ne_propose_que_ses_deux_defauts_en_un_appui(client):
    """« F1 ou F6 ? » : la réponse se choisit entre les deux défauts annoncés, par deux boutons (pas une liste de 11)."""
    from enquetes.logique.modele import niveau
    m = jouer(client, "P1")
    html = client.get(reverse("manche", args=[m.pk])).content.decode()
    conclusion = re.search(r'<form class="conclusion".*?</form>', html, re.S).group(0)
    assert '<select name="defaut"' not in conclusion
    valeurs = re.findall(r'<input type="radio" name="defaut" value="([^"]+)" required>', conclusion)
    assert valeurs == list(niveau("P1").cas_possibles)


def test_hors_paire_tous_les_cas_restent_proposes(client):
    from enquetes.logique.modele import CODES_CAS
    m = jouer(client, "N3")
    html = client.get(reverse("manche", args=[m.pk])).content.decode()
    assert re.findall(r'<option value="(NORMAL|F\d+)">', html)[:len(CODES_CAS)] == list(CODES_CAS)


def test_le_resultat_dit_comment_gagner_la_troisieme_etoile(client):
    """2 étoiles sans explication décourage : le résultat dit ce qui a manqué (points gardés ou temps)."""
    from enquetes.services import enquete
    m = jouer(client, "P1")
    for f, c in (("visuel", "EVA"), ("toucher", "FDS"), ("mesure", "SC"), ("mesure", "SH")):
        client.post(reverse("indice", args=[m.pk]), {"famille": f, "cible": c})
    cas = enquete(m).tiree.diagnostic_attendu
    client.post(reverse("reponse", args=[m.pk]), {"defaut": cas, "action": donnees.defaut(cas)["actions_depannage"][0]})
    m.refresh_from_db()
    assert m.etoiles == 2
    html = client.get(reverse("resultat", args=[m.pk])).content.decode()
    seuil = donnees.regles()["bareme_etoiles"]["seuil_3"]
    assert f"Pour 3 étoiles, gardez au moins {seuil} % des points" in html


def test_le_bilan_de_l_examen_renvoie_vers_les_pannes_ratees(client):
    """Rétention : chaque panne ratée renvoie à son niveau d'entraînement (F1 → N1…), le premier en action principale."""
    from enquetes.logique.notation import ACTION_AUCUNE
    from enquetes.models import Manche
    client.post(reverse("examen"))
    examen = Manche.objects.latest("debut").examen
    for _ in range(11):
        m = examen.manches.filter(fin__isnull=True).get()
        client.post(reverse("reponse", args=[m.pk]), {"defaut": "NORMAL", "action": ACTION_AUCUNE})
    html = client.get(reverse("bilan", args=[examen.pk])).content.decode()
    revoir = re.search(r'<section class="a-revoir".*?</section>', html, re.S).group(0)
    niveaux = re.findall(r'action="/niveau/(N\d+)/jouer/"', revoir)
    assert sorted(niveaux, key=lambda c: int(c[1:])) == [f"N{i}" for i in range(1, 11)]  # NORMAL juste : pas de N0
    assert "F1" in revoir and "N1" in revoir


@pytest.mark.parametrize("code", ["N0", "N3"])
def test_chaque_organe_du_releve_n_apparait_qu_une_fois(client, code):
    """Régression : l'échange des blocs « À l'œil » / « Au toucher » avait mis le toucher dans la boucle du regard."""
    from enquetes.services import champs_tournee
    m = jouer(client, code)
    html = client.get(reverse("manche", args=[m.pk])).content.decode()
    conclusion = re.search(r'<form class="conclusion".*?</form>', html, re.S).group(0)
    assert conclusion.count("Au toucher") == 1 and conclusion.count("À l'œil") == 1
    for nom in champs_tournee(m):
        legendes = re.findall(rf'<input type="radio" name="{nom}" value="([^"]+)"', conclusion)
        assert len(legendes) == len(set(legendes)), nom  # chaque choix une seule fois
    assert conclusion.count("<fieldset") == conclusion.count("</fieldset>")


def test_la_comparaison_au_sain_se_fait_d_un_appui(client):
    m = jouer(client, "N3")
    html = client.get(reverse("manche", args=[m.pk])).content.decode()
    conclusion = re.search(r'<form class="conclusion".*?</form>', html, re.S).group(0)
    assert '<select name="comparer_' not in conclusion
    noms = set(re.findall(r'<input type="radio" name="(comparer_[A-Z_]+)" value="[^"]+" required>', conclusion))
    assert len(noms) >= 2
