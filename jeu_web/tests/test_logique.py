"""Logique pure du jeu (portage de jeu/src/logique, US-H3.2 à H3.7) : aucun accès Django ni base.

Les valeurs de référence du générateur à graine viennent de la version TypeScript (même graine,
même manche dans les deux versions).
"""
import pytest

from enquetes.logique.alea import creer_alea, entier
from enquetes.logique.etat_figure import etat_figure
from enquetes.logique.examen import EN_TETE_CSV, ManchePassee, bilan_examen, exporter_csv, ordre_examen
from enquetes.logique.manche import tirer_manche
from enquetes.logique.modele import (
    CODES_CAS, GRANDEURS, NIVEAUX, ORGANES, VOIES_DE_GRANDEUR, niveau, valider_catalogue, valider_regles,
)
from enquetes.logique.notation import ACTION_AUCUNE, EtatEnquete, Indice, actions_correctes, noter_manche, ouvrir_indice
from enquetes.logique.progression import enregistrer, fusionner, niveau_debloque
from enquetes.logique.symptomes import coder_symptome, coder_symptomes

REGLES = {
    "budget_points": 100,
    "cout_par_famille": {"mesure": 5, "toucher": 8, "visuel": 8, "courbe": 12},
    "bareme_etoiles": {"seuil_2": 60, "seuil_3": 85},
    "etoiles_deblocage": 2,
    "nb_manches_examen": 11,
    "temps_cible_s": 180,
}


# ------------------------------------------------------------------ modèle
def test_grandeurs_dans_l_ordre_de_la_matrice_firmware():
    assert GRANDEURS == ("BP", "HP", "SH", "SC", "APP_CD", "DT_REF", "I_CMP", "I_VEV", "T_AMB", "U_SEC")


def test_cas_jouables_normal_puis_f1_a_f10():
    assert CODES_CAS == ("NORMAL", "F1", "F2", "F3", "F4", "F5", "F6", "F7", "F8", "F9", "F10")


def test_organes_aux_codes_figes():
    assert [o["code"] for o in ORGANES] == ["CMP", "CDS", "VCD", "FDS", "CAP", "EVA", "VEV", "ASP", "PORTE", "RES_DEG", "MANIFOLD"]


def test_17_niveaux_chaines_par_prerequis():
    assert [n.code for n in NIVEAUX] == ["N0", *[f"N{k}" for k in range(1, 11)], "P1", "P2", "P3", "P4", "P5", "EX"]
    assert NIVEAUX[0].prerequis is None
    assert niveau("P1").prerequis == "N10" and niveau("P1").cas_possibles == ("F1", "F6")
    assert niveau("EX").cas_possibles == CODES_CAS
    assert niveau("inconnu") is None


def test_sc_depend_de_p_hp_et_t_liq():
    assert list(VOIES_DE_GRANDEUR) == list(GRANDEURS)
    assert VOIES_DE_GRANDEUR["SC"] == ("P_HP", "T_LIQ")


def test_donnees_du_depot_conformes(catalogue, regles):
    assert valider_catalogue(catalogue) == []
    assert valider_regles(regles) == []


def test_regles_invalides_signalees():
    r = {**REGLES, "etoiles_deblocage": 4, "k_sigma": 3, "cout_par_famille": {**REGLES["cout_par_famille"], "toucher": -1}}
    erreurs = "\n".join(valider_regles(r))
    assert "etoiles_deblocage" in erreurs and "k_sigma" in erreurs and "cout_par_famille.toucher" in erreurs


def test_catalogue_incomplet_signale(catalogue):
    c = {**catalogue, "defauts": [d for d in catalogue["defauts"] if d["code"] != "F3"]}
    assert any("F3" in e for e in valider_catalogue(c))


# ------------------------------------------------------------------ alea
def test_meme_graine_meme_suite_que_la_version_typescript():
    a = creer_alea(42)
    assert [a(), a(), a()] == pytest.approx([0.6011037519201636, 0.44829055899754167, 0.8524657934904099], abs=1e-15)


def test_entier_dans_l_intervalle():
    a = creer_alea(7)
    assert all(0 <= entier(a, 5) < 5 for _ in range(200))


