"""N0 « atelier » (G22, révisé G23) : la tournée du technicien.

L'élève lit le manifold et les sondes, consulte une appli P/T (fluide, pression relative, rosée / bulle), touche et
regarde les organes, reporte son relevé, calcule SH et SC, puis juge le cycle. Valeurs attendues = grandeurs du firmware
dans la série tirée et état de la figure (jamais un second modèle) ; tolérances et tournée dans regles_jeu.json."""
import re

from tests.aide_tournee import formulaires_tournee, pages_tournee, tournee_entiere  # US-H3.15
import pytest
from django.contrib.auth import get_user_model
from django.urls import reverse

from enquetes import donnees
from enquetes.logique.atelier import (QUESTIONS, a_consulte, corriger, corriger_terrain, etoiles_atelier, lire_nombre,
                                      releve_attendu, tsat_appli)
from enquetes.logique.etat_figure import etat_figure
from enquetes.logique.manche import tirer_manche
from enquetes.logique.modele import niveau, valider_regles
from enquetes.logique.notation import ACTION_AUCUNE
from enquetes.models import IndiceOuvert, Manche, ResultatNiveau
from enquetes.services import enquete


# ------------------------------------------------------------------ saisie
@pytest.mark.parametrize("texte, attendu", [("-30", -30.0), ("−30,5", -30.5), (" -30.5 °C ", -30.5), ("7,7°", 7.7),
                                            ("+4", 4.0), ("", None), ("abc", None), ("1e400", None), ("nan", None)])
def test_lire_nombre_accepte_la_virgule_le_signe_moins_et_l_unite(texte, attendu):
    assert lire_nombre(texte) == attendu


# ------------------------------------------------------------------ règles
def test_les_regles_portent_la_tournee_et_les_tolerances(regles):
    a = regles["atelier"]
    assert a["tolerance_tsat_c"] == 1.0 and a["tolerance_ecart_c"] == 1.0 and a["tolerance_pression_bar"] == 0.05
    assert a["tournee_toucher"] == ["CMP", "CDS", "FDS", "ASP"] and a["tournee_regarder"] == ["EVA", "VCD", "VEV"]
    assert valider_regles(regles) == []
    for casse in ({**a, "tolerance_tsat_c": -1}, {**a, "tournee_toucher": ["XYZ"]}, {**a, "tournee_regarder": []}):
        assert any("atelier" in e for e in valider_regles({**regles, "atelier": casse}))


# ------------------------------------------------------------------ appli P/T (calcul côté serveur, table du firmware)
def _tiree(jeu_series, graine=7):
    series, _ = jeu_series
    return tirer_manche(niveau("N0"), series, graine)


def test_l_appli_redonne_la_tsat_du_firmware_sur_toute_la_serie_normal(catalogue, jeu_series):
    """Même table et même interpolation que thermo.cpp : la Tsat lue = g.BP / g.HP de la série (US-A2 CA1)."""
    series, _ = jeu_series
    t = catalogue["fluides_pt"]["R404A"]
    for e in next(s for s in series if s.scenario_code == "NORMAL").echantillons:
        # 0,1 °C : les pressions des séries sont arrondies à 0,01 bar (loin de la tolérance de jeu, 1 °C)
        assert abs(tsat_appli(t, "rosee", e.v["P_BP"]) - e.g["BP"]) < 0.1
        assert abs(tsat_appli(t, "bulle", e.v["P_HP"]) - e.g["HP"]) < 0.1


def test_l_appli_hors_table_ne_repond_rien(catalogue):
    t = catalogue["fluides_pt"]["R404A"]
    assert tsat_appli(t, "rosee", -1.0) is None and tsat_appli(t, "bulle", 99.0) is None


def test_un_autre_fluide_donne_une_autre_tsat(catalogue):
    """Se tromper de fluide se voit : à 18 bar relatif, le R134a n'est pas à la Tsat du R404A."""
    f = catalogue["fluides_pt"]
    assert tsat_appli(f["R134a"], "bulle", 12.0) - tsat_appli(f["R404A"], "bulle", 12.0) > 10


