"""Tournées sur panne N1–N10 (G25) : la trousse commune, puis les gestes propres à chaque défaut.

Attendus écrits ici à la main = ce que le joueur doit trouver (état de la figure, codage du moteur sur les séries) :
si l'un change dans le firmware ou la figure, ces tests le signalent."""
from tests.aide_tournee import formulaires_tournee, pages_tournee, tournee_entiere  # US-H3.15
import pytest
from django.contrib.auth import get_user_model
from django.urls import reverse

from enquetes import donnees
from enquetes.logique.modele import NIVEAUX, valider_regles
from enquetes.models import Manche, ResultatNiveau
from enquetes.services import enquete

HTMX = {"HTTP_HX_REQUEST": "true"}
TROUSSE = ("P_BP", "P_HP", "T_ASP", "T_LIQ", "T_REF", "T_ACO", "T_AMB", "I_CMP", "I_VEV", "U_SEC", "CFDDF")
COMPARER = {
    "N1": {"BP": "B", "HP": "B", "SH": "H", "SC": "B", "I_CMP": "B"},
    "N2": {"BP": "H", "HP": "H", "SH": "B", "SC": "H", "I_CMP": "H"},
    "N3": {"BP": "H", "HP": "H", "APP_CD": "H", "DT_REF": "H", "I_CMP": "H"},
    "N4": {"BP": "B", "SH": "B", "I_VEV": "N", "T_AMB": "H"},
    "N5": {"BP": "B", "SH": "B", "I_VEV": "B", "T_AMB": "H"},
    "N6": {"BP": "B", "SH": "H", "SC": "H", "I_CMP": "B"},
    "N7": {"BP": "H", "HP": "B", "SC": "B", "DT_REF": "H", "I_CMP": "B"},
    "N8": {"BP": "H", "SH": "H", "T_AMB": "H"},
    "N9": {"U_SEC": "B", "I_CMP": "H"},
    "N10": {"BP": "N", "HP": "N", "SH": "N", "SC": "N"},  # G26 : circuit sain, seul le transmetteur est muet
}
_SAIN = {"toucher_CMP": "chaud", "toucher_CDS": "chaud", "toucher_FDS": "tiede", "toucher_ASP": "froid",
         "regarder_EVA": "leger", "regarder_VCD": "marche", "regarder_VEV": "marche"}
RELEVE = {
    "N1": {"toucher_CMP": "tiede", "toucher_CDS": "tiede", "toucher_ASP": "tiede", "regarder_EVA": "entree"},
    "N2": {"toucher_ASP": "glace"},
    "N3": {"regarder_CDS": "encrasse"},
    "N4": {"regarder_EVA": "total"},
    "N5": {"regarder_EVA": "total", "regarder_VEV": "arret"},
    "N6": {"toucher_FDS": "glace", "toucher_CAP": "glace", "toucher_ASP": "tiede", "regarder_EVA": "entree"},
    "N7": {"toucher_CDS": "tiede"},
    "N8": {"regarder_EVA": "total", "regarder_PORTE": "ouverte"},
    "N9": {},
    "N10": {},
}
PANNES = [f"N{k}" for k in range(1, 11)]


@pytest.fixture
def eleve(client):
    u = get_user_model().objects.create_user("panne", email="panne@exemple.cm", password="givre-capillaire-2026")
    for n in NIVEAUX:  # tous les niveaux ouverts : on teste chaque tournée
        ResultatNiveau.objects.create(utilisateur=u, niveau_code=n.code, meilleures_etoiles=3, tentatives=1,
                                      derniere_date="2026-12-05")
    client.force_login(u)
    return u


def _jouer(client, code):
    assert client.post(reverse("jouer", args=[code])).status_code == 302
    return Manche.objects.latest("debut")


def _geste(client, m, famille, cible, statut=200):
    assert client.post(reverse("indice", args=[m.pk]), {"famille": famille, "cible": cible}, **HTMX).status_code == statut


def _circuit(t):
    """Ce que mesurent les instruments du technicien : en F10 le circuit est sain (scenario.cpp), la série NORMAL au
    même instant donne les valeurs que le transmetteur muet ne donne plus (G26)."""
    if not t.invalides:
        return t.voies, t.grandeurs
    series, _ = donnees.series()
    normal = next(s for s in series if s.scenario_code == "NORMAL")
    e = next(x for x in normal.echantillons if x.t == t.instant_t)
    return e.v, e.g