# ------------------------------------------------------------------ séries et manche
def test_series_decodees(jeu_series):
    series, reference = jeu_series
    assert len(series) == 11
    f10 = next(s for s in series if s.scenario_code == "F10")
    e = f10.echantillons[0]
    assert e.v["P_BP"] is None and e.g["BP"] is None and e.invalides == ["P_BP"]
    assert reference["SH"]["ecart_type"] > 0


def test_manche_determinee_par_sa_graine(jeu_series):
    series, _ = jeu_series
    assert tirer_manche(niveau("P1"), series, 7) == tirer_manche(niveau("P1"), series, 7)


def test_paire_tire_les_deux_cas(jeu_series):
    series, _ = jeu_series
    cas = {tirer_manche(niveau("P1"), series, g).scenario_code for g in range(1, 41)}
    assert cas == {"F1", "F6"}


def test_valeurs_sans_bruit_ajoute(jeu_series):
    series, _ = jeu_series
    for g in range(1, 21):
        m = tirer_manche(niveau("N1"), series, g)
        origine = next(e for e in next(s for s in series if s.id == m.serie_id).echantillons if e.t == m.instant_t)
        assert m.grandeurs == origine.g and m.voies == origine.v


def test_voie_invalide_reste_none(jeu_series):
    series, _ = jeu_series
    m = tirer_manche(niveau("N10"), series, 5)
    assert m.voies["P_BP"] is None and m.grandeurs["BP"] is None and m.invalides == ["P_BP"]


def test_aucun_faux_symptome_sur_normal(jeu_series, catalogue):
    series, reference = jeu_series
    for g in range(1, 201):
        m = tirer_manche(niveau("N0"), series, g)
        s = coder_symptomes(m.grandeurs, reference, catalogue["moteur"])
        assert [k for k, t in s.items() if t in "HB"] == [], g


def test_reponse_attendue_egale_diagnostic_moteur(jeu_series):
    series, _ = jeu_series
    assert tirer_manche(niveau("N3"), series, 11).diagnostic_attendu == "F3"
    assert tirer_manche(niveau("N0"), series, 11).diagnostic_attendu == "NORMAL"


def test_cas_sans_serie_erreur_explicite(jeu_series):
    series, _ = jeu_series
    with pytest.raises(ValueError, match="aucune série pour le cas F6"):
        tirer_manche(niveau("N6"), [s for s in series if s.scenario_code != "F6"], 1)


# ------------------------------------------------------------------ symptômes
REF = {"moyenne": 10, "ecart_type": 0.5, "n": 100}


@pytest.mark.parametrize("x, attendu", [(None, "X"), (11.6, "H"), (8.4, "B"), (11.4, "N"), (8.6, "N"), (11.5, "N")])
def test_coder_symptome(x, attendu):
    assert coder_symptome(x, REF, 3, 1) == attendu


def test_plancher_l_emporte_sur_k_sigma():
    serree = {"moyenne": 10, "ecart_type": 0.01, "n": 100}
    assert coder_symptome(10.9, serree, 3, 1) == "N" and coder_symptome(11.1, serree, 3, 1) == "H"


# ------------------------------------------------------------------ notation
def enquete(attendu, invalides=(), points=100):
    return EtatEnquete(diagnostic_attendu=attendu, invalides=tuple(invalides), indices=(), points=points)


def test_ouvrir_un_indice_debite_son_cout_sans_modifier_l_original():
    e = enquete("F1")
    ok, apres = ouvrir_indice(e, Indice("toucher", "FDS"), REGLES)
    assert ok and apres.points == 92 and len(apres.indices) == 1 and e.points == 100


def test_rouvrir_ne_coute_rien_et_indice_trop_cher_refuse():
    _, a = ouvrir_indice(enquete("F1"), Indice("mesure", "SC"), REGLES)
    ok, b = ouvrir_indice(a, Indice("mesure", "SC"), REGLES)
    assert ok and b.points == 95
    ok, c = ouvrir_indice(enquete("F1", points=4), Indice("mesure", "BP"), REGLES)
    assert not ok and c.points == 4


