"""US-H3.19 (PRD-8.9, P-02) : questions éclair de 20 s entre deux tournées.

- CA1 : types « Tsat d'une pression », « quelle panne est impossible ? », « désigner l'organe », « sens de l'air » ;
  générés depuis les tables du firmware, la matrice, les voies PRD-4 et la référence saine des séries, jamais écrits
  à la main ; chaque question est traçable jusqu'à sa source (NJ13).
- CA2 : 2 à 5 choix, réponse en un appui, retour immédiat (fragment htmx) ; même graine = même question (NJ4)."""
import re
import time

import pytest
from django.urls import reverse

from enquetes import donnees
from enquetes.logique.atelier import tsat_appli
from enquetes.logique.eclair import TYPES, generer_question, idees_recues
from enquetes.logique.modele import ORGANES

from .test_i18n import _sans_francais, client_en  # noqa: F401 (fixture)
from .test_vues import _connecte

GRAINES = range(1, 401)


def _q(graine):
    _, reference = donnees.series()
    return generer_question(graine, donnees.catalogue(), reference, donnees.regles()["eclair"], idees_recues())


def test_meme_graine_meme_question():
    assert _q(42) == _q(42)
    assert _q(42) != _q(43)


def test_les_cinq_types_sont_tires():
    assert set(TYPES) == {"tsat", "impossible", "organe", "air", "vraifaux"}  # vraifaux : US-H3.27
    assert {_q(g).type for g in GRAINES} == set(TYPES)


def test_deux_a_cinq_choix_distincts_dont_la_reponse():
    for g in GRAINES:
        q = _q(g)
        assert 2 <= len(q.choix) <= 5, g
        assert len(set(q.choix)) == len(q.choix), g
        assert q.reponse in q.choix, g
        assert q.source, g


def _par_type(t):
    return [q for q in (_q(g) for g in GRAINES) if q.type == t]


def test_tracabilite_tsat_tables_du_firmware():
    for q in _par_type("tsat"):
        table = donnees.catalogue()["fluides_pt"][q.cible["fluide"]]
        attendu = tsat_appli(table, q.cible["cote"], q.cible["p_rel"])
        assert attendu is not None and abs(float(q.reponse) - attendu) <= 0.5, q
        assert q.cible["p_rel"] > 0  # pression relative lue au manifold
        assert "tables_fluides.h" in q.source


def test_tracabilite_panne_impossible_matrice_du_firmware():
    matrice = {d["code"]: d["symptomes"] for d in donnees.catalogue()["defauts"]}
    oppose = {"H": "B", "B": "H"}
    for q in _par_type("impossible"):
        g, t = q.cible["grandeur"], q.cible["tendance"]
        assert matrice[q.reponse][g] == oppose[t], q
        for c in q.choix:
            if c != q.reponse:
                assert matrice[c][g] == t, q
        assert "matrice.cpp" in q.source


def test_tracabilite_organe_voies_prd4():
    voies = {o["code"]: o["voies"] for o in ORGANES}
    for q in _par_type("organe"):
        porteurs = [o for o, v in voies.items() if q.cible["voie"] in v]
        assert porteurs == [q.reponse], q  # une seule bonne réponse possible
        assert "MANIFOLD" not in q.choix


def test_tracabilite_sens_de_l_air_reference_saine():
    _, ref = donnees.series()
    for q in _par_type("air"):
        if q.cible["organe"] == "CDS":  # Tsat cond > air d'entrée : l'air se réchauffe
            assert ref["APP_CD"]["moyenne"] > 0 and q.reponse == "chaud"
        else:  # enceinte plus chaude que l'évaporation : l'air se refroidit
            assert ref["T_AMB"]["moyenne"] - ref["BP"]["moyenne"] > 0 and q.reponse == "froid"
        assert set(q.choix) == {"chaud", "froid", "egal"}


# ------------------------------------------------------------------ vues


@pytest.mark.django_db
def test_il_faut_un_compte_pour_jouer(client):
    r = client.get(reverse("eclair"))
    assert r.status_code == 302 and "connexion" in r["Location"]


@pytest.mark.django_db
def test_une_question_par_ecran_un_appui_par_choix(client):
    client = _connecte(client)
    r = client.get(reverse("eclair"))
    assert r.status_code == 302
    graine = int(r["Location"].rstrip("/").split("/")[-1])
    html = client.get(r["Location"]).content.decode()
    q = _q(graine)
    boutons = re.findall(r'<button[^>]*name="choix" value="([^"]+)"', html)
    assert boutons == list(q.choix)
    assert 'hx-post="' in html
    assert len(html.encode()) < 20_000  # NJ12 : page légère (figure non servie)


@pytest.mark.django_db
def test_bonne_et_mauvaise_reponse_ont_un_retour_immediat(client):
    client = _connecte(client)
    q = _q(7)
    url = reverse("eclair_question", args=[7])
    client.get(url)
    juste = client.post(url, {"choix": q.reponse}, HTTP_HX_REQUEST="true").content.decode()
    assert "<html" not in juste and 'data-juste="oui"' in juste
    assert reverse("eclair") in juste  # question suivante en un appui
    faux = next(c for c in q.choix if c != q.reponse)
    rate = client.post(url, {"choix": faux}, HTTP_HX_REQUEST="true").content.decode()
    assert 'data-juste="non"' in rate and 'data-reponse="' + q.reponse + '"' in rate
    assert "Vous avez choisi" in rate  # le retour rappelle le choix de l'élève


@pytest.mark.django_db
def test_un_choix_inconnu_est_refuse(client):
    client = _connecte(client)
    r = client.post(reverse("eclair_question", args=[7]), {"choix": "F99"})
    assert r.status_code == 400


@pytest.mark.django_db
def test_au_dela_du_temps_la_reponse_est_signalee_tardive(client, monkeypatch):
    client = _connecte(client)
    q = _q(9)
    url = reverse("eclair_question", args=[9])
    client.get(url)
    duree = donnees.regles()["eclair"]["duree_s"]
    vrai = time.time
    monkeypatch.setattr(time, "time", lambda: vrai() + duree + 1)
    html = client.post(url, {"choix": q.reponse}, HTTP_HX_REQUEST="true").content.decode()
    assert 'data-tardif="oui"' in html


@pytest.mark.django_db
def test_reponse_serveur_en_moins_de_300_ms(client):
    client = _connecte(client)
    url = reverse("eclair_question", args=[11])
    client.get(url)
    t0 = time.perf_counter()
    client.post(url, {"choix": _q(11).reponse}, HTTP_HX_REQUEST="true")
    assert time.perf_counter() - t0 < 0.3  # NJ12


@pytest.mark.django_db
def test_la_carte_propose_les_questions_eclair(client):
    client = _connecte(client)
    assert reverse("eclair") in client.get(reverse("carte")).content.decode()


@pytest.mark.django_db
def test_questions_eclair_en_anglais_sans_phrase_francaise(client_en):  # noqa: F811
    pages = []
    for g in range(1, 40):
        url = reverse("eclair_question", args=[g])
        pages.append(client_en.get(url))
        pages.append(client_en.post(url, {"choix": _q(g).choix[0]}, HTTP_HX_REQUEST="true"))
    trouvees = sorted({p for r in pages for p in _sans_francais(r.content.decode())})
    assert trouvees == []