def _tournee(client, m, code, sauf=()):
    t = enquete(m).tiree
    voies, _ = _circuit(t)
    releve = {**_SAIN, **RELEVE[code]}
    for v in TROUSSE:
        if v not in sauf:
            _geste(client, m, "mesure", v)
    for champ in releve:
        famille, organe = champ.split("_", 1)
        _geste(client, m, "toucher" if famille == "toucher" else "visuel", organe)
    for cote, voie in (("rosee", "P_BP"), ("bulle", "P_HP")):
        client.post(reverse("appli_pt", args=[m.pk]), {"fluide": "R404A", "cote": cote, "pression": f"{voies[voie]:.2f}"}, **HTMX)
    return t, releve


def _reponse(t, code, releve, **autres):
    _, grandeurs = _circuit(t)

    def val(g):
        return f"{grandeurs[g]:.1f}"
    cas = t.diagnostic_attendu
    return {"tsat_evap": val("BP"), "tsat_cond": val("HP"), "sh": val("SH"), "sc": val("SC"), **releve,
            **{f"comparer_{g}": v for g, v in COMPARER[code].items()},
            "defaut": cas, "action": donnees.defaut(cas)["actions_depannage"][0], **autres}


# ------------------------------------------------------------------ règles
def test_les_regles_listent_les_tournees_et_les_gestes_de_chaque_niveau():
    a = donnees.regles()["atelier"]
    assert a["niveaux_tournee"] == ["N0", *PANNES]
    assert {n: list(g) for n, g in COMPARER.items()} == a["comparer"]
    assert a["gestes_niveau"] == {"N3": {"regarder": ["CDS"]}, "N6": {"toucher": ["CAP"]}, "N8": {"regarder": ["PORTE"]}}
    assert valider_regles(donnees.regles()) == []
    for casse in ({**a, "comparer": {"N1": ["XX"]}}, {**a, "comparer": {"Z9": ["BP"]}},
                  {**a, "gestes_niveau": {"N3": {"regarder": ["MANIFOLD"]}}}, {**a, "gestes_niveau": {"N3": {"sentir": ["CDS"]}}}):
        assert any("atelier" in e for e in valider_regles({**donnees.regles(), "atelier": casse}))


# ------------------------------------------------------------------ pages
@pytest.mark.django_db
@pytest.mark.parametrize("code", PANNES)
def test_chaque_niveau_est_une_tournee_avec_la_trousse_et_ses_comparaisons(client, eleve, code):
    m = _jouer(client, code)
    html = tournee_entiere(client, m, jusqu_a="comparer")  # US-H3.15
    assert "Tournée du technicien" in html and "100 / 100" not in html and f"graine {m.graine}" not in html
    for v in TROUSSE:
        assert f'data-cible="{v}"' in html, v
    for g in COMPARER[code]:
        assert f'name="comparer_{g}"' in html, g
    for champ in RELEVE[code]:
        assert f'name="{champ}"' in html, champ
    assert 'value="X"' not in html and "invalide »" not in html  # G26 : le terrain mesure le circuit


@pytest.mark.django_db
def test_n0_garde_sa_tournee_sans_la_trousse_de_panne(client, eleve):
    m = _jouer(client, "N0")
    html = client.get(reverse("manche", args=[m.pk])).content.decode()
    assert 'data-cible="I_VEV"' not in html and 'name="comparer_BP"' not in html
    _geste(client, m, "mesure", "U_SEC", 400)


@pytest.mark.django_db
def test_la_fiche_de_mise_en_service_suit_le_niveau(client, eleve):
    n3 = tournee_entiere(client, _jouer(client, "N3"), jusqu_a="comparer")
    assert "Approche condenseur" in n3 and "12,0 °C" in n3 and "Écart refoulement" in n3 and "45,0 °C" in n3
    n9 = tournee_entiere(client, _jouer(client, "N9"), jusqu_a="comparer")
    assert "220 V" in n9 and "± 5 V" in n9


@pytest.mark.django_db
def test_le_multimetre_donne_la_tension_brute(client, eleve):
    m = _jouer(client, "N9")
    t = enquete(m).tiree
    r = client.post(reverse("indice", args=[m.pk]), {"famille": "mesure", "cible": "U_SEC"}, **HTMX).content.decode()
    assert f"{t.voies['U_SEC']:.0f} V" in r and "↓" not in r


# ------------------------------------------------------------------ notation
@pytest.mark.django_db
@pytest.mark.parametrize("code", PANNES)
def test_une_tournee_complete_et_juste_donne_3_etoiles(client, eleve, code):
    m = _jouer(client, code)
    t, releve = _tournee(client, m, code)
    client.post(reverse("reponse", args=[m.pk]), _reponse(t, code, releve))
    m.refresh_from_db()
    assert m.etoiles == 3, code