def test_bareme_des_etoiles(catalogue):
    action = actions_correctes("F1", catalogue)[0]
    assert noter_manche(enquete("F1"), "F6", action, 10, REGLES, catalogue).etoiles == 0
    assert noter_manche(enquete("F1"), "F1", actions_correctes("F3", catalogue)[0], 10, REGLES, catalogue).etoiles == 1
    assert noter_manche(enquete("F1", points=90), "F1", action, 60, REGLES, catalogue).etoiles == 3
    assert noter_manche(enquete("F1", points=90), "F1", action, 400, REGLES, catalogue).etoiles == 2
    assert noter_manche(enquete("F1", points=50), "F1", action, 60, REGLES, catalogue).etoiles == 1
    n = noter_manche(enquete("F1", points=70), "F1", action, 60, REGLES, catalogue)
    assert (n.points, n.pourcentage) == (70, 70)


def test_normal_aucune_intervention(catalogue):
    assert actions_correctes("NORMAL", catalogue) == [ACTION_AUCUNE]
    assert actions_correctes("F11", catalogue) == []
    n = noter_manche(enquete("NORMAL", points=95), "NORMAL", ACTION_AUCUNE, 30, REGLES, catalogue)
    assert n.action_ok and n.etoiles == 3


def test_f10_sans_voir_la_voie_invalide_une_etoile(catalogue):
    action = actions_correctes("F10", catalogue)[0]
    n = noter_manche(enquete("F10", ["P_BP"], 95), "F10", action, 30, REGLES, catalogue)
    assert n.etoiles == 1 and not n.voie_invalide_vue
    _, touche = ouvrir_indice(enquete("F10", ["P_BP"]), Indice("toucher", "ASP"), REGLES)
    assert not noter_manche(touche, "F10", action, 30, REGLES, catalogue).voie_invalide_vue
    for cible in ("SH", "P_BP"):
        _, vu = ouvrir_indice(enquete("F10", ["P_BP"]), Indice("mesure", cible), REGLES)
        assert noter_manche(vu, "F10", action, 30, REGLES, catalogue).voie_invalide_vue


# ------------------------------------------------------------------ examen
def passee(reel, choisi, etoiles=3, duree_s=30):
    return ManchePassee(cas_reel=reel, cas_choisi=choisi, action_ok=etoiles >= 2, etoiles=etoiles, duree_s=duree_s)


def test_ordre_examen_identique_a_la_version_typescript():
    assert ordre_examen(5, 11) == ["F9", "F6", "F2", "F8", "F5", "F3", "NORMAL", "F4", "F1", "F10", "F7"]


def test_ordre_examen_paquets_melanges():
    assert ordre_examen(9, 11) != ordre_examen(10, 11)
    o = ordre_examen(3, 22)
    assert all(o.count(c) == 2 for c in CODES_CAS)


def test_bilan_et_confusion():
    b = bilan_examen([passee("F1", "F1", 3, 40), passee("F6", "F1", 0, 50), passee("NORMAL", "NORMAL", 2, 10)])
    assert (b["bonnes"], b["total"], b["score_pct"], b["duree_s"]) == (2, 3, 67, 100)
    assert b["confusion"]["F6"]["F1"] == 1 and b["confusion"]["F1"]["F6"] == 0
    assert list(b["confusion"]) == list(CODES_CAS)
    assert bilan_examen([])["score_pct"] == 0


def test_export_csv_format_prd():
    lignes = exporter_csv([passee("F1", "F6", 0, 12.5)], "2026-12-04T10:00:00Z", "Aline").rstrip("\n").split("\n")
    assert lignes[0] == EN_TETE_CSV == "date;profil;cas_reel;cas_choisi;action_ok;etoiles;duree_s"
    assert lignes[1] == "2026-12-04T10:00:00Z;Aline;F1;F6;0;0;12.5"


def test_export_csv_neutralise_les_formules():
    ligne = exporter_csv([passee("F1", "F1")], "d", '=HYPERLINK("x";1)').split("\n")[1]
    assert ligne.split(";")[1].startswith("'=") and len(ligne.split(";")) == 7


# ------------------------------------------------------------------ progression
def test_enregistrer_garde_le_meilleur_score_et_compte_les_tentatives():
    r = enregistrer({}, "N0", 2, "2026-12-04")
    r = enregistrer(r, "N0", 1, "2026-12-05")
    assert r["N0"] == {"meilleures_etoiles": 2, "tentatives": 2, "derniere_date": "2026-12-05"}
    with pytest.raises(ValueError):
        enregistrer({}, "ZZ", 1, "d")
    with pytest.raises(ValueError):
        enregistrer({}, "N0", 4, "d")