def test_les_grandeurs_du_firmware_sont_coherentes_avec_les_releves(jeu_series):
    """SH = T_ASP − Tsat évap et SC = Tsat cond − T_LIQ (thermo.cpp) : sinon l'élève ne pourrait pas retrouver la réponse."""
    series, _ = jeu_series
    for e in next(s for s in series if s.scenario_code == "NORMAL").echantillons:
        assert abs(e.v["T_ASP"] - e.g["BP"] - e.g["SH"]) < 0.05
        assert abs(e.g["HP"] - e.v["T_LIQ"] - e.g["SC"]) < 0.05


# ------------------------------------------------------------------ consultations et calculs
def _bonnes_consultations(t):
    return [{"fluide": "R404A", "cote": "rosee", "p_rel": round(t.voies["P_BP"], 2)},
            {"fluide": "R404A", "cote": "bulle", "p_rel": round(t.voies["P_HP"], 2)}]


def _justes(t):
    return {"tsat_evap": f"{t.grandeurs['BP']:.1f}", "tsat_cond": f"{t.grandeurs['HP']:.1f}",
            "sh": f"{t.grandeurs['SH']:.1f}", "sc": f"{t.grandeurs['SC']:.1f}"}


def _corriger(t, regles, saisies=None, consultations=None, mesurees=None):
    return corriger(saisies if saisies is not None else _justes(t), t.voies, t.grandeurs, regles["atelier"],
                    _bonnes_consultations(t) if consultations is None else consultations, "R404A",
                    {"P_BP", "P_HP", "T_ASP", "T_LIQ"} if mesurees is None else mesurees)


def test_a_consulte_exige_le_fluide_le_cote_et_la_pression(regles):
    c = [{"fluide": "R404A", "cote": "rosee", "p_rel": 1.01}]
    tol = regles["atelier"]["tolerance_pression_bar"]
    assert a_consulte(c, "R404A", "rosee", 1.013, tol)
    assert not a_consulte(c, "R404A", "bulle", 1.01, tol)
    assert not a_consulte(c, "R134a", "rosee", 1.01, tol)
    assert not a_consulte(c, "R404A", "rosee", 1.2, tol)
    assert not a_consulte(c, "R404A", "rosee", None, tol)


def test_quatre_calculs_justes(jeu_series, regles):
    t = _tiree(jeu_series)
    c = _corriger(t, regles)
    assert [c[q].juste for q in QUESTIONS] == [True] * 4


def test_une_tsat_juste_sans_avoir_consulte_au_bon_point_est_fausse(jeu_series, regles):
    """Le glissement du R404A (≈ 0,5 °C) tient dans la tolérance : seule la consultation prouve rosée côté BP."""
    t = _tiree(jeu_series)
    inverse = [{**k, "cote": "bulle" if k["cote"] == "rosee" else "rosee"} for k in _bonnes_consultations(t)]
    c = _corriger(t, regles, consultations=inverse)
    assert not c["tsat_evap"].juste and not c["tsat_cond"].juste
    assert c["tsat_evap"].consultation is False


def test_un_calcul_sans_avoir_pris_la_mesure_est_faux(jeu_series, regles):
    """Mesurer est un geste : sans relevé de P_BP ni de T_LIQ, Tsat évap et SC ne comptent pas."""
    t = _tiree(jeu_series)
    c = _corriger(t, regles, mesurees={"P_HP", "T_ASP"})
    assert [c[q].juste for q in QUESTIONS] == [False, True, True, False]
    assert c["tsat_evap"].mesure is False


def test_une_tsat_trop_loin_est_fausse(jeu_series, regles):
    t = _tiree(jeu_series)
    s = {**_justes(t), "tsat_evap": f"{t.grandeurs['BP'] - 11:.1f}"}  # pression relative lue comme absolue
    assert not _corriger(t, regles, s)["tsat_evap"].juste


def test_la_surchauffe_coherente_avec_la_tsat_saisie_est_acceptee(jeu_series, regles):
    t = _tiree(jeu_series)
    tsat = t.grandeurs["BP"] + 0.8
    s = {**_justes(t), "tsat_evap": f"{tsat:.1f}", "sh": f"{t.voies['T_ASP'] - tsat:.1f}"}
    assert _corriger(t, regles, s)["sh"].juste


