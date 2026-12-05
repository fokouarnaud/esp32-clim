"""N0 « atelier » (G22) : l'élève lit les relevés bruts, la table R404A du firmware, et calcule Tsat, SH, SC.

Valeurs attendues = grandeurs du firmware dans la série tirée (jamais un second modèle) ; tolérances dans
regles_jeu.json ; étoiles = calculs justes."""
import datetime
import math
import re

import pytest
from django.contrib.auth import get_user_model
from django.urls import reverse

from enquetes import donnees
from enquetes.logique.atelier import (QUESTIONS, corriger, encadrer, etoiles_atelier, lire_nombre, table_absolue,
                                      table_relative)
from enquetes.logique.manche import tirer_manche
from enquetes.logique.modele import niveau, valider_regles
from enquetes.logique.notation import ACTION_AUCUNE
from enquetes.models import Manche, ResultatNiveau
from enquetes.services import enquete


# ------------------------------------------------------------------ logique pure
@pytest.mark.parametrize("texte, attendu", [("-30", -30.0), ("−30,5", -30.5), (" -30.5 °C ", -30.5), ("7,7°", 7.7),
                                            ("+4", 4.0), ("", None), ("abc", None), ("1e400", None), ("nan", None)])
def test_lire_nombre_accepte_la_virgule_le_signe_moins_et_l_unite(texte, attendu):
    assert lire_nombre(texte) == attendu


def test_les_regles_portent_les_tolerances_de_l_atelier(regles):
    a = regles["atelier"]
    assert a["tolerance_tsat_c"] == 2.5 and a["tolerance_ecart_c"] == 1.0
    assert valider_regles(regles) == []
    casse = {**regles, "atelier": {**a, "tolerance_tsat_c": -1}}
    assert any("atelier" in e for e in valider_regles(casse))


def _tiree(jeu_series, graine=7):
    series, _ = jeu_series
    return tirer_manche(niveau("N0"), series, graine)


def test_les_grandeurs_du_firmware_sont_coherentes_avec_les_releves(jeu_series):
    """SH = T_ASP − Tsat évap et SC = Tsat cond − T_LIQ (thermo.cpp) : sinon l'élève ne pourrait pas retrouver la réponse."""
    series, _ = jeu_series
    for e in next(s for s in series if s.scenario_code == "NORMAL").echantillons:
        assert abs(e.v["T_ASP"] - e.g["BP"] - e.g["SH"]) < 0.05
        assert abs(e.g["HP"] - e.v["T_LIQ"] - e.g["SC"]) < 0.05


def test_la_table_lue_redonne_la_tsat_du_firmware(catalogue, jeu_series):
    """Interpoler la table montrée (pression relative) retombe sur la Tsat du firmware à ±0,5 °C (US-A2 CA1)."""
    t = _tiree(jeu_series)
    for cote, voie, g in (("rosee", "P_BP", "BP"), ("bulle", "P_HP", "HP")):
        lignes = table_relative(catalogue["table_saturation"], cote, -50, 65)
        p = t.voies[voie]
        (t0, p0), (t1, p1) = next((a, b) for a, b in zip(lignes, lignes[1:]) if a[1] <= p <= b[1])
        lu = t0 + (t1 - t0) * (math.log(p + 1.01325) - math.log(p0 + 1.01325)) / (math.log(p1 + 1.01325) - math.log(p0 + 1.01325))
        assert abs(lu - t.grandeurs[g]) <= 0.5


def test_table_relative_retire_la_pression_atmospherique(catalogue):
    lignes = table_relative(catalogue["table_saturation"], "rosee", -35, -25)
    assert lignes == [(-35.0, 0.62), (-30.0, 1.01), (-25.0, 1.46)]


def test_table_absolue_est_celle_du_firmware(catalogue):
    assert table_absolue(catalogue["table_saturation"], "rosee", -35, -25) == [(-35.0, 1.64), (-30.0, 2.02), (-25.0, 2.48)]