def test_deblocage_a_deux_etoiles():
    assert niveau_debloque({}, "N0", 2)
    assert not niveau_debloque({}, "N1", 2)
    assert niveau_debloque(enregistrer({}, "N0", 2, "d"), "N1", 2)
    assert not niveau_debloque({}, "ZZ", 2)


def test_fusion_garde_le_meilleur_de_chaque_niveau():
    a = {"N0": {"meilleures_etoiles": 3, "tentatives": 2, "derniere_date": "2026-12-01"}}
    b = {"N0": {"meilleures_etoiles": 1, "tentatives": 1, "derniere_date": "2026-12-04"},
         "N1": {"meilleures_etoiles": 2, "tentatives": 1, "derniere_date": "2026-12-04"}}
    f = fusionner(a, b)
    assert f["N0"] == {"meilleures_etoiles": 3, "tentatives": 3, "derniere_date": "2026-12-04"}
    assert f["N1"]["meilleures_etoiles"] == 2


# ------------------------------------------------------------------ figure
def test_onze_etats_de_figure_distincts():
    assert len({repr(sorted(etat_figure(c).items())) for c in CODES_CAS}) == 11


def test_etats_physiques_f1_f6():
    f1, f6 = etat_figure("F1"), etat_figure("F6")
    assert f1["front_evaporation"] <= 0.25 and f1["givre"]["EVA"] == "entree" and f1["teintes"]["FDS"] == "tiede" and f1["huile"]
    assert f6["teintes"]["FDS"] == "glace" and f6["givre"]["FDS"] == "total" and f6["teintes"]["CDS"] == "chaud" and not f6["huile"]
    assert etat_figure("F5")["ventilateurs"]["VEV"] == "arret"
    assert etat_figure("F10")["sondes_debranchees"] == ["P_BP"]
    assert sorted(etat_figure("NORMAL")["teintes"]) == sorted(o["code"] for o in ORGANES)


# ------------------------------------------------------------------ évaporateur : titre de vapeur le long du serpentin
from enquetes.logique.etat_figure import titre_vapeur  # noqa: E402


def test_normal_entre_a_80_pourcent_liquide_et_sort_en_vapeur_seche_au_front():
    e = etat_figure("NORMAL")
    assert e["titre_entree"] == pytest.approx(0.20)
    assert titre_vapeur(e, 0) == pytest.approx(0.20)
    assert titre_vapeur(e, e["front_evaporation"]) == pytest.approx(1.0)
    assert titre_vapeur(e, 1.0) == 1.0  # au-delà du front : vapeur surchauffée


def test_le_liquide_s_evapore_progressivement():
    for cas in CODES_CAS:
        e = etat_figure(cas)
        xs = [titre_vapeur(e, k / 20) for k in range(21)]
        assert all(b >= a for a, b in zip(xs, xs[1:])), cas
        assert 0 < xs[0] < 1, cas


def test_le_titre_d_entree_varie_avec_le_defaut():
    x = {c: etat_figure(c)["titre_entree"] for c in CODES_CAS}
    assert x["F1"] > x["NORMAL"]  # SC ↓ : beaucoup de vapeur de détente, peu de liquide
    assert x["F6"] > x["NORMAL"]  # détente amorcée dans la restriction
    assert x["F2"] < x["NORMAL"]  # SC ↑ : liquide bien sous-refroidi
    assert len({round(v, 2) for v in x.values()}) >= 5


def test_evaporateur_noye_en_surcharge_du_liquide_sort_encore():
    e = etat_figure("F2")
    assert e["front_evaporation"] == 1 and titre_vapeur(e, 1.0) < 1.0
    assert titre_vapeur(etat_figure("NORMAL"), 1.0) == 1.0


def test_givre_partiel_l_evaporateur_n_est_pas_glace_partout_au_toucher():
    """F1/F6 : givre sur les premiers % seulement ; au toucher l'évaporateur ne peut pas être « couvert de givre »."""
    for cas in CODES_CAS:
        e = etat_figure(cas)
        if e["givre"]["EVA"] == "entree":
            assert e["teintes"]["EVA"] != "glace", cas