def test_une_surchauffe_au_signe_inverse_est_fausse(jeu_series, regles):
    t = _tiree(jeu_series)
    s = {**_justes(t), "sh": f"{-t.grandeurs['SH']:.1f}", "sc": f"{-t.grandeurs['SC']:.1f}"}
    c = _corriger(t, regles, s)
    assert not c["sh"].juste and not c["sc"].juste


def test_un_champ_vide_est_faux(jeu_series, regles):
    t = _tiree(jeu_series)
    c = _corriger(t, regles, {})
    assert not any(c[q].juste for q in QUESTIONS) and c["sh"].saisie is None


# ------------------------------------------------------------------ toucher et regarder
def test_le_releve_attendu_vient_de_l_etat_de_la_figure(regles):
    att = releve_attendu(etat_figure("NORMAL"), regles["atelier"])
    assert att["toucher"] == {"CMP": "chaud", "CDS": "chaud", "FDS": "tiede", "ASP": "froid"}
    assert att["regarder"] == {"EVA": "leger", "VCD": "marche", "VEV": "marche"}


def _releve_juste():
    return {"toucher_CMP": "chaud", "toucher_CDS": "chaud", "toucher_FDS": "tiede", "toucher_ASP": "froid",
            "regarder_EVA": "leger", "regarder_VCD": "marche", "regarder_VEV": "marche"}


def test_un_releve_juste_et_fait_est_juste(regles):
    att = releve_attendu(etat_figure("NORMAL"), regles["atelier"])
    c = corriger_terrain(_releve_juste(), {"CMP", "CDS", "FDS", "ASP"}, {"EVA", "VCD", "VEV"}, att)
    assert c["toucher"].juste and c["regarder"].juste


def test_un_releve_recopie_sans_avoir_touche_est_faux(regles):
    """Le relevé ne vaut que si le geste a été fait : un organe non touché rend le toucher faux."""
    att = releve_attendu(etat_figure("NORMAL"), regles["atelier"])
    c = corriger_terrain(_releve_juste(), {"CMP", "CDS", "FDS"}, {"EVA", "VCD", "VEV"}, att)
    assert not c["toucher"].juste and c["regarder"].juste
    asp = next(p for p in c["toucher"].points if p.organe == "ASP")
    assert asp.fait is False and asp.saisie == "froid"


def test_une_sensation_mal_reportee_est_fausse(regles):
    att = releve_attendu(etat_figure("NORMAL"), regles["atelier"])
    c = corriger_terrain({**_releve_juste(), "toucher_FDS": "froid", "regarder_VEV": "arret"},
                         {"CMP", "CDS", "FDS", "ASP"}, {"EVA", "VCD", "VEV"}, att)
    assert not c["toucher"].juste and not c["regarder"].juste


@pytest.mark.parametrize("justes, defaut_ok, etoiles", [(6, True, 3), (5, True, 2), (4, True, 2), (3, True, 1),
                                                        (1, True, 1), (0, True, 0), (6, False, 1), (0, False, 0)])
def test_etoiles_sur_six_competences(justes, defaut_ok, etoiles):
    assert etoiles_atelier(justes, defaut_ok) == etoiles


# ------------------------------------------------------------------ parcours
@pytest.fixture
def eleve(client):
    u = get_user_model().objects.create_user("atelier", email="atelier@exemple.cm", password="givre-capillaire-2026")
    client.force_login(u)
    return u


def _n0(client):
    client.post(reverse("jouer", args=["N0"]))
    return Manche.objects.latest("debut")


