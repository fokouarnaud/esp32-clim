"""US-H3.11 : intervention après le diagnostic (PRD-8.8). Logique pure : procédure, ordre, notation, remise en service.

Les gestes du catalogue et leur ordre sont lus dans `actions_depannage` (généré du firmware) ; seuls les gestes
intermédiaires (raccorder le manifold, récupérer le fluide) vivent dans donnees/interventions.json.
"""
import pytest

from enquetes import donnees
from enquetes.logique.intervention import (
    intervention_terminee, jouer_geste, noter_intervention, procedure, remise_en_service_ok,
)
from enquetes.logique.modele import CODES_ORGANES

LIVRES = ("F1", "F2", "F3", "F4", "F5", "F6", "F7", "F8", "F9", "F10")  # US-H3.11 CA5 : les 10 défauts


@pytest.fixture(scope="module")
def interventions():
    return donnees.interventions()


def _proc(code, catalogue, interventions):
    return procedure(code, catalogue, interventions)


# ------------------------------------------------------------------ CA1 : gestes lus dans le catalogue
@pytest.mark.parametrize("code", LIVRES)
def test_les_actions_du_catalogue_apparaissent_toutes_dans_l_ordre(code, catalogue, interventions):
    actions = next(d["actions_depannage"] for d in catalogue["defauts"] if d["code"] == code)
    libelles = [g.libelle for g in _proc(code, catalogue, interventions) if g.du_catalogue]
    assert libelles == actions


def test_f1_commence_par_raccorder_le_manifold_puis_recuperer_le_fluide(catalogue, interventions):
    codes = [g.code for g in _proc("F1", catalogue, interventions)]
    assert codes[:2] == ["RACCORDER_MANIFOLD", "RECUPERER_FLUIDE"]


def test_f6_ouvre_le_circuit_donc_recupere_le_fluide_avant_le_filtre(catalogue, interventions):
    p = _proc("F6", catalogue, interventions)
    assert [g.code for g in p][:2] == ["RACCORDER_MANIFOLD", "RECUPERER_FLUIDE"]
    assert p[2].libelle == "Remplacer le filtre deshydrateur"


def test_aucun_geste_redige_ne_recopie_le_catalogue(catalogue, interventions):
    actions = {a for d in catalogue["defauts"] for a in d["actions_depannage"]}
    for code, gestes in interventions["procedures"].items():
        for g in gestes:
            assert "catalogue" in g or g["libelle"] not in actions, (code, g)
            assert "catalogue" not in g or "libelle" not in g, (code, g)


def test_chaque_geste_est_source_et_attend_l_encadreur(catalogue, interventions):
    for code in interventions["procedures"]:
        for g in _proc(code, catalogue, interventions):
            assert g.source and g.explication_erreur, (code, g.code)
            assert g.valide_encadreur is False
            assert g.organe is None or g.organe in CODES_ORGANES


def test_un_defaut_sans_procedure_redigee_n_a_pas_d_intervention(catalogue, interventions):
    assert _proc("NORMAL", catalogue, interventions) == ()


def test_un_index_hors_catalogue_est_refuse(catalogue):
    with pytest.raises(ValueError):
        procedure("F1", catalogue, {"procedures": {"F1": [{"catalogue": 9, "source": "s", "explication_erreur": "e"}]}})


def test_un_catalogue_partiellement_repris_est_refuse(catalogue):
    with pytest.raises(ValueError):
        procedure("F1", catalogue, {"procedures": {"F1": [{"catalogue": 0, "source": "s", "explication_erreur": "e"}]}})


# ------------------------------------------------------------------ CA3 : ordre et notation
def test_le_geste_attendu_est_accepte(catalogue, interventions):
    p = _proc("F1", catalogue, interventions)
    assert jouer_geste(p, (), "RACCORDER_MANIFOLD") == (True, "")


def test_recharger_avant_de_tirer_au_vide_est_refuse_et_explique(catalogue, interventions):
    p = _proc("F1", catalogue, interventions)
    faits = tuple(g.code for g in p[:4])  # raccorder, récupérer, rechercher la fuite, réparer
    recharger = p[-1]
    accepte, explication = jouer_geste(p, faits, recharger.code)
    assert not accepte
    assert explication == recharger.explication_erreur
    assert "humidit" in explication.lower()


def test_un_geste_inconnu_est_refuse(catalogue, interventions):
    accepte, explication = jouer_geste(_proc("F1", catalogue, interventions), (), "DANSER")
    assert not accepte and explication


def test_l_intervention_se_termine_quand_tous_les_gestes_sont_faits(catalogue, interventions):
    p = _proc("F6", catalogue, interventions)
    assert not intervention_terminee(p, tuple(g.code for g in p[:-1]))
    assert intervention_terminee(p, tuple(g.code for g in p))


@pytest.mark.parametrize("erreurs, etoiles", [(0, 3), (1, 2), (2, 1), (3, 0), (7, 0)])
def test_chaque_erreur_coute_une_etoile(erreurs, etoiles, regles):
    assert noter_intervention(erreurs, regles) == etoiles


