"""US-H3.24 (PRD-8.9, P-25) : temps virtuel du technicien (G33, 08/12/2026, durées provisoires).

- CA : durées par geste dans regles_jeu.json, sourcées ; remplacent les points dans les paires et l'examen ;
  étoiles sur justesse + temps virtuel.
- Regarder 1 min, toucher 2 min, pince (température, courant, tension) 3 min par voie, première pression :
  raccorder et purger le manifold, puis chaque pression suivante 1 min ; une voie déjà relevée ne coûte rien.
- Durées « à valider par l'encadreur » (estimation provisoire)."""
import pytest
from django.urls import reverse

from enquetes import donnees
from enquetes.logique.notation import EtatEnquete, Indice, noter_manche, ouvrir_indice
from enquetes.logique.temps_virtuel import budget, cout_indice
from enquetes.models import Manche

from .test_vues import _connecte, jouer

TV = {"budget_min": 60, "regarder_min": 1, "toucher_min": 2, "pince_min": 3, "raccordement_min": 10,
      "pression_min": 1, "seuil_2_min": 35, "seuil_3_min": 20}
REGLES = {"temps_virtuel": TV, "budget_points": 100, "cout_par_famille": {"visuel": 8, "toucher": 8, "mesure": 5},
          "bareme_etoiles": {"seuil_2": 60, "seuil_3": 85}, "temps_cible_s": 180}


def _ouvrir(indices):
    etat = EtatEnquete("F1", (), (), budget(REGLES))
    for i in indices:
        ok, etat = ouvrir_indice(etat, i, REGLES)
        assert ok
    return etat


def test_regarder_et_toucher():
    assert cout_indice((), Indice("visuel", "EVA"), REGLES) == 1
    assert cout_indice((), Indice("toucher", "FDS"), REGLES) == 2


def test_la_premiere_pression_coute_le_raccordement_les_suivantes_une_minute():
    assert cout_indice((), Indice("mesure", "BP"), REGLES) == 10
    assert cout_indice((Indice("mesure", "BP"),), Indice("mesure", "HP"), REGLES) == 1


def test_une_grandeur_calculee_ne_coute_que_les_voies_nouvelles():
    assert cout_indice((), Indice("mesure", "SH"), REGLES) == 10 + 3  # manifold + pince T_ASP
    deja = (Indice("mesure", "BP"),)
    assert cout_indice(deja, Indice("mesure", "SH"), REGLES) == 3
    assert cout_indice((Indice("mesure", "SH"),), Indice("mesure", "BP"), REGLES) == 0  # P_BP déjà lue
    assert cout_indice((), Indice("mesure", "I_CMP"), REGLES) == 3


def test_le_budget_limite_l_enquete():
    etat = EtatEnquete("F1", (), (), 2)
    ok, apres = ouvrir_indice(etat, Indice("mesure", "BP"), REGLES)
    assert not ok and apres == etat


def test_etoiles_sur_justesse_et_temps_virtuel():
    action = "Rechercher la fuite (detecteur, eau savonneuse)"
    catalogue = {"defauts": [{"code": "F1", "actions_depannage": [action]}]}
    rapide = _ouvrir([Indice("toucher", "FDS"), Indice("visuel", "EVA")])  # 3 min
    assert noter_manche(rapide, "F1", action, 60, REGLES, catalogue).etoiles == 3
    moyen = _ouvrir([Indice("mesure", "SC"), Indice("mesure", "SH"), Indice("mesure", "APP_CD"), Indice("toucher", "FDS")])
    n = noter_manche(moyen, "F1", action, 60, REGLES, catalogue)
    assert n.minutes == (10 + 3) + (1 + 3) + 3 + 2 and n.etoiles == 2  # SC : HP + T_LIQ ; SH : BP + T_ASP
    lent = _ouvrir([Indice("mesure", g) for g in ("SC", "SH", "APP_CD", "DT_REF", "I_CMP", "I_VEV", "T_AMB", "U_SEC")]
                   + [Indice("toucher", o) for o in ("FDS", "CMP", "CDS")])
    assert noter_manche(lent, "F1", action, 60, REGLES, catalogue).etoiles == 1
    assert noter_manche(rapide, "F6", action, 60, REGLES, catalogue).etoiles == 0


def test_les_durees_sont_dans_regles_jeu_et_sourcees():
    tv = donnees.regles()["temps_virtuel"]
    for k in TV:
        assert tv[k] > 0
    assert tv["source"] and tv["valide_encadreur"] is False
    assert tv["seuil_3_min"] < tv["seuil_2_min"] <= tv["budget_min"]


# ------------------------------------------------------------------ vues
@pytest.mark.django_db
def test_en_paire_l_indice_coute_des_minutes_et_la_jauge_les_compte(client):
    client = _connecte(client)
    m = jouer(client, "P1")
    client.post(reverse("indice", args=[m.pk]), {"famille": "mesure", "cible": "BP"})
    m = Manche.objects.get(pk=m.pk)
    assert m.indices.get().cout == donnees.regles()["temps_virtuel"]["raccordement_min"]
    html = client.get(reverse("manche", args=[m.pk])).content.decode()
    assert "10 min sur le terrain" in html and " pts" not in html


@pytest.mark.django_db
def test_le_resultat_parle_en_minutes(client):
    client = _connecte(client)
    m = jouer(client, "P1")
    client.post(reverse("indice", args=[m.pk]), {"famille": "toucher", "cible": "FDS"})
    from enquetes.services import enquete
    cas = enquete(m).tiree.diagnostic_attendu
    client.post(reverse("reponse", args=[m.pk]), {"defaut": cas, "action": "x"})
    html = client.get(reverse("resultat", args=[m.pk])).content.decode()
    assert "2 min sur le terrain" in html and "% des points" not in html


def test_tant_que_les_durees_ne_sont_pas_relues_le_bandeau_reste(monkeypatch):
    from enquetes import presentation
    assert donnees.regles()["temps_virtuel"]["valide_encadreur"] is False
    assert presentation.contenu_a_valider() is True


@pytest.mark.django_db
def test_le_courant_compresseur_s_annonce_en_amperes(client):
    """Défaut relevé le 09/12/2026 : l'annonce sous la figure donnait le courant rapporté au nominal
    (0,71 A) au lieu du courant lu à la pince (2,12 A)."""
    m = jouer(_connecte(client, "pince"), "P1")
    r = client.post(reverse("indice", args=[m.pk]), {"famille": "mesure", "cible": "I_CMP"}, HTTP_HX_REQUEST="true")
    from enquetes import services
    from enquetes.textes import formater
    e = services.enquete(m)
    ampere = formater(e.tiree.grandeurs["I_CMP"] * donnees.catalogue()["moteur"]["courant_nominal_a"], 2)
    assert f"Courant compresseur : {ampere} A" in r.content.decode()