def test_encadrer_trouve_les_deux_lignes_de_la_table(catalogue):
    bas, haut = encadrer(catalogue["table_saturation"], "bulle", 19.19)
    assert bas[0] == 40.0 and haut[0] == 45.0 and bas[1] <= 19.19 <= haut[1]
    assert encadrer(catalogue["table_saturation"], "rosee", 0.1) is None  # hors table


def _justes(t):
    return {"tsat_evap": f"{t.grandeurs['BP']:.1f}", "tsat_cond": f"{t.grandeurs['HP']:.1f}",
            "sh": f"{t.grandeurs['SH']:.1f}", "sc": f"{t.grandeurs['SC']:.1f}"}


def test_quatre_calculs_justes(jeu_series, regles):
    t = _tiree(jeu_series)
    c = corriger(_justes(t), t.voies, t.grandeurs, regles["atelier"])
    assert [c[q].juste for q in QUESTIONS] == [True] * 4


def test_lire_la_ligne_la_plus_proche_de_la_table_est_accepte(jeu_series, regles):
    t = _tiree(jeu_series)
    s = {**_justes(t), "tsat_cond": str(5 * round(t.grandeurs["HP"] / 5))}
    assert corriger(s, t.voies, t.grandeurs, regles["atelier"])["tsat_cond"].juste


def test_une_tsat_trop_loin_est_fausse(jeu_series, regles):
    t = _tiree(jeu_series)
    s = {**_justes(t), "tsat_evap": f"{t.grandeurs['BP'] - 11:.1f}"}  # pression relative lue comme absolue
    assert not corriger(s, t.voies, t.grandeurs, regles["atelier"])["tsat_evap"].juste


def test_la_surchauffe_coherente_avec_la_tsat_saisie_est_acceptee(jeu_series, regles):
    t = _tiree(jeu_series)
    tsat = t.grandeurs["BP"] + 2.0  # lecture acceptée, à 2 °C près
    sh = t.voies["T_ASP"] - tsat
    s = {**_justes(t), "tsat_evap": f"{tsat:.1f}", "sh": f"{sh:.1f}"}
    assert corriger(s, t.voies, t.grandeurs, regles["atelier"])["sh"].juste


def test_une_surchauffe_au_signe_inverse_est_fausse(jeu_series, regles):
    t = _tiree(jeu_series)
    s = {**_justes(t), "sh": f"{-t.grandeurs['SH']:.1f}", "sc": f"{-t.grandeurs['SC']:.1f}"}
    c = corriger(s, t.voies, t.grandeurs, regles["atelier"])
    assert not c["sh"].juste and not c["sc"].juste


def test_un_champ_vide_est_faux(jeu_series, regles):
    t = _tiree(jeu_series)
    c = corriger({}, t.voies, t.grandeurs, regles["atelier"])
    assert not any(c[q].juste for q in QUESTIONS) and c["sh"].saisie is None


@pytest.mark.parametrize("justes, defaut_ok, etoiles", [(4, True, 3), (3, True, 2), (2, True, 1), (1, True, 1),
                                                        (0, True, 0), (4, False, 1), (0, False, 0)])
def test_etoiles_de_l_atelier(justes, defaut_ok, etoiles):
    assert etoiles_atelier(justes, defaut_ok) == etoiles


# ------------------------------------------------------------------ parcours
pytestmark_vues = pytest.mark.django_db


@pytest.fixture
def eleve(client):
    u = get_user_model().objects.create_user("atelier", email="atelier@exemple.cm", password="givre-capillaire-2026")
    client.force_login(u)
    return u


def _n0(client):
    client.post(reverse("jouer", args=["N0"]))
    return Manche.objects.latest("debut")


def _reponses(m, **autres):
    t = enquete(m).tiree
    return {**_justes(t), "defaut": "NORMAL", "action": ACTION_AUCUNE, **autres}