@pytest.mark.django_db
@pytest.mark.parametrize("code", PANNES)
def test_repondre_a_l_aveugle_ne_rapporte_rien(client, eleve, code):
    m = _jouer(client, code)
    cas = enquete(m).tiree.diagnostic_attendu
    client.post(reverse("reponse", args=[m.pk]), {"defaut": cas, "action": donnees.defaut(cas)["actions_depannage"][0]})
    m.refresh_from_db()
    assert m.etoiles == 0


@pytest.mark.django_db
def test_n4_et_n5_se_tranchent_par_le_courant_du_ventilateur(client, eleve):
    m = _jouer(client, "N5")
    t, releve = _tournee(client, m, "N5")
    client.post(reverse("reponse", args=[m.pk]), _reponse(t, "N5", releve, comparer_I_VEV="N"))
    m.refresh_from_db()
    assert m.etoiles == 2


@pytest.mark.django_db
def test_en_f10_ne_pas_consulter_l_ecran_du_cf_ddf_coute_toutes_les_etoiles(client, eleve):
    m = _jouer(client, "N10")
    t, releve = _tournee(client, m, "N10", sauf=("CFDDF",))
    client.post(reverse("reponse", args=[m.pk]), _reponse(t, "N10", releve))
    m.refresh_from_db()
    assert m.etoiles == 0


@pytest.mark.django_db
def test_en_f10_le_manifold_mesure_le_circuit_et_l_ecran_montre_le_transmetteur_muet(client, eleve):
    m = _jouer(client, "N10")
    t = enquete(m).tiree
    voies, _ = _circuit(t)
    bp = client.post(reverse("indice", args=[m.pk]), {"famille": "mesure", "cible": "P_BP"}, **HTMX).content.decode()
    assert f"{voies['P_BP']:.2f}".replace(".", ",") in bp
    ecran = client.post(reverse("indice", args=[m.pk]), {"famille": "mesure", "cible": "CFDDF"}, **HTMX).content.decode()
    assert "Transmetteur BP (P_BP) : invalide" in ecran


@pytest.mark.django_db
def test_hors_f10_l_ecran_du_cf_ddf_dit_que_toutes_les_voies_repondent(client, eleve):
    m = _jouer(client, "N3")
    ecran = client.post(reverse("indice", args=[m.pk]), {"famille": "mesure", "cible": "CFDDF"}, **HTMX).content.decode()
    assert "Toutes les voies répondent" in ecran


@pytest.mark.django_db
def test_en_f10_les_calculs_portent_sur_le_circuit_sain(client, eleve):
    m = _jouer(client, "N10")
    t, releve = _tournee(client, m, "N10")
    client.post(reverse("reponse", args=[m.pk]), _reponse(t, "N10", releve, tsat_evap="invalide"))
    m.refresh_from_db()
    assert m.etoiles == 2


# ------------------------------------------------------------------ titres (G26)
@pytest.mark.django_db
@pytest.mark.parametrize("code", PANNES)
def test_le_titre_de_la_manche_ne_donne_pas_le_defaut(client, eleve, code):
    import re
    m = _jouer(client, code)
    html = client.get(reverse("manche", args=[m.pk])).content.decode()
    titre = re.search(r'<h1 id="titre-enquete"[^>]*>(.*?)</h1>', html, re.S).group(1)
    assert titre == f"{code} · Panne à identifier"


@pytest.mark.django_db
def test_la_carte_cache_le_defaut_tant_que_le_niveau_n_a_pas_d_etoile(client):
    import re
    from enquetes.textes import libelle_cas
    u = get_user_model().objects.create_user("carte", email="carte@exemple.cm", password="givre-capillaire-2026")
    ResultatNiveau.objects.create(utilisateur=u, niveau_code="N3", meilleures_etoiles=1, tentatives=1, derniere_date="2026-12-05")
    client.force_login(u)
    html = client.get(reverse("carte")).content.decode()
    titres = dict(re.findall(r'data-niveau="(N\d+)".*?<span class="tuile-titre">(.*?)</span>', html, re.S))
    assert titres["N4"] == "Panne n° 4" and titres["N10"] == "Panne n° 10"
    assert titres["N3"] == str(libelle_cas("F3"))


# ------------------------------------------------------------------ correction
@pytest.mark.django_db
def test_la_correction_de_n3_donne_les_formules_de_l_approche_et_du_refoulement(client, eleve):
    m = _jouer(client, "N3")
    t, releve = _tournee(client, m, "N3")
    client.post(reverse("reponse", args=[m.pk]), _reponse(t, "N3", releve))
    html = client.get(reverse("resultat", args=[m.pk])).content.decode()
    assert "Tsat condensation − T_ACO" in html and "T_REF − Tsat condensation" in html
    assert "Condenseur : Ailettes encrassées" in html or "encrassé" in html
