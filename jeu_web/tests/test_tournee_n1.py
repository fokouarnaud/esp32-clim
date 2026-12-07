"""N1 « tournée sur panne » (G24) : la tournée de N0 sur une armoire en F1, plus « comparer au sain ».

L'élève mesure (manifold, pinces, pince ampèremétrique), consulte l'appli P/T, touche, regarde, calcule, puis compare
chaque grandeur à la fiche de mise en service (↑ / = / ↓). Attendus : grandeurs de la série, codage du moteur
(coderSymptome) et état de la figure ; rien n'est donné avant la réponse."""
import re

from tests.aide_tournee import formulaires_tournee, pages_tournee, tournee_entiere  # US-H3.15
import pytest
from django.contrib.auth import get_user_model
from django.urls import reverse

from enquetes import donnees
from enquetes.logique.atelier import corriger_comparaison, etoiles_atelier
from enquetes.logique.modele import valider_regles
from enquetes.models import Manche, ResultatNiveau
from enquetes.services import enquete

HTMX = {"HTTP_HX_REQUEST": "true"}
COMPARER = ("BP", "HP", "SH", "SC", "I_CMP")
# Ce que l'élève doit sentir et voir sur une armoire en manque de fluide (état de la figure F1).
RELEVE_F1 = {"toucher_CMP": "tiede", "toucher_CDS": "tiede", "toucher_FDS": "tiede", "toucher_ASP": "tiede",
             "regarder_EVA": "entree", "regarder_VCD": "marche", "regarder_VEV": "marche"}


@pytest.fixture
def eleve(client):
    u = get_user_model().objects.create_user("tournee", email="tournee@exemple.cm", password="givre-capillaire-2026")
    ResultatNiveau.objects.create(utilisateur=u, niveau_code="N0", meilleures_etoiles=3, tentatives=1,
                                  derniere_date="2026-12-05")
    client.force_login(u)
    return u


def _n1(client):
    assert client.post(reverse("jouer", args=["N1"])).status_code == 302
    return Manche.objects.latest("debut")


def _geste(client, m, famille, cible):
    assert client.post(reverse("indice", args=[m.pk]), {"famille": famille, "cible": cible}, **HTMX).status_code == 200


def _tournee_complete(client, m):
    t = enquete(m).tiree
    for v in ("P_BP", "P_HP", "T_ASP", "T_LIQ", "I_CMP"):
        _geste(client, m, "mesure", v)
    for o in ("CMP", "CDS", "FDS", "ASP"):
        _geste(client, m, "toucher", o)
    for o in ("EVA", "VCD", "VEV"):
        _geste(client, m, "visuel", o)
    for cote, voie in (("rosee", "P_BP"), ("bulle", "P_HP")):
        client.post(reverse("appli_pt", args=[m.pk]), {"fluide": "R404A", "cote": cote, "pression": f"{t.voies[voie]:.2f}"}, **HTMX)
    return t


def _reponse(t, **autres):
    calculs = {"tsat_evap": f"{t.grandeurs['BP']:.1f}", "tsat_cond": f"{t.grandeurs['HP']:.1f}",
               "sh": f"{t.grandeurs['SH']:.1f}", "sc": f"{t.grandeurs['SC']:.1f}"}
    comparer = {"comparer_BP": "B", "comparer_HP": "B", "comparer_SH": "H", "comparer_SC": "B", "comparer_I_CMP": "B"}
    return {**calculs, **RELEVE_F1, **comparer, "defaut": "F1", "action": donnees.defaut("F1")["actions_depannage"][0], **autres}


# ------------------------------------------------------------------ règles et logique pure
def test_les_niveaux_en_tournee_et_les_grandeurs_a_comparer_sont_dans_les_regles():
    a = donnees.regles()["atelier"]
    assert a["niveaux_tournee"][:2] == ["N0", "N1"] and a["comparer"]["N1"] == list(COMPARER)
    for cle, mauvais in (("niveaux_tournee", ["N0", "Z9"]), ("comparer", {"N1": ["BP", "XX"]}), ("comparer", {"N1": []})):
        r = donnees.regles()
        r = {**r, "atelier": {**r["atelier"], cle: mauvais}}
        assert any("atelier" in e for e in valider_regles(r))
    assert valider_regles(donnees.regles()) == []


@pytest.mark.parametrize("justes, total, ok, etoiles", [
    (7, 7, True, 3), (6, 7, True, 2), (5, 7, True, 2), (4, 7, True, 1), (1, 7, True, 1), (0, 7, True, 0),
    (7, 7, False, 1), (6, 6, True, 3), (4, 6, True, 2), (3, 6, True, 1)])
def test_le_bareme_de_la_tournee_suit_le_nombre_de_competences(justes, total, ok, etoiles):
    assert etoiles_atelier(justes, ok, total) == etoiles


