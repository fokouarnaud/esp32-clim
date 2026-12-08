"""Parcours du joueur côté serveur : carte, manche, indices (htmx), réponse, résultat, examen, CSV.

G19 : jouer exige un compte ; ici, chaque test joue avec un élève connecté (fixture « client »)."""
import re

import pytest
from django.contrib.auth import get_user_model
from django.test import Client
from django.urls import reverse

from enquetes import donnees
from enquetes.logique.notation import ACTION_AUCUNE
from enquetes.models import Manche, ResultatNiveau

pytestmark = pytest.mark.django_db
HTMX = {"HTTP_HX_REQUEST": "true"}


def _connecte(client, identifiant="eleve"):
    u = get_user_model().objects.create_user(identifiant, email=f"{identifiant}@exemple.cm", password="givre-capillaire-2026")
    client.force_login(u)
    return client


@pytest.fixture
def client(client):
    return _connecte(client)


def jouer(client, code="N0"):
    from enquetes.logique.modele import NIVEAUX
    u = get_user_model().objects.get(pk=client.session["_auth_user_id"])
    for n in NIVEAUX:  # les tournées N0, N1 (G23, G24) ouvrent la suite : on suppose réussis les niveaux précédents
        if n.code == code:
            break
        ResultatNiveau.objects.get_or_create(utilisateur=u, niveau_code=n.code, defaults={"meilleures_etoiles": 3, "tentatives": 1, "derniere_date": "2026-12-05"})
    r = client.post(reverse("jouer", args=[code]))
    assert r.status_code == 302, r.status_code
    return Manche.objects.latest("debut")


# ------------------------------------------------------------------ carte
def test_carte_affiche_les_17_niveaux_en_francais_par_defaut(client):
    r = client.get(reverse("carte"))
    html = r.content.decode()
    assert r.status_code == 200 and '<html lang="fr"' in html
    assert len(re.findall(r'data-niveau="', html)) == 17
    assert "Trouvez la panne" in html


def test_seul_n0_est_ouvert_au_depart(client):
    html = client.get(reverse("carte")).content.decode()
    assert re.search(r'data-niveau="N0"[^>]*>', html) and not re.search(r'data-niveau="N0"[^>]*disabled', html)
    assert re.search(r'data-niveau="N1"[^>]*disabled', html)


def test_la_langue_anglaise_se_choisit_et_se_garde(client):
    r = client.post(reverse("set_language"), {"language": "en", "next": reverse("carte")})
    assert r.status_code == 302
    html = client.get(reverse("carte")).content.decode()
    assert '<html lang="en"' in html and "Find the fault" in html and "Trouvez la panne" not in html


def test_le_navigateur_anglais_recoit_l_anglais(client):
    html = client.get(reverse("carte"), HTTP_ACCEPT_LANGUAGE="en-US,en;q=0.9").content.decode()
    assert '<html lang="en"' in html


def test_aucune_ressource_externe(client):
    html = client.get(reverse("carte")).content.decode()
    assert not re.search(r'\b(src|href)="https?://', html)


# ------------------------------------------------------------------ manche
def test_jouer_un_niveau_verrouille_est_refuse(client):
    assert client.post(reverse("jouer", args=["N1"])).status_code == 403
    assert client.post(reverse("jouer", args=["ZZ"])).status_code == 404


def test_jouer_cree_une_manche_et_affiche_l_enquete(client):
    m = jouer(client, "P1")
    r = client.get(reverse("manche", args=[m.pk]))
    html = r.content.decode()
    assert r.status_code == 200 and "0 min sur le terrain" in html and "data-figure" in html  # US-H3.24
    from enquetes.presentation import figure_empreinte  # US-H3.32 : la figure est servie à part, une fois
    assert 'data-organe="EVA"' in client.get(reverse("figure", args=[figure_empreinte()])).content.decode()
    assert f"graine {m.graine}" in html


def test_les_adresses_des_manches_et_examens_portent_un_uuid(client):
    import uuid
    m = jouer(client)
    assert isinstance(m.pk, uuid.UUID) and str(m.pk) in reverse("manche", args=[m.pk])
    client.post(reverse("examen"))
    assert isinstance(Manche.objects.latest("debut").examen.pk, uuid.UUID)


