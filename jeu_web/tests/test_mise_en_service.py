"""US-H4.3 (PRD-8.9, P-21) : jeu « Mise en service », distinct, qui réutilise le moteur d'intervention (US-H3.11).

- Procédure : manifold, étanchéité sous azote, vide, charge à la masse, mise en route, tournée de contrôle, dépose.
- Les gestes du catalogue (tirer au vide, recharger à la masse) sont référencés par rang, jamais recopiés (NJ13).
- Ordre strict ; une erreur = une étoile (`intervention.cout_erreur`) ; gestes rédigés « à valider par l'encadreur »."""
import pytest
from django.urls import reverse

from enquetes import donnees
from enquetes.logique.mise_en_service import gestes_melanges, procedure_mes
from enquetes.models import PartieMES

from .test_vues import _connecte


def _proc():
    return procedure_mes(donnees.mise_en_service(), donnees.catalogue())


def test_la_procedure_reprend_les_gestes_du_catalogue_sans_les_recopier():
    proc = _proc()
    f1 = next(d for d in donnees.catalogue()["defauts"] if d["code"] == "F1")["actions_depannage"]
    codes = [g.code for g in proc]
    assert codes == ["RACCORDER_MANIFOLD", "ESSAI_AZOTE", "F1_ACTION_2", "F1_ACTION_3",
                     "METTRE_EN_ROUTE", "TOURNEE_CONTROLE", "DEPOSER_MANIFOLD"]
    assert [g.libelle for g in proc if g.du_catalogue] == f1[2:4]
    from pathlib import Path
    from django.conf import settings
    brut = (Path(settings.JEU_DONNEES) / "mise_en_service.json").read_text(encoding="utf-8")
    assert f1[2] not in brut and f1[3] not in brut


def test_un_rang_inexistant_est_refuse():
    faux = {**donnees.mise_en_service(), "gestes": [{"defaut": "F1", "catalogue": 9, "explication_erreur": "x"}]}
    with pytest.raises(ValueError):
        procedure_mes(faux, donnees.catalogue())


def test_gestes_melanges_deterministes_et_complets():
    proc = _proc()
    assert gestes_melanges(proc, 11) == gestes_melanges(proc, 11)
    assert sorted(g.code for g in gestes_melanges(proc, 11)) == sorted(g.code for g in proc)
    assert any(gestes_melanges(proc, g) != list(proc) for g in range(1, 20))  # l'ordre n'est pas révélé


def test_contenu_redige_a_valider():
    assert donnees.mise_en_service()["valide_encadreur"] is False
    from enquetes import presentation
    assert presentation.contenu_a_valider() is True


# ------------------------------------------------------------------ vues
def _partie(client):
    assert client.post(reverse("mes_demarrer")).status_code == 302
    return PartieMES.objects.latest("debut")


def _jouer(client, p, code):
    return client.post(reverse("mes_partie", args=[p.pk]), {"geste": code, "rang": len(PartieMES.objects.get(pk=p.pk).faits)})


@pytest.mark.django_db
def test_procedure_parfaite_trois_etoiles(client):
    client = _connecte(client)
    p = _partie(client)
    for g in _proc():
        _jouer(client, p, g.code)
    p.refresh_from_db()
    assert p.fin is not None and p.erreurs == 0 and p.etoiles == 3


@pytest.mark.django_db
def test_charger_avant_le_vide_est_refuse_et_explique(client):
    client = _connecte(client)
    p = _partie(client)
    for code in ("RACCORDER_MANIFOLD", "ESSAI_AZOTE"):
        _jouer(client, p, code)
    _jouer(client, p, "F1_ACTION_3")
    p.refresh_from_db()
    assert p.faits == ["RACCORDER_MANIFOLD", "ESSAI_AZOTE"] and p.erreurs == 1
    html = client.get(reverse("mes_partie", args=[p.pk])).content.decode()
    assert "humidité et incondensables" in html and 'data-juste="non"' in html
    for g in _proc()[2:]:
        _jouer(client, p, g.code)
    p.refresh_from_db()
    assert p.etoiles == 2


@pytest.mark.django_db
def test_double_appui_ne_compte_pas_deux_fois(client):
    client = _connecte(client)
    p = _partie(client)
    for _ in range(2):
        client.post(reverse("mes_partie", args=[p.pk]), {"geste": "ESSAI_AZOTE", "rang": 0})
    p.refresh_from_db()
    assert p.erreurs == 1


@pytest.mark.django_db
def test_page_et_catalogue(client):
    client = _connecte(client)
    accueil = client.get(reverse("accueil")).content.decode()
    accueil = client.get(reverse("quiz")).content.decode()  # G39 : quiz regroupés
    assert 'data-quiz="mes"' in accueil and reverse("mes") in accueil
    p = _partie(client)
    html = client.get(reverse("mes_partie", args=[p.pk])).content.decode()
    assert "Tirer au vide" in html and "Recharger en R404A à la masse" in html  # libellés accentués à l'affichage
    jeu = html.split('id="mes"', 1)[1].split("</section>", 1)[0]  # aucun terme interne à l'écran
    assert "CF-DDF" not in jeu and "catalogue" not in jeu.lower()


@pytest.mark.django_db
def test_partie_d_un_autre_eleve_introuvable(client):
    from django.contrib.auth import get_user_model
    autre = get_user_model().objects.create_user("autre_eleve_mes", email="autre_eleve_mes@exemple.cm", password="givre-capillaire-2026")
    p = PartieMES.objects.create(utilisateur=autre, graine=3)
    client = _connecte(client)
    assert client.get(reverse("mes_partie", args=[p.pk])).status_code == 404


def test_la_traduction_anglaise_suit_le_francais():
    from enquetes.presentation import empreinte_mes
    fr, en = donnees.mise_en_service(), donnees.mise_en_service_en()
    assert en["empreinte"] == empreinte_mes(fr) and len(en["gestes"]) == len(fr["gestes"])
    for g_fr, g_en in zip(fr["gestes"], en["gestes"]):
        assert ("libelle" in g_fr) == ("libelle" in g_en) and g_en["explication_erreur"]


@pytest.mark.django_db
def test_en_anglais_aucun_geste_en_francais(client):
    client = _connecte(client)
    p = _partie(client)
    client.post(reverse("mes_partie", args=[p.pk]), {"geste": "ESSAI_AZOTE", "rang": 0})
    client.post(reverse("set_language"), {"language": "en", "next": "/"})
    html = client.get(reverse("mes_partie", args=[p.pk])).content.decode()
    jeu = html.split('id="mes"', 1)[1].split("</section>", 1)[0]
    assert "Pressurise the circuit" in jeu and "azote" not in jeu
