"""G42 : chaque question des jeux Fluides, huiles et moteurs s'appuie sur une figure anatomy, sans jamais montrer la réponse.

Figures générées (outils/compresseur_figure.mjs, outils/fluides_figures.mjs, --verifier), légères (fluidité, NJ14) ;
la coupe du compresseur porte la plaque et le repère de l'organe interrogé ; les bornes gardent leur loupe touchable."""
import gzip
import re
import shutil
import subprocess
from pathlib import Path

import pytest
from django.urls import reverse

from enquetes import donnees, presentation
from enquetes.logique.fluides import serie_fluides
from enquetes.logique.moteur import serie_moteur
from enquetes.models import PartieFluides, PartieMoteur

RACINE = Path(__file__).resolve().parents[1]
STATIQUE = RACINE / "enquetes" / "static" / "enquetes"


@pytest.mark.skipif(not shutil.which("node"), reason="node absent")
@pytest.mark.parametrize("outil", ["compresseur_figure.mjs", "fluides_figures.mjs"])
def test_figures_a_jour(outil):
    r = subprocess.run(["node", str(RACINE / "outils" / outil), "--verifier"], capture_output=True, text=True)
    assert r.returncode == 0, r.stderr


@pytest.mark.parametrize("fichier", ["compresseur/coupe", "fluides/bouteille", "fluides/tube"])
@pytest.mark.parametrize("theme", ["clair", "sombre"])
def test_figures_legeres(fichier, theme):
    svg = (STATIQUE / f"{fichier}-{theme}.svg").read_bytes()
    assert len(gzip.compress(svg)) < 80_000


def _questions_fluides(n=60):
    vues = {}
    for g in range(1, n):
        for q in serie_fluides(g, donnees.fluides_huiles(), donnees.fluides_props(), donnees.regles()["fluides"]):
            vues.setdefault(q.type, q)
    return vues


def test_chaque_type_de_question_des_fluides_a_sa_figure():
    attendu = {"categorie": "bouteille", "type": "bouteille", "statut": "bouteille", "securite": "bouteille",
               "huile": "coupe", "glissement": "tube"}
    for t, q in _questions_fluides().items():
        f = presentation.figure_fluide(q)
        assert attendu[t] in f["clair"] and f["calque"].startswith('<svg class="fig-calque"')


def test_la_figure_ne_donne_jamais_la_reponse():
    for q in _questions_fluides().values():
        calque = presentation.figure_fluide(q)["calque"]
        ecrit = " ".join(re.findall(r">([^<]+)</text>", calque))
        assert q.fluide in ecrit or q.type == "glissement"
        if q.type != "glissement":
            assert presentation._libelle_choix_fluide(q, q.reponse) not in ecrit
        assert q.reponse not in re.sub(re.escape(q.fluide), "", ecrit) or q.type == "glissement"


def test_moteur_coupe_complete_plaque_et_repere():
    regles, banc = donnees.regles()["moteur"], donnees.banc_selection()
    vus = set()
    for g in range(1, 80):
        for q in serie_moteur(g, banc, regles):
            f = presentation.figure_moteur(q)
            assert "compresseur/coupe" in f["clair"] and 'data-repere="' in f["calque"]
            ecrit = re.findall(r">([^<]+)</text>", f["calque"])
            if q.type in ("watts", "courant"):
                assert f"{q.cv} CV LBP" in ecrit
                assert not any(q.reponse in e.replace(q.cv, "") for e in ecrit)
            vus.add(q.type)
    assert vus == {"watts", "courant", "commun", "demarrage", "bobinage"}


# ------------------------------------------------------------------ pages
def _connecte(client):
    from django.contrib.auth import get_user_model
    u = get_user_model().objects.create_user("eleve_fig", email="eleve_fig@exemple.cm", password="givre-capillaire-2026")
    u.email_verifie = True
    u.save()
    client.force_login(u)
    return client


@pytest.mark.django_db
def test_chaque_question_affiche_sa_figure(client):
    client = _connecte(client)
    client.post(reverse("fluides_demarrer"))
    p = PartieFluides.objects.get()
    for k, q in enumerate(presentation.questions_fluides(p)):
        page = client.get(reverse("fluides_partie", args=[p.pk])).content.decode()
        assert 'class="fig-question"' in page and 'class="fig-calque"' in page
        client.post(reverse("fluides_partie", args=[p.pk]), {"choix": q.reponse, "rang": k})
    client.post(reverse("moteur_demarrer"))
    m = PartieMoteur.objects.get()
    for k, q in enumerate(presentation.questions_moteur(m)):
        page = client.get(reverse("moteur_partie", args=[m.pk])).content.decode()
        assert "compresseur/coupe-clair.svg" in page
        assert (page.count("data-borne=") == 3) == (q.type in ("commun", "demarrage"))
        client.post(reverse("moteur_partie", args=[m.pk]), {"choix": q.reponse, "rang": k})