@pytest.mark.django_db
def test_la_page_n0_montre_les_releves_bruts_la_table_et_les_calculs(client, eleve):
    m = _n0(client)
    html = client.get(reverse("manche", args=[m.pk])).content.decode()
    t = enquete(m).tiree
    for code in ("P_BP", "P_HP", "T_ASP", "T_LIQ"):
        assert f'data-releve="{code}"' in html
    assert "Table R404A" in html and "rosée" in html and "bulle" in html
    for q in QUESTIONS:
        assert f'name="{q}"' in html and 'inputmode="decimal"' in html
    # jeu qui évalue la compétence : la formule n'est pas donnée avant la réponse (elle l'est dans la correction)
    assert "SH = T_ASP" not in html and "SC = Tsat" not in html
    # atelier : ni coût d'indice, ni chronomètre, ni graine, ni figure cliquable
    assert "100 / 100" not in html and "data-chrono" not in html and f"graine {m.graine}" not in html
    assert 'id="panneau-indices"' not in html
    assert '"interactif": false' in html
    assert f"{t.voies['P_BP']:.2f}".replace(".", ",") in html


@pytest.mark.django_db
def test_n0_refuse_les_indices_payants(client, eleve):
    m = _n0(client)
    assert client.post(reverse("indice", args=[m.pk]), {"famille": "mesure", "cible": "SC"}).status_code == 400
    assert m.indices.count() == 0


@pytest.mark.django_db
def test_n0_juste_donne_3_etoiles_et_debloque_n1(client, eleve):
    m = _n0(client)
    r = client.post(reverse("reponse", args=[m.pk]), _reponses(m))
    assert r.status_code == 302
    m.refresh_from_db()
    assert m.etoiles == 3 and m.calculs["sh"] == _reponses(m)["sh"]
    assert ResultatNiveau.objects.get(utilisateur=eleve, niveau_code="N0").meilleures_etoiles == 3
    assert client.post(reverse("jouer", args=["N1"])).status_code == 302


@pytest.mark.django_db
def test_n0_sans_calcul_ne_rapporte_aucune_etoile(client, eleve):
    """Le défaut d'origine : « Fonctionnement normal » sans rien regarder donnait 3 étoiles."""
    m = _n0(client)
    client.post(reverse("reponse", args=[m.pk]), {"defaut": "NORMAL", "action": ACTION_AUCUNE})
    m.refresh_from_db()
    assert m.etoiles == 0


@pytest.mark.django_db
def test_le_resultat_n0_corrige_chaque_calcul_pas_a_pas(client, eleve):
    m = _n0(client)
    t = enquete(m).tiree
    client.post(reverse("reponse", args=[m.pk]), _reponses(m, sh=f"{-t.grandeurs['SH']:.1f}"))
    html = client.get(reverse("resultat", args=[m.pk])).content.decode()
    assert html.count('data-calcul-juste="true"') == 3 and html.count('data-calcul-juste="false"') == 1
    assert "Faux" in html and "Juste" in html  # jamais la couleur seule
    assert "absolue" in html  # la démarche rappelle relative → absolue → table
    assert "SH = T_ASP − Tsat évaporation" in html and "SC = Tsat condensation − T_LIQ" in html
    m.refresh_from_db()
    assert m.etoiles == 2


@pytest.mark.django_db
def test_la_fiche_normal_explique_tsat_sh_et_sc(client, eleve):
    m = _n0(client)
    client.post(reverse("reponse", args=[m.pk]), _reponses(m))
    html = client.get(reverse("resultat", args=[m.pk])).content.decode()
    texte = re.sub(r"<[^>]+>", " ", html)
    assert "surchauffe" in texte.lower() and "sous-refroidissement" in texte.lower() and "saturation" in texte.lower()


@pytest.mark.django_db
def test_l_atelier_parle_anglais(client, eleve):
    client.post(reverse("set_language"), {"language": "en", "next": "/"})
    m = _n0(client)
    html = client.get(reverse("manche", args=[m.pk])).content.decode()
    assert "R404A table" in html and "dew" in html and "bubble" in html
    client.post(reverse("reponse", args=[m.pk]), _reponses(m))
    assert "Correct" in client.get(reverse("resultat", args=[m.pk])).content.decode()