def _tournee(client, m, toucher=("CMP", "CDS", "FDS", "ASP"), regarder=("EVA", "VCD", "VEV"),
             mesurer=("P_BP", "P_HP", "T_ASP", "T_LIQ")):
    for v in mesurer:
        assert client.post(reverse("indice", args=[m.pk]), {"famille": "mesure", "cible": v}, HTTP_HX_REQUEST="true").status_code == 200
    for o in toucher:
        assert client.post(reverse("indice", args=[m.pk]), {"famille": "toucher", "cible": o}, HTTP_HX_REQUEST="true").status_code == 200
    for o in regarder:
        assert client.post(reverse("indice", args=[m.pk]), {"famille": "visuel", "cible": o}, HTTP_HX_REQUEST="true").status_code == 200


def _consulter(client, m, fluide, cote, p):
    return client.post(reverse("appli_pt", args=[m.pk]), {"fluide": fluide, "cote": cote, "pression": p}, HTTP_HX_REQUEST="true")


def _tout_juste(client, m, **autres):
    t = enquete(m).tiree
    _consulter(client, m, "R404A", "rosee", f"{t.voies['P_BP']:.2f}".replace(".", ","))
    _consulter(client, m, "R404A", "bulle", f"{t.voies['P_HP']:.2f}")
    _tournee(client, m)
    return {**_justes(t), **_releve_juste(), "defaut": "NORMAL", "action": ACTION_AUCUNE, **autres}


@pytest.mark.django_db
def test_la_page_n0_est_une_tournee_de_technicien(client, eleve):
    m = _n0(client)
    html = tournee_entiere(client, m, jusqu_a="calculer")  # US-H3.15 : jusqu'aux calculs, avant toute réponse
    t = enquete(m).tiree
    # onglets habituels, gratuits ; en N0 l'onglet Mesures donne les relevés bruts (manifold, pinces)
    assert 'id="contenu-mesure"' in html and 'id="contenu-courbe"' not in html
    for code in ("P_BP", "P_HP", "T_ASP", "T_LIQ"):
        assert f'data-cible="{code}"' in html
    assert 'data-cible="SH"' not in html and 'data-cible="BP"' not in html
    assert f"{t.voies['P_BP']:.2f}".replace(".", ",") not in html  # pas encore mesuré
    # appli P/T : fluides du firmware, pression relative, rosée / bulle ; plus de table absolue à interpoler
    assert 'name="fluide"' in html and '<option value="R134a"' in html and 'value="rosee"' in html and 'value="bulle"' in html
    assert "bar absolue" not in html and 'class="table-fluide"' not in html
    # toucher / regarder gratuits, figure non révélée d'emblée
    assert 'id="contenu-toucher"' in html and 'id="contenu-visuel"' in html
    assert '"tout_visible": false' in html and '"interactif": true' in html
    for o in ("CMP", "CDS", "FDS", "ASP"):
        assert f'name="toucher_{o}"' in html
    for o in ("EVA", "VCD", "VEV"):
        assert f'name="regarder_{o}"' in html
    # compétence évaluée : ni formule, ni chronomètre, ni points, ni graine
    assert "SH = T_ASP" not in html and "SC = Tsat" not in html
    assert "data-chrono" not in html and "100 / 100" not in html and f"graine {m.graine}" not in html


@pytest.mark.django_db
def test_l_appli_repond_et_garde_la_consultation(client, eleve):
    m = _n0(client)
    t = enquete(m).tiree
    r = _consulter(client, m, "R404A", "rosee", f"{t.voies['P_BP']:.2f}".replace(".", ","))
    html = r.content.decode()
    assert r.status_code == 200 and "<html" not in html
    lu = float(re.search(r"Tsat = ([−\-]?\d+,\d)", html).group(1).replace("−", "-").replace(",", "."))
    assert abs(lu - t.grandeurs["BP"]) <= 0.1  # pression lue arrondie à 0,01 bar, comme au manifold
    m.refresh_from_db()
    assert m.calculs["consultations"] == [{"fluide": "R404A", "cote": "rosee", "p_rel": round(t.voies["P_BP"], 2)}]
    assert _consulter(client, m, "R404A", "rosee", "99").status_code == 200  # hors table : réponse affichée, pas d'erreur
    assert _consulter(client, m, "R999", "rosee", "1").status_code == 400
    assert _consulter(client, m, "R404A", "milieu", "1").status_code == 400


