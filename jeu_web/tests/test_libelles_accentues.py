"""US-H3.18 (PRD-8.9, P-13) : libellés français accentués.

Le firmware écrit son catalogue sans accents (modele.cpp, depannage.cpp) et le jeu ne modifie pas le firmware (DoD
PRD-8.7, point 5). Décision : table d'affichage à empreinte, comme catalogue_en.json — donnees/catalogue_fr.json
porte, pour chaque défaut, les mêmes textes accentués et l'empreinte du texte firmware :
- le test échoue si le texte firmware change (empreinte périmée) ;
- une fois les accents retirés, chaque texte affiché est identique au firmware : seuls les accents changent ;
- les réponses enregistrées et la notation gardent le texte du firmware (valeur des boutons inchangée)."""
import html
import re
import unicodedata

import pytest
from django.urls import reverse

from enquetes import donnees, textes
from enquetes.services import enquete

from .test_vues import _connecte, jouer

CHAMPS = ("libelle", "causes", "consequences", "actions_depannage")


def _sans_accents(s: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFD", s) if unicodedata.category(c) != "Mn")


def test_chaque_defaut_a_son_affichage_accentue_a_jour():
    fr = donnees.catalogue_fr()
    perimes = [d["code"] for d in donnees.catalogue()["defauts"]
               if fr.get(d["code"], {}).get("empreinte") != textes.empreinte_defaut(d)]
    assert perimes == [], f"Texte firmware modifié : mettre à jour catalogue_fr.json pour {perimes}"


@pytest.mark.parametrize("champ", CHAMPS)
def test_seuls_les_accents_different_du_firmware(champ):
    fr = donnees.catalogue_fr()
    for d in donnees.catalogue()["defauts"]:
        affiche, firmware = fr[d["code"]][champ], d[champ]
        if isinstance(firmware, list):
            assert len(affiche) == len(firmware), d["code"]
            paires = zip(affiche, firmware)
        else:
            paires = [(affiche, firmware)]
        for a, f in paires:
            assert _sans_accents(a) == f, (d["code"], champ, a)


def test_l_affichage_accentue_ajoute_vraiment_des_accents():
    fr = donnees.catalogue_fr()
    assert fr["F4"]["libelle"] == "Évaporateur givré ou encrassé"
    assert fr["F1"]["actions_depannage"][3] == "Recharger en R404A à la masse"


def test_en_francais_le_texte_affiche_est_accentue():
    from django.utils import translation
    with translation.override("fr"):
        assert textes.libelle_cas("F5") == "F5 : Ventilateur évaporateur HS"
        assert textes.actions_affichees("F1")[1] == "Réparer"
    with translation.override("en"):
        assert textes.libelle_cas("F5") == "F5: Evaporator fan failed"


@pytest.mark.django_db
def test_la_conclusion_affiche_l_accent_mais_repond_avec_le_texte_du_firmware(client):
    client = _connecte(client)
    m = jouer(client, "P1")
    page = client.get(reverse("manche", args=[m.pk])).content.decode()
    assert "Capillaire obstrué (mauvaise détente)" in html.unescape(page)  # P1 : F1 ou F6
    assert "Capillaire obstrue (mauvaise detente)" not in html.unescape(page)
    cas = enquete(m).tiree.diagnostic_attendu
    action = donnees.defaut(cas)["actions_depannage"][0]  # valeur postée = texte firmware
    client.post(reverse("reponse", args=[m.pk]), {"defaut": cas, "action": action})
    m.refresh_from_db()
    assert m.action_choisie == action and m.etoiles >= 1
    res = client.get(reverse("resultat", args=[m.pk])).content.decode()
    titre = re.search(r'<h1 id="titre-resultat">(.*?)</h1>', res, re.S).group(1)
    assert html.unescape(titre).strip().endswith(donnees.catalogue_fr()[cas]["libelle"])