def test_comparer_exige_chaque_tendance_et_les_mesures_qui_la_fondent():
    attendu = {"BP": "B", "HP": "B", "SH": "H", "SC": "B", "I_CMP": "B"}
    toutes = {"P_BP", "P_HP", "T_ASP", "T_LIQ", "I_CMP"}
    saisies = {f"comparer_{g}": v for g, v in attendu.items()}
    assert corriger_comparaison(saisies, attendu, toutes).juste
    assert not corriger_comparaison({**saisies, "comparer_SC": "H"}, attendu, toutes).juste
    pts = corriger_comparaison(saisies, attendu, toutes - {"I_CMP"})
    assert not pts.juste and [p.fait for p in pts.points] == [True, True, True, True, False]
    assert not corriger_comparaison(saisies, attendu, toutes - {"T_ASP"}).juste  # SH dépend de T_ASP


# ------------------------------------------------------------------ page
@pytest.mark.django_db
def test_n1_est_une_tournee_avec_fiche_de_mise_en_service_sans_rien_reveler(client, eleve):
    m = _n1(client)
    html = tournee_entiere(client, m, jusqu_a="comparer")  # US-H3.15
    assert "Tournée du technicien" in html and "100 / 100" not in html and f"graine {m.graine}" not in html
    for code in ("P_BP", "P_HP", "T_ASP", "T_LIQ", "I_CMP"):
        assert f'data-cible="{code}"' in html
    assert 'data-cible="SH"' not in html and 'id="contenu-courbe"' not in html
    fiche = re.search(r'<section class="mise-en-service".*?</section>', html, re.S)
    assert fiche, "fiche de mise en service absente"
    for valeur in ("-30,0", "42,0", "8,0", "4,0", "3,00 A"):
        assert valeur in fiche.group(0), valeur
    for g in COMPARER:
        assert f'name="comparer_{g}"' in html
    t = enquete(m).tiree
    assert f"{t.voies['I_CMP']:.2f}".replace(".", ",") not in html  # pas encore mesuré
    assert "↑ au-dessus de la normale" not in html  # aucune tendance donnée


@pytest.mark.django_db
def test_mesurer_au_manifold_et_a_la_pince_est_gratuit_et_donne_le_releve_brut(client, eleve):
    m = _n1(client)
    t = enquete(m).tiree
    r = client.post(reverse("indice", args=[m.pk]), {"famille": "mesure", "cible": "I_CMP"}, **HTMX).content.decode()
    assert f"{t.voies['I_CMP']:.2f}".replace(".", ",") in r and " A" in r
    assert "↓" not in r and m.indices.get().cout == 0


# ------------------------------------------------------------------ notation
@pytest.mark.django_db
def test_n1_tout_juste_donne_3_etoiles_et_debloque_n2(client, eleve):
    m = _n1(client)
    t = _tournee_complete(client, m)
    assert client.post(reverse("reponse", args=[m.pk]), _reponse(t)).status_code == 302
    m.refresh_from_db()
    assert m.etoiles == 3 and m.calculs["saisies"]["comparer_SH"] == "H"
    assert ResultatNiveau.objects.get(utilisateur=eleve, niveau_code="N1").meilleures_etoiles == 3
    assert client.post(reverse("jouer", args=["N2"])).status_code == 302


@pytest.mark.django_db
def test_n1_a_l_aveugle_ne_rapporte_rien_meme_avec_le_bon_defaut(client, eleve):
    m = _n1(client)
    client.post(reverse("reponse", args=[m.pk]), {"defaut": "F1", "action": donnees.defaut("F1")["actions_depannage"][0]})
    m.refresh_from_db()
    assert m.etoiles == 0


@pytest.mark.django_db
def test_une_tendance_fausse_coute_une_competence(client, eleve):
    m = _n1(client)
    t = _tournee_complete(client, m)
    client.post(reverse("reponse", args=[m.pk]), _reponse(t, comparer_SC="H"))  # l'idée reçue « SC élevé en F1 »
    m.refresh_from_db()
    assert m.etoiles == 2


@pytest.mark.django_db
def test_tout_juste_mais_mauvais_defaut_ou_mauvaise_action_plafonne_a_une_etoile(client, eleve):
    m = _n1(client)
    t = _tournee_complete(client, m)
    client.post(reverse("reponse", args=[m.pk]), _reponse(t, defaut="F6"))
    m.refresh_from_db()
    assert m.etoiles == 1


# ------------------------------------------------------------------ correction
@pytest.mark.django_db
def test_la_correction_compare_au_sain_et_explique_selon_la_tendance(client, eleve):
    m = _n1(client)
    t = _tournee_complete(client, m)
    client.post(reverse("reponse", args=[m.pk]), _reponse(t, comparer_SC="H"))
    html = client.get(reverse("resultat", args=[m.pk])).content.decode()
    assert "Comparer à la mise en service" in html and "compétences sur 7" in html
    assert "le liquide a fini de bouillir tôt" in html          # SH ↑
    assert "plus de réserve de liquide" in html                 # SC ↓
    assert "tout le liquide a bouilli juste avant la sortie" not in html  # texte du cycle sain
    assert 'class="cycle"' in html