@pytest.mark.parametrize("code", LIVRES)
def test_la_procedure_correcte_donne_trois_etoiles(code, catalogue, interventions, regles):
    p = _proc(code, catalogue, interventions)
    faits, erreurs = (), 0
    for g in p:
        accepte, _ = jouer_geste(p, faits, g.code)
        erreurs += not accepte
        faits += (g.code,) if accepte else ()
    assert intervention_terminee(p, faits)
    assert noter_intervention(erreurs, regles) == 3


@pytest.mark.parametrize("code", LIVRES)
def test_chaque_inversion_de_deux_gestes_consecutifs_est_refusee(code, catalogue, interventions):
    p = _proc(code, catalogue, interventions)
    for i in range(len(p) - 1):
        faits = tuple(g.code for g in p[:i])
        assert jouer_geste(p, faits, p[i + 1].code)[0] is False


# ------------------------------------------------------------------ CA4 : remise en service
def _echantillon(series, scenario):
    return next(s for s in series[0] if s.scenario_code == scenario).echantillons[0]


def test_la_tournee_de_controle_passe_sur_la_serie_normal(jeu_series, catalogue, regles):
    e = _echantillon(jeu_series, "NORMAL")
    assert remise_en_service_ok(e.g, jeu_series[1], catalogue["moteur"], regles["intervention"]["controle"])


def test_la_tournee_de_controle_echoue_tant_que_la_fuite_demeure(jeu_series, catalogue, regles):
    e = _echantillon(jeu_series, "F1")
    assert not remise_en_service_ok(e.g, jeu_series[1], catalogue["moteur"], regles["intervention"]["controle"])


def test_une_grandeur_invalide_ne_valide_pas_la_remise_en_service(jeu_series, catalogue, regles):
    g = dict(_echantillon(jeu_series, "NORMAL").g, BP=None)
    assert not remise_en_service_ok(g, jeu_series[1], catalogue["moteur"], ["BP"])


# ------------------------------------------------------------------ règles du jeu
def test_les_regles_livrees_sont_valides(regles):
    from enquetes.logique.modele import valider_regles
    assert valider_regles(regles) == []


@pytest.mark.parametrize("bloc", [
    {"etoiles_max": 0, "cout_erreur": 1, "ordre_strict": True, "controle": ["BP"]},
    {"etoiles_max": 3, "cout_erreur": -1, "ordre_strict": True, "controle": ["BP"]},
    {"etoiles_max": 3, "cout_erreur": 1, "ordre_strict": True, "controle": ["PAS_UNE_GRANDEUR"]},
    {"etoiles_max": 3, "cout_erreur": 1, "ordre_strict": True, "controle": []},
])
def test_un_bloc_intervention_incoherent_est_signale(bloc, regles):
    from enquetes.logique.modele import valider_regles
    assert any(e.startswith("intervention") for e in valider_regles(dict(regles, intervention=bloc)))


def test_rejouer_un_geste_deja_fait_est_refuse(catalogue, interventions):
    from enquetes.logique.intervention import GESTE_DEJA_FAIT
    p = _proc("F1", catalogue, interventions)
    assert jouer_geste(p, (p[0].code,), p[0].code) == (False, GESTE_DEJA_FAIT)


# ------------------------------------------------------------------ CA5 : F2, F4, F7, F8, F9, F10
def _codes(code, catalogue, interventions):
    return [g.code for g in _proc(code, catalogue, interventions)]


def test_f7_remplace_le_compresseur_circuit_vide_puis_tire_au_vide_avant_de_recharger(catalogue, interventions):
    c = _codes("F7", catalogue, interventions)
    assert c.index("CATALOGUE_0") < c.index("CONSIGNER") < c.index("RECUPERER_FLUIDE") < c.index("CATALOGUE_1")
    assert c.index("CATALOGUE_1") < c.index("TIRER_AU_VIDE") < c.index("RECHARGER_MASSE") < c.index("DECONSIGNER")


def test_f10_commence_par_l_ecran_du_cfddf_et_n_ouvre_jamais_le_circuit(catalogue, interventions):
    # G26 : en F10 le circuit est sain, seul le transmetteur du CF-DDF est en cause.
    c = _codes("F10", catalogue, interventions)
    assert c[0] == "LIRE_ECRAN_CFDDF"
    assert not {"RECUPERER_FLUIDE", "TIRER_AU_VIDE", "RECHARGER_MASSE"} & set(c)


def test_f4_degivre_sous_tension_puis_consigne_avant_de_toucher_a_la_resistance(catalogue, interventions):
    c = _codes("F4", catalogue, interventions)
    assert c.index("CATALOGUE_0") < c.index("CONSIGNER") < c.index("CATALOGUE_1") < c.index("DECONSIGNER")


def test_f9_mesure_la_tension_sous_tension_puis_consigne_pour_poser_la_protection(catalogue, interventions):
    c = _codes("F9", catalogue, interventions)
    assert c.index("CATALOGUE_0") < c.index("CONSIGNER") < c.index("CATALOGUE_1") < c.index("DECONSIGNER")


def test_f2_raccorde_le_manifold_avant_d_ajuster_la_charge(catalogue, interventions):
    assert _codes("F2", catalogue, interventions) == ["RACCORDER_MANIFOLD", "CATALOGUE_0"]


def test_f8_ne_demande_ni_manifold_ni_consignation(catalogue, interventions):
    assert _codes("F8", catalogue, interventions) == ["CATALOGUE_0", "CATALOGUE_1", "CATALOGUE_2"]