@pytest.mark.django_db
def test_mesurer_toucher_regarder_sont_gratuits_en_n0(client, eleve):
    m = _n0(client)
    _tournee(client, m)
    assert m.indices.count() == 11 and set(m.indices.values_list("cout", flat=True)) == {0}
    html = client.get(reverse("manche", args=[m.pk])).content.decode()
    t = enquete(m).tiree
    assert f"{t.voies['P_BP']:.2f}".replace(".", ",") in html and "bar relatif" in html  # le relevé apparaît au journal
    # les grandeurs calculées et les courbes restent hors de l'atelier
    assert client.post(reverse("indice", args=[m.pk]), {"famille": "mesure", "cible": "SC"}).status_code == 400
    assert client.post(reverse("indice", args=[m.pk]), {"famille": "courbe", "cible": "SH"}).status_code == 400


@pytest.mark.django_db
def test_n0_tout_juste_donne_3_etoiles_et_debloque_n1(client, eleve):
    m = _n0(client)
    r = client.post(reverse("reponse", args=[m.pk]), _tout_juste(client, m))
    assert r.status_code == 302
    m.refresh_from_db()
    assert m.etoiles == 3 and m.calculs["saisies"]["toucher_ASP"] == "froid" and len(m.calculs["consultations"]) == 2
    assert ResultatNiveau.objects.get(utilisateur=eleve, niveau_code="N0").meilleures_etoiles == 3
    assert client.post(reverse("jouer", args=["N1"])).status_code == 302


@pytest.mark.django_db
def test_n0_sans_tournee_ni_calcul_ne_rapporte_aucune_etoile(client, eleve):
    m = _n0(client)
    client.post(reverse("reponse", args=[m.pk]), {"defaut": "NORMAL", "action": ACTION_AUCUNE})
    m.refresh_from_db()
    assert m.etoiles == 0


@pytest.mark.django_db
def test_sans_toucher_l_aspiration_on_perd_une_competence(client, eleve):
    m = _n0(client)
    donnees_ = _tout_juste(client, m)
    IndiceOuvert.objects.filter(manche=m, famille="toucher", cible="ASP").delete()
    client.post(reverse("reponse", args=[m.pk]), donnees_)
    m.refresh_from_db()
    assert m.etoiles == 2  # 5 compétences sur 6


@pytest.mark.django_db
def test_le_resultat_corrige_calculs_et_tournee(client, eleve):
    m = _n0(client)
    t = enquete(m).tiree
    client.post(reverse("reponse", args=[m.pk]), _tout_juste(client, m, sh=f"{-t.grandeurs['SH']:.1f}", toucher_FDS="froid"))
    html = client.get(reverse("resultat", args=[m.pk])).content.decode()
    assert html.count('data-calcul-juste="true"') == 4 and html.count('data-calcul-juste="false"') == 2
    assert "Faux" in html and "Juste" in html  # jamais la couleur seule
    assert "point de rosée" in html and "R404A" in html  # la démarche rappelle l'appli au bon point
    assert "SH = T_ASP − Tsat évaporation" in html and "SC = Tsat condensation − T_LIQ" in html
    assert "Filtre" in html or "filtre" in html
    m.refresh_from_db()
    assert m.etoiles == 2  # 4 sur 6


@pytest.mark.django_db
def test_la_fiche_normal_explique_tsat_sh_et_sc(client, eleve):
    m = _n0(client)
    client.post(reverse("reponse", args=[m.pk]), _tout_juste(client, m))
    texte = re.sub(r"<[^>]+>", " ", client.get(reverse("resultat", args=[m.pk])).content.decode()).lower()
    assert "surchauffe" in texte and "sous-refroidissement" in texte and "saturation" in texte


@pytest.mark.django_db
def test_l_atelier_parle_anglais(client, eleve):
    client.post(reverse("set_language"), {"language": "en", "next": "/"})
    m = _n0(client)
    html = tournee_entiere(client, m, jusqu_a="calculer")
    assert "P/T app" in html and "Dew" in html and "Bubble" in html and "Technician's round" in html
    client.post(reverse("reponse", args=[m.pk]), _tout_juste(client, m))
    assert "Correct" in client.get(reverse("resultat", args=[m.pk])).content.decode()


