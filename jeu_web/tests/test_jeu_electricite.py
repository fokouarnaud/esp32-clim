"""US-H4.5 (PRD-8.9, P-21, G36) : jeu « Électricité du groupe », distinct du jeu capillaire.

- Mesures (multimètre U_SEC, pinces I_CMP et I_VEV) lues dans une série à un instant tiré (NJ4) ; tendance attendue =
  codage du moteur (coderSymptome) sur la série, jamais recopiée.
- Coupure : seuils ParametresSurete extraits du firmware ; le boîtier ne coupe que sur HP, I ou U (US-C1).
- Protections du schéma de puissance : electricite.json, sourcé (livre.pdf p. 4-5), à valider par l'encadreur."""
import pytest
from django.urls import reverse

from enquetes import donnees
from enquetes.logique.electricite import question_elec, reponse_coupure, serie_elec
from enquetes.logique.symptomes import coder_symptome
from enquetes.models import PartieElec

from .test_vues import _connecte

REGLES = {"nb_questions": 8, "nb_choix": 4, "etoiles": [4, 6, 8]}


def _q(g):
    series, ref = donnees.series()
    return question_elec(g, series, ref, donnees.catalogue(), donnees.electricite(), REGLES)


def test_seuils_de_surete_extraits_du_firmware():
    s = donnees.catalogue()["surete"]
    assert s == {"hp_max_bar": 26.0, "i_max_a": 8.0, "u_min_v": 180.0, "anti_court_cycle_s": 300, "max_coupures_par_heure": 3}


def test_meme_graine_meme_question_et_tous_les_types_sortent():
    assert _q(11) == _q(11)
    assert {_q(g).type for g in range(1, 300)} == {"tension", "courant", "ventilateur", "coupure", "protection"}


@pytest.mark.parametrize("g", range(1, 250))
def test_reponse_attendue_tiree_des_donnees(g):
    q = _q(g)
    series, ref = donnees.series()
    moteur, surete = donnees.catalogue()["moteur"], donnees.catalogue()["surete"]
    assert q.reponse in q.choix and len(q.choix) == len(set(q.choix))
    if q.type == "tension":
        u = q.mesures["U_SEC"]
        attendu = "coupe" if u < surete["u_min_v"] else {"N": "normale", "B": "basse", "H": "haute"}[
            coder_symptome(u, ref["U_SEC"], moteur["k_sigma"], moteur["planchers"]["U_SEC"])]
        assert q.reponse == attendu
    elif q.type == "courant":
        n = q.mesures["I_CMP"] / moteur["courant_nominal_a"]
        assert q.reponse == coder_symptome(n, ref["I_CMP"], moteur["k_sigma"], moteur["planchers"]["I_CMP"])
    elif q.type == "ventilateur":
        assert q.reponse == ("arret" if coder_symptome(q.mesures["I_VEV"], ref["I_VEV"], moteur["k_sigma"],
                                                       moteur["planchers"]["I_VEV"]) == "B" else "marche")
    elif q.type == "coupure":
        assert q.reponse == reponse_coupure(q.mesures, surete)
    else:
        item = next(i for i in donnees.electricite()["protections"] if i["code"] == q.protection)
        assert q.reponse == "0" and len(q.choix) == 1 + len(item["distracteurs"])


def test_coupure_seulement_sur_les_trois_conditions_du_firmware():
    s = donnees.catalogue()["surete"]
    sain = {"P_HP": 18.0, "I_CMP": 3.0, "U_SEC": 220.0}
    assert reponse_coupure(sain, s) == "non"
    assert reponse_coupure({**sain, "U_SEC": 175.0}, s) == "u_min"
    assert reponse_coupure({**sain, "P_HP": 26.5}, s) == "hp_max"
    assert reponse_coupure({**sain, "I_CMP": 8.5}, s) == "i_max"
    assert reponse_coupure({**sain, "U_SEC": None}, s) == "non"  # une mesure invalide ne coupe jamais


def test_en_f9_le_boitier_coupe_sur_sous_tension():
    qs = [_q(g) for g in range(1, 600)]
    f9 = [q for q in qs if q.type == "coupure" and q.cas == "F9"]
    assert f9 and all(q.reponse == "u_min" for q in f9)
    f5 = [q for q in qs if q.type == "ventilateur" and q.cas == "F5"]
    assert f5 and all(q.reponse == "arret" for q in f5)


@pytest.mark.parametrize("g", range(1, 60))
def test_une_partie_sans_doublon(g):
    series, ref = donnees.series()
    s = serie_elec(g, series, ref, donnees.catalogue(), donnees.electricite(), REGLES)
    cles = [(q.type, q.protection or q.cas) for q in s]
    assert len(s) == REGLES["nb_questions"] == len(set(cles))


