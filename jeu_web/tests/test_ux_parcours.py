"""Parcours de l'élève (revue UX du 07/12/2026) : donner envie de continuer, ne pas fatiguer, dire vrai.

1. Après une manche réussie, le résultat propose d'abord le niveau suivant ; après un échec, il dit combien
   d'étoiles manquent pour l'ouvrir.
2. Les textes d'accueil disent ce que fait vraiment le jeu : en tournée (N0–N10) les indices sont gratuits,
   les points ne comptent que dans les paires et l'examen (G24, G25).
3. Le relevé de tournée se remplit d'un seul appui par organe (choix visibles), pas par des listes déroulantes."""
import re

import pytest
from django.urls import reverse

from enquetes import donnees
from enquetes.models import Manche

from .test_vues import _aide, _connecte, jouer

pytestmark = pytest.mark.django_db


@pytest.fixture
def client(client):
    return _connecte(client)


def _repondre_juste(client, m):
    from enquetes.services import enquete
    cas = enquete(m).tiree.diagnostic_attendu
    client.post(reverse("reponse", args=[m.pk]), {"defaut": cas, "action": donnees.defaut(cas)["actions_depannage"][0]})
    m.refresh_from_db()
    return client.get(reverse("resultat", args=[m.pk])).content.decode()


def _actions(html):
    return re.search(r'<div class="resultat-actions">.*?</div>', html, re.S).group(0)


def test_apres_une_reussite_le_bouton_principal_ouvre_le_niveau_suivant(client):
    m = jouer(client, "P1")
    actions = _actions(_repondre_juste(client, m))
    principal = re.search(r'<form method="post" action="([^"]+)">\s*<input[^>]*>\s*<button class="bouton bouton-principal"[^>]*>([^<]+)<', actions)
    assert principal and principal.group(1) == reverse("jouer", args=["P2"])
    assert "P2" in principal.group(2)
    assert "Rejouer" in actions  # rejouer reste possible, en second


def test_apres_un_echec_le_resultat_dit_combien_d_etoiles_manquent(client):
    m = jouer(client, "P1")
    client.post(reverse("reponse", args=[m.pk]), {"defaut": "F9", "action": donnees.defaut("F9")["actions_depannage"][0]})
    html = client.get(reverse("resultat", args=[m.pk])).content.decode()
    actions = _actions(html)
    assert reverse("jouer", args=["P1"]) in actions and reverse("jouer", args=["P2"]) not in actions
    seuil = donnees.regles()["etoiles_deblocage"]
    assert f"Encore {seuil} étoiles pour ouvrir P2" in html


def test_le_dernier_niveau_ne_propose_pas_de_suivant(client):
    from enquetes.presentation import niveau_suivant
    assert niveau_suivant("EX") is None and niveau_suivant("N0").code == "N1"


def test_la_carte_ne_dit_plus_que_les_indices_coutent_en_tournee(client):
    html = client.get(reverse("carte")).content.decode()
    tete = re.search(r'<div class="carte-intro">.*?</div>', html, re.S).group(0)
    assert "coûtent des points" not in tete
    aide = _aide(html)
    assert "la tournée est gratuite" in aide and "paires et l'examen" in aide


def test_le_releve_de_tournee_se_remplit_d_un_seul_appui(client):
    m = jouer(client, "N0")
    html = client.get(reverse("manche", args=[m.pk])).content.decode()
    conclusion = re.search(r'<form class="conclusion".*?</form>', html, re.S).group(0)
    assert not re.search(r'<select name="(toucher|regarder)_', conclusion)
    for nom in ("toucher_CMP", "toucher_FDS", "regarder_EVA", "regarder_VEV"):
        boutons = re.findall(rf'<input type="radio" name="{nom}" value="[^"]+" required>', conclusion)
        assert len(boutons) >= 2, nom
    # chaque organe est un groupe nommé (lecteur d'écran)
    assert re.search(r'<fieldset class="choix-organe">\s*<legend', conclusion)


def test_le_releve_en_boutons_est_toujours_note(client):
    """Même noms de champs qu'avant : la notation de la tournée ne change pas."""
    m = jouer(client, "N0")
    from enquetes.services import champs_tournee
    assert "toucher_CMP" in champs_tournee(m) and "regarder_EVA" in champs_tournee(m)
    assert Manche.objects.filter(pk=m.pk).exists()


def test_la_fiche_fait_travailler_la_memoire_avant_de_donner_la_reponse(client):
    """Récupération active : chaque notion se lit d'abord par son titre (l'élève se la rappelle, puis ouvre) ;
    l'idée reçue est posée en « vrai ou faux », la correction s'ouvre sur demande. Le texte reste dans la page.
    N0 (fiche NORMAL) a toujours des notions : le contrôle n'est jamais sauté."""
    from enquetes.logique.notation import ACTION_AUCUNE
    from enquetes.presentation import fiche
    m = jouer(client, "N0")
    client.post(reverse("reponse", args=[m.pk]), {"defaut": "NORMAL", "action": ACTION_AUCUNE})
    html = client.get(reverse("resultat", args=[m.pk])).content.decode()
    f = fiche("NORMAL")
    assert f["notions"], "la fiche NORMAL doit porter des notions à retenir"
    notions = re.search(r'<section class="fiche-bloc fiche-notions">.*?</section>', html, re.S).group(0)
    assert notions.count('<details class="notion">') == len(f["notions"])
    assert "Rappelez-vous" in notions and "<details class=\"notion\" open" not in notions  # fermées au départ
    for n in f["notions"]:
        assert n["titre"] in notions  # le titre reste visible, la réponse est dans la page
    idee = re.search(r'<section class="fiche-bloc fiche-idee">.*?</section>', html, re.S).group(0)
    assert "<details" in idee and "Vrai ou faux" in idee and f["correction"][:30] in idee
