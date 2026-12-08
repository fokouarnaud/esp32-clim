"""US-H4.6 (PRD-8.9, P-31, priorité C, G37) : jeu « Pose du boîtier », procédure ordonnée sur le moteur
d'intervention, comme la Mise en service (US-H4.3) ; gestes rédigés, sourcés, à valider par l'encadreur."""
import pytest
from django.urls import reverse

from enquetes import donnees
from enquetes.logique.mise_en_service import procedure_mes
from enquetes.models import PartieMES

from .test_vues import _connecte

ORDRE = ["CONSIGNER", "FIXER_BOITIER", "POSER_CAPTEURS", "CABLER_RELAIS", "FAIRE_VALIDER",
         "REMETTRE_TENSION", "VERIFIER_SECURITE_POSITIVE", "LANCER_APPRENTISSAGE"]


def _proc():
    return procedure_mes(donnees.montage(), donnees.catalogue())


def test_procedure_dans_l_ordre_du_terrain():
    assert [g.code for g in _proc()] == ORDRE


def test_donnees_sourcees_a_valider_et_traduites():
    fr, en = donnees.montage(), donnees.montage_en()
    assert fr["source"] and fr["valide_encadreur"] is False
    from enquetes.presentation import empreinte_mes
    assert en["empreinte"] == empreinte_mes(fr) and len(en["gestes"]) == len(fr["gestes"])
    for g in en["gestes"]:
        assert g["libelle"] and g["explication_erreur"]
    texte = str(fr).lower() + str(en).lower()
    assert "cf-ddf" not in texte and "firmware" not in texte


def test_tant_que_la_pose_n_est_pas_relue_le_bandeau_reste():
    from enquetes import presentation
    assert presentation.contenu_a_valider() is True


# ------------------------------------------------------------------ vues
def _partie(client):
    assert client.post(reverse("montage_demarrer")).status_code == 302
    p = PartieMES.objects.latest("debut")
    assert p.jeu == "montage"
    return p


@pytest.mark.django_db
def test_une_pose_complete_dans_l_ordre_donne_trois_etoiles(client):
    client = _connecte(client)
    p = _partie(client)
    for k, code in enumerate(ORDRE):
        client.post(reverse("montage_partie", args=[p.pk]), {"geste": code, "rang": k})
    p.refresh_from_db()
    assert p.fin is not None and p.erreurs == 0 and p.etoiles == 3
    html = client.get(reverse("montage_partie", args=[p.pk])).content.decode()
    assert "Boîtier posé" in html and reverse("montage_demarrer") in html


@pytest.mark.django_db
def test_remettre_sous_tension_avant_la_validation_est_refuse_et_explique(client):
    client = _connecte(client)
    p = _partie(client)
    for k, code in enumerate(ORDRE[:4]):
        client.post(reverse("montage_partie", args=[p.pk]), {"geste": code, "rang": k})
    client.post(reverse("montage_partie", args=[p.pk]), {"geste": "REMETTRE_TENSION", "rang": 4})
    p.refresh_from_db()
    assert p.erreurs == 1 and len(p.faits) == 4
    html = client.get(reverse("montage_partie", args=[p.pk])).content.decode()
    geste = next(g for g in donnees.montage()["gestes"] if g["code"] == "REMETTRE_TENSION")
    assert geste["explication_erreur"].replace("'", "&#x27;")[:40] in html


@pytest.mark.django_db
def test_les_deux_jeux_restent_separes(client):
    client = _connecte(client)
    p = _partie(client)
    assert client.get(reverse("mes_partie", args=[p.pk])).status_code == 404  # une pose ne s'ouvre pas en mise en service
    client.post(reverse("mes_demarrer"))
    m = PartieMES.objects.latest("debut")
    assert m.jeu == "mes" and client.get(reverse("montage_partie", args=[m.pk])).status_code == 404


@pytest.mark.django_db
def test_la_partie_d_un_autre_eleve_est_introuvable(client):
    from django.contrib.auth import get_user_model
    autre = get_user_model().objects.create_user("autre_pose", email="autre_pose@exemple.cm", password="givre-capillaire-2026")
    p = PartieMES.objects.create(utilisateur=autre, graine=5, jeu="montage")
    assert _connecte(client).get(reverse("montage_partie", args=[p.pk])).status_code == 404


@pytest.mark.django_db
def test_le_catalogue_presente_le_jeu(client):
    client = _connecte(client)
    html = client.get(reverse("accueil")).content.decode()
    html = client.get(reverse("quiz")).content.decode()  # G39 : quiz regroupés
    assert 'data-quiz="montage"' in html and reverse("montage") in html
    assert "Pose du boîtier" in client.get(reverse("montage")).content.decode()