def test_protections_sourcees_bilingues_et_a_valider():
    e = donnees.electricite()
    assert e["source"] and e["valide_encadreur"] is False
    assert {i["code"] for i in e["protections"]} == {"courbe_d", "contacteur", "differentiel", "filtre_rc", "redemarrage"}
    for i in e["protections"]:
        for champ in ("question", "reponse", "explication"):
            assert i[champ]["fr"] and i[champ]["en"]
        assert len(i["distracteurs"]) >= 2 and all(d["fr"] and d["en"] for d in i["distracteurs"])
        assert i["source"]
    redem = next(i for i in e["protections"] if i["code"] == "redemarrage")
    assert "%(min)s" in redem["reponse"]["fr"]  # durée lue dans le firmware, pas écrite


def test_les_reglages_viennent_de_regles_jeu():
    assert donnees.regles()["electricite"] == REGLES


def test_tant_que_le_contenu_n_est_pas_relu_le_bandeau_reste():
    from enquetes import presentation
    assert presentation.contenu_a_valider() is True


# ------------------------------------------------------------------ vues
def _partie(client):
    assert client.post(reverse("elec_demarrer")).status_code == 302
    return PartieElec.objects.latest("debut")


def _serie(p):
    series, ref = donnees.series()
    return serie_elec(p.graine, series, ref, donnees.catalogue(), donnees.electricite(), REGLES)


@pytest.mark.django_db
def test_une_partie_complete_puis_le_bilan(client):
    client = _connecte(client)
    p = _partie(client)
    for k, q in enumerate(_serie(p)):
        client.post(reverse("elec_partie", args=[p.pk]), {"choix": q.reponse if k < 7 else "faux", "rang": k})
    p.refresh_from_db()
    assert p.fin is not None and p.bonnes == 7 and p.etoiles == 2
    html = client.get(reverse("elec_partie", args=[p.pk])).content.decode()
    revoir = html.split('class="pt-revoir', 1)[1].split("</ul>", 1)[0]
    assert revoir.count("<li") == 1
    q = _serie(p)[7]
    assert revoir.count('class="elec-situation"') == 1  # le bilan rappelle la mesure ou la question


@pytest.mark.django_db
def test_la_question_montre_l_instrument_du_technicien(client):
    client = _connecte(client)
    p = _partie(client)
    for g in range(1, 400):
        p.graine = g
        p.save()
        q = _serie(p)[0]
        if q.type in ("tension", "courant", "ventilateur"):
            break
    html = client.get(reverse("elec_partie", args=[p.pk])).content.decode()
    attendu = {"tension": "multimetre", "courant": "pince_amperemetrique", "ventilateur": "pince_amperemetrique"}[q.type]
    assert f'data-instrument="{attendu}"' in html
    jeu = html.split('id="elec"', 1)[1]
    assert "CF-DDF" not in jeu and "firmware" not in jeu.lower() and "moteur" not in jeu.lower()


@pytest.mark.django_db
def test_le_retour_explique_la_protection(client):
    client = _connecte(client)
    p = _partie(client)
    for g in range(1, 400):
        p.graine = g
        p.save()
        if _serie(p)[0].type == "protection":
            break
    q = _serie(p)[0]
    client.post(reverse("elec_partie", args=[p.pk]), {"choix": q.reponse, "rang": 0})
    html = client.get(reverse("elec_partie", args=[p.pk])).content.decode()
    item = next(i for i in donnees.electricite()["protections"] if i["code"] == q.protection)
    retour = html.split('class="pt-retour', 1)[1].split("</div>", 1)[0].replace("&#x27;", "'")
    assert item["explication"]["fr"] in retour and item["reponse"]["fr"].split(" :")[0] in retour  # réponse puis pourquoi


@pytest.mark.django_db
def test_la_partie_d_un_autre_eleve_est_introuvable(client):
    from django.contrib.auth import get_user_model
    autre = get_user_model().objects.create_user("autre_elec", email="autre_elec@exemple.cm", password="givre-capillaire-2026")
    p = PartieElec.objects.create(utilisateur=autre, graine=5)
    assert _connecte(client).get(reverse("elec_partie", args=[p.pk])).status_code == 404


@pytest.mark.django_db
def test_le_catalogue_presente_le_jeu(client):
    html = _connecte(client).get(reverse("accueil")).content.decode()
    html = client.get(reverse("quiz")).content.decode()  # G39 : quiz regroupés
    assert 'data-quiz="elec"' in html and reverse("elec") in html


def test_on_ne_gagne_pas_en_appuyant_toujours_sur_le_meme_bouton():
    """Critique UX (08/12/2026) : choix dans un ordre fixe = 7 / 8 en appuyant toujours sur le premier."""
    series, ref = donnees.series()
    qs = [q for g in range(1, 120) for q in serie_elec(g, series, ref, donnees.catalogue(), donnees.electricite(), REGLES)]
    for rang in range(2):
        part = sum(q.choix[rang] == q.reponse for q in qs if len(q.choix) > rang) / len(qs)
        assert part < 0.45, (rang, part)