def test_une_manche_n_est_visible_que_par_son_joueur(client):
    m = jouer(client)
    autre = _connecte(Client(), "autre")
    assert autre.get(reverse("manche", args=[m.pk])).status_code == 404
    assert autre.post(reverse("indice", args=[m.pk]), {"famille": "mesure", "cible": "SC"}).status_code == 404


def test_ouvrir_un_indice_debite_et_renvoie_un_fragment_htmx(client):
    m = jouer(client, "P1")
    r = client.post(reverse("indice", args=[m.pk]), {"famille": "mesure", "cible": "SC"}, **HTMX)
    html = r.content.decode()
    assert r.status_code == 200 and "<html" not in html
    # US-H3.24 : SC = raccorder le manifold (HP) + pince T_LIQ
    assert "13 min sur le terrain" in html and 'hx-swap-oob="true"' in html and "Sous-refroidissement" in html
    r2 = client.post(reverse("indice", args=[m.pk]), {"famille": "mesure", "cible": "SC"}, **HTMX)
    assert "13 min sur le terrain" in r2.content.decode() and m.indices.count() == 1


def test_un_indice_invalide_est_refuse(client):
    m = jouer(client, "P1")
    assert client.post(reverse("indice", args=[m.pk]), {"famille": "magie", "cible": "SC"}).status_code == 400
    assert client.post(reverse("indice", args=[m.pk]), {"famille": "toucher", "cible": "XYZ"}).status_code == 400


def test_sans_htmx_ouvrir_un_indice_revient_a_la_page(client):
    m = jouer(client, "P1")
    r = client.post(reverse("indice", args=[m.pk]), {"famille": "toucher", "cible": "FDS"})
    assert r.status_code == 302 and r["Location"].startswith(reverse("manche", args=[m.pk]))


def test_repondre_note_enregistre_et_montre_la_fiche(client):
    m = jouer(client, "P1")
    client.post(reverse("indice", args=[m.pk]), {"famille": "mesure", "cible": "SC"})
    from enquetes.services import enquete
    cas = enquete(m).tiree.diagnostic_attendu  # P1 : F1 ou F6 selon la graine
    r = client.post(reverse("reponse", args=[m.pk]), {"defaut": cas, "action": donnees.defaut(cas)["actions_depannage"][0]})
    assert r.status_code == 302 and r["Location"] == reverse("resultat", args=[m.pk])
    m.refresh_from_db()
    assert m.etoiles == 3 and m.defaut_choisi == cas and m.fin is not None
    html = client.get(reverse("resultat", args=[m.pk])).content.decode()
    assert "Bien vu" in html and "Comment trancher" in html
    assert ResultatNiveau.objects.get(niveau_code="P1").meilleures_etoiles == 3
    # une manche close ne se rejoue pas
    client.post(reverse("reponse", args=[m.pk]), {"defaut": "F3", "action": "x"})
    m.refresh_from_db()
    assert m.defaut_choisi == cas


def test_reponse_incomplete_refusee(client):
    m = jouer(client)
    assert client.post(reverse("reponse", args=[m.pk]), {"defaut": "F99", "action": ""}).status_code == 400


def test_la_progression_garde_les_etoiles_de_l_atelier_pas_celles_du_bareme_a_points(client):
    """Régression (05/12/2026) : un N0 répondu sans aucun calcul affichait 0 ★ mais enregistrait 3 ★ et ouvrait N1."""
    u = get_user_model().objects.get(username="eleve")
    m = jouer(client)
    client.post(reverse("reponse", args=[m.pk]), {"defaut": "NORMAL", "action": ACTION_AUCUNE})
    m.refresh_from_db()
    assert m.etoiles == 0
    assert ResultatNiveau.objects.get(utilisateur=u, niveau_code="N0").meilleures_etoiles == 0
    assert client.post(reverse("jouer", args=["N1"])).status_code == 403


def test_effacer_la_progression(client):
    m = jouer(client)
    client.post(reverse("reponse", args=[m.pk]), {"defaut": "NORMAL", "action": ACTION_AUCUNE})
    client.post(reverse("effacer"))
    assert not ResultatNiveau.objects.exists()


