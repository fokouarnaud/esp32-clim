"""US-H5.10 (G43) : reconnaître un compresseur par sa technologie (piston, rotatif, scroll, vis) et son enveloppe
(hermétique, semi-hermétique, ouvert), sur une coupe anatomy, et savoir que faire quand son moteur grille.

Réponses lues dans donnees/compresseurs_types.json ; figures générées (--verifier) ; calque sans la réponse."""
import gzip
import re
import shutil
import subprocess
from pathlib import Path

import pytest
from django.contrib.auth import get_user_model
from django.urls import reverse

from enquetes import donnees, presentation
from enquetes.logique.compresseurs import TYPES, question_compresseur, serie_compresseurs
from enquetes.models import PartieCompresseurs

RACINE = Path(__file__).resolve().parents[1]


@pytest.fixture(scope="module")
def types_():
    return donnees.compresseurs_types()


@pytest.fixture(scope="module")
def regles_():
    return donnees.regles()["compresseurs"]


# ------------------------------------------------------------------ données et figures
def test_donnees_sourcees_et_coherentes(types_):
    assert types_["source"] and types_["valide_encadreur"] is False
    assert set(types_["technologies"]) == {"piston", "rotatif", "scroll", "vis"}
    assert set(types_["enveloppes"]) == {"hermetique", "semi_hermetique", "ouvert"}
    assert {m["technologie"] for m in types_["modeles"].values()} == set(types_["technologies"])
    assert {m["enveloppe"] for m in types_["modeles"].values()} == set(types_["enveloppes"])
    ancrages = donnees.compresseurs_figures()
    for nom, m in types_["modeles"].items():
        for o in m["organes"]:
            assert o in types_["organes"] and o in ancrages[nom]["reperes"]
    assert set(types_["panne_moteur"]["par_enveloppe"]) == set(types_["enveloppes"])


@pytest.mark.skipif(not shutil.which("node"), reason="node absent")
def test_figures_a_jour():
    r = subprocess.run(["node", str(RACINE / "outils" / "compresseurs_types.mjs"), "--verifier"], capture_output=True, text=True)
    assert r.returncode == 0, r.stderr


@pytest.mark.parametrize("nom", ["rotatif", "scroll", "vis", "semi", "ouvert"])
@pytest.mark.parametrize("theme", ["clair", "sombre"])
def test_figures_legeres(nom, theme):
    svg = (RACINE / "enquetes" / "static" / "enquetes" / "compresseurs" / f"{nom}-{theme}.svg").read_bytes()
    assert len(gzip.compress(svg)) < 60_000


# ------------------------------------------------------------------ logique
@pytest.mark.parametrize("graine", range(1, 120))
def test_reponse_lue_dans_les_donnees(graine, types_, regles_):
    q = question_compresseur(graine, types_, regles_)
    m = types_["modeles"][q.figure]
    attendu = {"technologie": m["technologie"], "enveloppe": m["enveloppe"],
               "organe": q.organe, "panne": types_["panne_moteur"]["par_enveloppe"][m["enveloppe"]]}[q.type]
    assert q.reponse == attendu and q.reponse in q.choix and len(set(q.choix)) == len(q.choix)
    if q.type == "organe":
        assert q.organe in m["organes"]


def test_meme_graine_meme_question(types_, regles_):
    assert question_compresseur(7, types_, regles_) == question_compresseur(7, types_, regles_)


def test_serie_variee(types_, regles_):
    vus_types, vus_fig = set(), set()
    for g in range(1, 40):
        s = serie_compresseurs(g, types_, regles_)
        assert len(s) == regles_["nb_questions"] and len({(q.type, q.figure, q.organe) for q in s}) == len(s)
        vus_types |= {q.type for q in s}
        vus_fig |= {q.figure for q in s}
    assert vus_types == set(TYPES) and vus_fig == set(types_["modeles"])


def test_le_calque_ne_donne_pas_la_reponse(types_, regles_):
    libelles = {**{k: v["fr"] for k, v in types_["technologies"].items()}, **{k: v["fr"] for k, v in types_["enveloppes"].items()},
                **{k: v["fr"] for k, v in types_["organes"].items()}}
    for g in range(1, 80):
        q = question_compresseur(g, types_, regles_)
        f = presentation.figure_compresseur(q)
        ecrit = " ".join(re.findall(r">([^<]+)</text>", f["calque"]))
        assert libelles.get(q.reponse, "§") not in ecrit
        assert (('data-repere="' in f["calque"]) == (q.type == "organe"))


# ------------------------------------------------------------------ pages
def _eleve(client):
    u = get_user_model().objects.create_user("eleve_types", email="eleve_types@exemple.cm", password="givre-capillaire-2026")
    u.email_verifie = True
    u.save()
    client.force_login(u)
    return u


@pytest.mark.django_db
def test_partie_complete(client, regles_):
    _eleve(client)
    assert client.get(reverse("compresseurs")).status_code == 200
    client.post(reverse("compresseurs_demarrer"))
    p = PartieCompresseurs.objects.get()
    for k, q in enumerate(presentation.questions_compresseurs(p)):
        page = client.get(reverse("compresseurs_partie", args=[p.pk])).content.decode()
        assert 'class="fig-question"' in page and "compresseur" in page
        client.post(reverse("compresseurs_partie", args=[p.pk]), {"choix": q.reponse, "rang": k})
    p.refresh_from_db()
    assert p.fin and p.bonnes == regles_["nb_questions"] and p.etoiles == 3


@pytest.mark.django_db
def test_mauvaise_reponse_expliquee(client):
    _eleve(client)
    client.post(reverse("compresseurs_demarrer"))
    p = PartieCompresseurs.objects.get()
    q = presentation.questions_compresseurs(p)[0]
    faux = next(c for c in q.choix if c != q.reponse)
    page = client.post(reverse("compresseurs_partie", args=[p.pk]), {"choix": faux, "rang": 0}, follow=True).content.decode()
    assert "À revoir" in page


@pytest.mark.django_db
def test_lien_depuis_l_accueil_des_fluides(client):
    _eleve(client)
    assert reverse("compresseurs") in client.get(reverse("fluides")).content.decode()


def test_jeu_ferme_comme_les_fluides():
    from enquetes.verrous import jeu_de
    assert jeu_de("compresseurs") == jeu_de("compresseurs_partie") == "fluides"
