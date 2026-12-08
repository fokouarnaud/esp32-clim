"""US-H3.29 (PRD-8.9, P-12, décision G34) : diagramme P-h, cycle sain et cycle en panne.

- Enthalpies : table R404A générée par CoolProp hors ligne (outils/extraire_enthalpie.py), mêmes nœuds que la table
  du firmware ; le cycle se construit avec les grandeurs du firmware (BP, HP, SH, SC, DT_REF) et les pressions.
- Tracé côté serveur (SVG), aucun modèle en JavaScript ; affiché seulement après la réponse."""
import math

import pytest
from django.urls import reverse

from enquetes import donnees
from enquetes.logique.diagramme_ph import cycle, dome
from enquetes.models import Manche

from .test_vues import _connecte, jouer


def _ech(code):
    series, _ = donnees.series()
    return next(s for s in series if s.scenario_code == code).echantillons[0]


def test_la_table_concorde_avec_celle_du_firmware():
    table = donnees.enthalpie()["lignes"]
    fw = donnees.catalogue()["fluides_pt"]["R404A"]
    for ligne in table:
        i = round((ligne["t_c"] - fw["t_min_c"]) / fw["pas_c"])
        assert math.isclose(ligne["p_rosee_abs_bar"], fw["rosee_abs_bar"][i], rel_tol=1e-3)
        assert math.isclose(ligne["p_bulle_abs_bar"], fw["bulle_abs_bar"][i], rel_tol=1e-3)


def test_cycle_sain_physiquement_coherent():
    c = cycle(_ech("NORMAL"), donnees.enthalpie(), donnees.catalogue()["fluides_pt"]["R404A"]["p_atm_bar"])
    (h1, p1), (h2, p2), (h3, p3), (h4, p4) = c["points"]
    assert p1 == p4 < p2 == p3
    assert h4 == h3 < h1 < h2  # détente isenthalpique, évaporation, compression
    assert 100 < h3 < 300 and 300 < h1 < 450


def test_le_manque_de_fluide_baisse_la_bp_et_eleve_la_surchauffe():
    patm = donnees.catalogue()["fluides_pt"]["R404A"]["p_atm_bar"]
    sain, f1 = (cycle(_ech(c), donnees.enthalpie(), patm) for c in ("NORMAL", "F1"))
    assert f1["points"][0][1] < sain["points"][0][1]
    assert f1["sh"] > sain["sh"]


def test_dome_monotone():
    d = dome(donnees.enthalpie())
    assert len(d["liquide"]) == len(d["vapeur"]) > 10
    assert all(a[1] < b[1] for a, b in zip(d["liquide"], d["liquide"][1:]))


# ------------------------------------------------------------------ vues
@pytest.mark.django_db
def test_le_diagramme_n_est_servi_qu_apres_la_reponse(client):
    client = _connecte(client)
    m = jouer(client, "P1")
    assert client.get(reverse("diagramme_ph", args=[m.pk])).status_code == 409  # ne trahit pas la panne
    from enquetes.services import enquete
    cas = enquete(m).tiree.diagnostic_attendu
    client.post(reverse("reponse", args=[m.pk]), {"defaut": cas, "action": "x"})
    r = client.get(reverse("diagramme_ph", args=[m.pk]))
    svg = r.content.decode()
    assert r.status_code == 200 and svg.count("<polyline") >= 2 and 'data-cycle="sain"' in svg and 'data-cycle="panne"' in svg
    assert "role=\"img\"" in svg and "kJ/kg" in svg
    html = client.get(reverse("resultat", args=[m.pk])).content.decode()
    assert reverse("diagramme_ph", args=[m.pk]) in html and "<polyline" not in html  # chargé à l'ouverture seulement