# ------------------------------------------------------------------ examen
def test_examen_complet_bilan_et_csv(client):
    r = client.post(reverse("examen"))
    assert r.status_code == 302
    premiere = Manche.objects.latest("debut")
    examen = premiere.examen
    for _ in range(11):
        m = examen.manches.filter(fin__isnull=True).get()
        r = client.post(reverse("reponse", args=[m.pk]), {"defaut": "NORMAL", "action": ACTION_AUCUNE})
    assert r["Location"] == reverse("bilan", args=[examen.pk])
    html = client.get(reverse("bilan", args=[examen.pk])).content.decode()
    assert "Matrice de confusion" in html and "1 / 11" in html
    csv = client.get(reverse("csv", args=[examen.pk]))
    lignes = csv.content.decode().strip().split("\n")
    assert csv["Content-Type"].startswith("text/csv") and len(lignes) == 12
    assert lignes[0] == "date;profil;cas_reel;cas_choisi;action_ok;etoiles;duree_s"


# ------------------------------------------------------------------ sécurité
def test_post_sans_jeton_csrf_refuse():
    c = Client(enforce_csrf_checks=True)
    assert c.post(reverse("jouer", args=["N0"])).status_code == 403


def test_la_figure_recoit_le_profil_de_titre_de_vapeur_du_serpentin(client):
    import json
    import re as _re
    html = client.get(reverse("carte")).content.decode()
    donnees = json.loads(_re.search(r'<script id="etat-figure" type="application/json">(.*?)</script>', html, _re.S).group(1))
    profil = donnees["titre"]
    assert profil[0] == 0.2 and profil[-1] == 1.0 and len(profil) == 21


# ------------------------------------------------------------------ fenêtre d'aide
def _aide(html: str) -> str:
    import re as _re
    return _re.search(r'<dialog class="aide".*?</dialog>', html, _re.S).group(0)


def test_l_aide_a_un_bouton_fermer_en_haut(client):
    aide = _aide(client.get(reverse("carte")).content.decode())
    assert 'class="aide-fermer"' in aide and aide.index("aide-fermer") < aide.index("aide-etapes")


def test_l_aide_prend_les_couts_des_indices_dans_les_regles(client, settings):
    from enquetes import donnees
    tv = donnees.regles()["temps_virtuel"]  # US-H3.24 : durées des gestes
    regles = {**donnees.regles(), "temps_virtuel": {**tv, "regarder_min": 17}}
    donnees.regles.cache_clear() if hasattr(donnees.regles, "cache_clear") else None
    import unittest.mock as mock
    with mock.patch.object(donnees, "regles", return_value=regles):
        aide = _aide(client.get(reverse("carte")).content.decode())
    assert "regarder 17 min" in aide


def test_l_aide_s_ouvre_sur_son_titre(client):
    aide = _aide(client.get(reverse("carte")).content.decode())
    assert 'id="titre-aide" tabindex="-1"' in aide


# ------------------------------------------------------------------ évaporateur : ce que dit « Regarder » pour chaque cas
@pytest.mark.parametrize("cas, attendus", [
    ("NORMAL", ["80 % de liquide", "95 % du serpentin", "givre léger"]),
    ("F1", ["55 % de liquide", "15 % du serpentin", "givré sur les 15 premiers %", "sec"]),
    ("F6", ["60 % de liquide", "15 % du serpentin", "givré sur les 15 premiers %"]),
    ("F2", ["88 % de liquide", "ressort encore", "10 %"]),
    ("F4", ["glace sur toute la hauteur", "3 %"]),
    ("F5", ["glace sur toute la hauteur", "5 %"]),
    ("F7", ["75 % de liquide", "60 % du serpentin"]),
])
def test_regarder_l_evaporateur_donne_liquide_vapeur_et_zone_givree(cas, attendus):
    from enquetes.logique.etat_figure import etat_figure
    from enquetes.textes import observation
    texte = observation("EVA", etat_figure(cas)).lower()
    for a in attendus:
        assert a.lower() in texte, (cas, a, texte)


def test_le_profil_de_liquide_n_est_pas_masque_par_un_halo_uniforme():
    """Évaporateur regardé : seul le liquide (épaisseur = part de liquide) se lit sur le serpentin ;
    un halo d'épaisseur constante jusqu'au front masquait le dégradé (téléphone, thème sombre)."""
    from pathlib import Path
    css = (Path(__file__).resolve().parent.parent / "enquetes" / "static" / "enquetes" / "jeu.css").read_text(encoding="utf-8")
    assert re.search(r"svg\[data-front-visible\] \.jeu-serpentin-givre \{ stroke-opacity: 0; \}", css)