# ------------------------------------------------------------------ retours du 05/12/2026
@pytest.mark.django_db
def test_une_temperature_saisie_comme_pression_est_signalee(client, eleve):
    """Erreur vue en test : −30,65 (une Tsat) tapé dans la case Pression → « hors table » n'aidait pas."""
    m = _n0(client)
    html = _consulter(client, m, "R404A", "bulle", "-30,65").content.decode()
    assert "impossible" in html and "pas une température" in html and "hors de la table" not in html


@pytest.mark.django_db
def test_l_appli_rappelle_rosee_et_bulle_sans_dire_quel_cote_choisir(client, eleve):
    m = _n0(client)
    html = pages_tournee(client, m, jusqu_a="calculer")["calculer"]
    assert "vapeur saturée" in html and "liquide saturé" in html
    assert "côté BP" not in html and "côté HP" not in html  # le choix du point reste la compétence évaluée


def test_le_toucher_du_condenseur_et_du_filtre_suit_la_physique():
    """Cycle sain : refoulement ≈ 87 °C, condensation ≈ 42 °C, liquide au filtre ≈ 38 °C, air du local ≈ 30 °C."""
    from enquetes import textes
    assert "Brûlant" in str(textes.sensation("CDS", "chaud"))
    assert "on ne garde pas la main" not in str(textes.sensation("CDS", "chaud"))
    assert "un peu plus chaud que l'air du local" in str(textes.sensation("FDS", "tiede"))
    assert str(textes.sensation("CMP", "chaud")) == str(textes.TEINTE["chaud"])


# ------------------------------------------------------------------ notions après la réponse (05/12/2026)
def _texte(html):
    import html as h
    return h.unescape(re.sub(r"<[^>]+>", " ", html))


@pytest.mark.django_db
def test_les_trois_notions_n_apparaissent_qu_apres_la_reponse(client, eleve):
    m = _n0(client)
    avant = _texte(client.get(reverse("manche", args=[m.pk])).content.decode())
    assert "dernière bulle" not in avant and "réserve de liquide" not in avant
    client.post(reverse("reponse", args=[m.pk]), _tout_juste(client, m))
    apres = _texte(client.get(reverse("resultat", args=[m.pk])).content.decode())
    # 1) bulle / rosée ; 2) quel point de quel côté ; 3) SC = réserve qui ne stagne pas
    assert "dernière bulle" in apres and "dernière goutte" in apres and "désignent le point" in apres
    assert "commence le sous-refroidissement" in apres and "commence la surchauffe" in apres
    assert "réserve de liquide" in apres and "ne stagne pas" in apres


@pytest.mark.django_db
def test_la_correction_retrace_le_cycle_avec_les_valeurs_de_la_manche(client, eleve):
    m = _n0(client)
    t = enquete(m).tiree
    client.post(reverse("reponse", args=[m.pk]), _tout_juste(client, m))
    html = client.get(reverse("resultat", args=[m.pk])).content.decode()
    cycle = re.search(r'<details class="cycle" open>.*?</details>', html, re.S)  # N0 : ouvert d'office
    assert cycle, "section du cycle absente"
    texte = _texte(cycle.group(0))
    f = lambda x, d: f"{x:.{d}f}".replace(".", ",")
    for valeur in (f(t.voies["P_BP"], 2), f(t.voies["P_HP"], 2), f(t.grandeurs["BP"], 1), f(t.grandeurs["HP"], 1),
                   f(t.grandeurs["SH"], 1), f(t.grandeurs["SC"], 1)):
        assert valeur in texte, valeur
    assert "Point de rosée" in texte and "Point de bulle" in texte and "100 % vapeur" in texte and "100 % liquide" in texte


def test_la_fiche_normal_porte_les_trois_notions_en_francais_et_en_anglais():
    for langue in ("fr", "en"):
        notions = donnees.fiches(langue)["NORMAL"]["notions"]
        assert len(notions) == 3 and all(n["titre"] and n["texte"] for n in notions)
