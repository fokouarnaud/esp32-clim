"""US-H5.6 (PRD-8.10, JF3) : moteur du compresseur et cheval-vapeur.

CV ↔ W (constante nommée 735,5 W), ordre de grandeur du courant I ≈ P / (η · U · cos φ) avec les facteurs du banc
(une seule source), bornes C / R / S trouvées à l'ohmmètre (C-R + C-S = R-S), bobinage coupé. Questions tirées de la
graine (NJ4), une seule bonne réponse, boutons mélangés ; partie en base (G19)."""
from fractions import Fraction

import pytest
from django.urls import reverse

from enquetes import donnees
from enquetes.logique.moteur import CV_W, TYPES, question_moteur, serie_moteur
from enquetes.models import PartieMoteur

REGLES = donnees.regles()["moteur"]
BANC = donnees.banc_selection()


def _q(g):
    return question_moteur(g, BANC, REGLES)


def test_constante_du_cheval_vapeur():
    assert CV_W == 735.5


def test_meme_graine_meme_question_et_tous_les_types():
    assert _q(9) == _q(9)
    assert {_q(g).type for g in range(1, 300)} == set(TYPES)


@pytest.mark.parametrize("g", range(1, 250))
def test_une_seule_bonne_reponse_et_physique(g):
    q = _q(g)
    assert q.reponse in q.choix and len(set(q.choix)) == len(q.choix) >= 2
    c = BANC["compresseur"]
    if q.type == "watts":
        assert q.reponse == str(round(float(Fraction(q.cv)) * CV_W))
    elif q.type == "courant":
        i = float(Fraction(q.cv)) * CV_W / (c["rendement_moteur"] * c["tension_v"] * c["cos_phi"])
        assert float(q.reponse) == pytest.approx(i, abs=0.05)
    elif q.type in ("commun", "demarrage"):
        m = q.mesures  # {"12": Ω, "13": Ω, "23": Ω}
        plus_grande = max(m, key=m.get)
        assert m[plus_grande] == pytest.approx(sum(v for k, v in m.items() if k != plus_grande))  # C-R + C-S = R-S
        commun = ({"1", "2", "3"} - set(plus_grande)).pop()
        if q.type == "commun":
            assert q.reponse == commun
        else:
            cs = max((k for k in m if commun in k), key=m.get)
            assert q.reponse == (set(cs) - {commun}).pop()
    else:  # bobinage : une paire ouverte (None) désigne le bobinage coupé
        ouvertes = [k for k, v in q.mesures.items() if v is None]
        assert (q.reponse == "sain") == (not ouvertes)


def test_les_boutons_changent_de_place():
    qs = [_q(g) for g in range(1, 400)]
    assert sum(q.choix[0] == q.reponse for q in qs) / len(qs) < 0.45


def test_serie_sans_repetition():
    s = serie_moteur(5, BANC, REGLES)
    assert len(s) == REGLES["nb_questions"] and len({(q.type, q.cle) for q in s}) == len(s)


# ------------------------------------------------------------------ pages
def _connecte(client):
    from django.contrib.auth import get_user_model
    u = get_user_model().objects.create_user("eleve_mot", email="eleve_mot@exemple.cm", password="givre-capillaire-2026")
    u.email_verifie = True
    u.save()
    client.force_login(u)
    return client


@pytest.mark.django_db
def test_partie_complete_et_bornes_touchables(client):
    client = _connecte(client)
    assert client.get(reverse("moteur")).status_code == 200
    client.post(reverse("moteur_demarrer"))
    p = PartieMoteur.objects.get()
    s = serie_moteur(p.graine, BANC, REGLES)
    vu_bornes = False
    for k, q in enumerate(s):
        page = client.get(reverse("moteur_partie", args=[p.pk])).content.decode()
        if q.type in ("commun", "demarrage"):
            vu_bornes = True
            assert page.count('data-borne=') == 3 and "Ω" in page
        client.post(reverse("moteur_partie", args=[p.pk]), {"choix": q.reponse, "rang": k})
    p.refresh_from_db()
    assert p.fin and p.bonnes == len(s) and p.etoiles == 3
    assert vu_bornes or not any(q.type in ("commun", "demarrage") for q in s)


@pytest.mark.django_db
def test_isolation_et_lien_depuis_le_jeu_des_fluides(client):
    client = _connecte(client)
    assert reverse("moteur") in client.get(reverse("fluides")).content.decode()
    from django.contrib.auth import get_user_model
    autre = get_user_model().objects.create_user("autre_mot", email="autre_mot@exemple.cm", password="givre-capillaire-2026")
    q = PartieMoteur.objects.create(utilisateur=autre, graine=4)
    assert client.get(reverse("moteur_partie", args=[q.pk])).status_code == 404