def _donnees_figure(html):
    import json
    return json.loads(re.search(r'<script id="etat-figure" type="application/json">(.*?)</script>', html, re.S).group(1))


def test_aucun_niveau_ne_revele_la_figure_d_emblee(client):
    """G23 : même en N0, on sent et on voit en touchant et en regardant (gratuitement en N0)."""
    m = jouer(client, "N0")
    assert _donnees_figure(client.get(reverse("manche", args=[m.pk])).content.decode())["tout_visible"] is False
    client.post(reverse("examen"))
    ex = Manche.objects.latest("debut")
    assert _donnees_figure(client.get(reverse("manche", args=[ex.pk])).content.decode())["tout_visible"] is False


def test_la_zone_liquide_vapeur_de_l_evaporateur_se_voit_a_tous_les_niveaux():
    """Décision du 05/12/2026 : le profil liquide/vapeur du serpentin (trait épais à l'entrée côté capillaire,
    de plus en plus fin vers l'aspiration, front d'évaporation) est toujours dessiné, en N0 comme en N1-N10,
    paires et examen. Seuls le givre et les teintes restent des indices à ouvrir."""
    from pathlib import Path
    js = (Path(__file__).resolve().parent.parent / "enquetes" / "static" / "enquetes" / "jeu.js").read_text(encoding="utf-8")
    corps = js[js.index("function maj()"):js.index("// ---------------------------------------------------------------- horloge")]
    assert "liquide(false)" not in corps and "liquide(true)" in corps
    assert 'data-front-visible", voit("EVA")' not in corps
    assert 'dataset.phase = "masque"' not in corps


def test_apres_le_front_la_vapeur_seche_surchauffee_se_distingue_et_le_givre_de_l_evaporateur_se_voit():
    """N1 (fuite) doit ressembler à une fuite sans ouvrir d'indice : givre à l'entrée seulement, liquide sur
    quelques centimètres, puis vapeur sèche surchauffée (pointillés tièdes, pas bleus) sur le reste du serpentin."""
    from pathlib import Path
    from enquetes.textes import PHASES
    base = Path(__file__).resolve().parent.parent / "enquetes" / "static" / "enquetes"
    js = (base / "jeu.js").read_text(encoding="utf-8")
    css = (base / "jeu.css").read_text(encoding="utf-8")
    assert 'surchauffe.dataset.phase = "vapeur-surchauffee"' in js
    assert re.search(r'\.jeu-flux\[data-phase="vapeur-surchauffee"\] \{[^}]*stroke: var\(--eva-surchauffe\)', css)
    assert "vapeur-surchauffee" in PHASES
    assert 'code === "EVA" || voit(code)' in js  # givre de l'évaporateur : toujours dessiné


@pytest.mark.parametrize("code", ["N0", "N1", "N2", "N3", "N4", "N5", "N6", "N7", "N8", "N9", "N10",
                                  "P1", "P2", "P3", "P4", "P5", "EX"])
def test_chaque_niveau_montre_l_evaporateur_de_son_propre_cas(client, code):
    """N1-N10, paires et examen : la figure (front d'évaporation, profil liquide/vapeur, givre) est celle du
    cas réellement tiré pour la manche, jamais un état fixe."""
    import datetime
    from enquetes.logique.etat_figure import etat_figure
    from enquetes.logique.modele import NIVEAUX
    from enquetes.presentation import profil_titre
    from enquetes.services import enquete
    u = get_user_model().objects.get(username="eleve")
    for n in NIVEAUX:
        ResultatNiveau.objects.create(utilisateur=u, niveau_code=n.code, meilleures_etoiles=3, tentatives=1,
                                      derniere_date=datetime.date.today())
    for _ in range(4):  # plusieurs tirages : paires et examen changent de cas
        if code == "EX":
            client.post(reverse("examen"))
            m = Manche.objects.latest("debut")
        else:
            m = jouer(client, code)
        cas = enquete(m).tiree.scenario_code
        figure = _donnees_figure(client.get(reverse("manche", args=[m.pk])).content.decode())
        attendu = etat_figure(cas)
        assert figure["etat"]["front_evaporation"] == attendu["front_evaporation"], (code, cas)
        assert figure["etat"]["givre"]["EVA"] == attendu["givre"]["EVA"], (code, cas)
        assert figure["titre"] == pytest.approx(profil_titre(attendu)), (code, cas)
