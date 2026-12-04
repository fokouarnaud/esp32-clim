"""Parcours du joueur côté serveur : carte, manche, indices (htmx), réponse, résultat, examen, CSV."""
import re

import pytest
from django.contrib.auth import get_user_model
from django.test import Client
from django.urls import reverse

from enquetes.logique.notation import ACTION_AUCUNE
from enquetes.models import Manche, ResultatNiveau

pytestmark = pytest.mark.django_db
HTMX = {"HTTP_HX_REQUEST": "true"}


def jouer(client, code="N0"):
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
    m = jouer(client)
    r = client.get(reverse("manche", args=[m.pk]))
    html = r.content.decode()
    assert r.status_code == 200 and "100 / 100" in html and 'data-organe="EVA"' in html
    assert f"graine {m.graine}" in html


def test_les_adresses_des_manches_et_examens_portent_un_uuid(client):
    import uuid
    m = jouer(client)
    assert isinstance(m.pk, uuid.UUID) and str(m.pk) in reverse("manche", args=[m.pk])
    client.post(reverse("examen"))
    assert isinstance(Manche.objects.latest("debut").examen.pk, uuid.UUID)


def test_une_manche_n_est_visible_que_par_son_joueur(client):
    m = jouer(client)
    autre = Client()
    assert autre.get(reverse("manche", args=[m.pk])).status_code == 404
    assert autre.post(reverse("indice", args=[m.pk]), {"famille": "mesure", "cible": "SC"}).status_code == 404


def test_ouvrir_un_indice_debite_et_renvoie_un_fragment_htmx(client):
    m = jouer(client)
    r = client.post(reverse("indice", args=[m.pk]), {"famille": "mesure", "cible": "SC"}, **HTMX)
    html = r.content.decode()
    assert r.status_code == 200 and "<html" not in html
    assert "95 / 100" in html and 'hx-swap-oob="true"' in html and "Sous-refroidissement" in html
    r2 = client.post(reverse("indice", args=[m.pk]), {"famille": "mesure", "cible": "SC"}, **HTMX)
    assert "95 / 100" in r2.content.decode() and m.indices.count() == 1


def test_un_indice_invalide_est_refuse(client):
    m = jouer(client)
    assert client.post(reverse("indice", args=[m.pk]), {"famille": "magie", "cible": "SC"}).status_code == 400
    assert client.post(reverse("indice", args=[m.pk]), {"famille": "toucher", "cible": "XYZ"}).status_code == 400


def test_sans_htmx_ouvrir_un_indice_revient_a_la_page(client):
    m = jouer(client)
    r = client.post(reverse("indice", args=[m.pk]), {"famille": "toucher", "cible": "FDS"})
    assert r.status_code == 302 and r["Location"].startswith(reverse("manche", args=[m.pk]))


def test_repondre_note_enregistre_et_montre_la_fiche(client):
    m = jouer(client)
    client.post(reverse("indice", args=[m.pk]), {"famille": "mesure", "cible": "SC"})
    r = client.post(reverse("reponse", args=[m.pk]), {"defaut": "NORMAL", "action": ACTION_AUCUNE})
    assert r.status_code == 302 and r["Location"] == reverse("resultat", args=[m.pk])
    m.refresh_from_db()
    assert m.etoiles == 3 and m.defaut_choisi == "NORMAL" and m.fin is not None
    html = client.get(reverse("resultat", args=[m.pk])).content.decode()
    assert "Bien vu" in html and "Comment trancher" in html
    assert client.session["progression"]["N0"]["meilleures_etoiles"] == 3
    # une manche close ne se rejoue pas
    client.post(reverse("reponse", args=[m.pk]), {"defaut": "F1", "action": "x"})
    m.refresh_from_db()
    assert m.defaut_choisi == "NORMAL"


def test_reponse_incomplete_refusee(client):
    m = jouer(client)
    assert client.post(reverse("reponse", args=[m.pk]), {"defaut": "F99", "action": ""}).status_code == 400


def test_joueur_connecte_progression_en_base(client):
    u = get_user_model().objects.create_user("bob", password="givre-capillaire-2026")
    client.force_login(u)
    m = jouer(client)
    client.post(reverse("reponse", args=[m.pk]), {"defaut": "NORMAL", "action": ACTION_AUCUNE})
    assert ResultatNiveau.objects.get(utilisateur=u, niveau_code="N0").meilleures_etoiles == 3
    assert client.post(reverse("jouer", args=["N1"])).status_code == 302


def test_effacer_la_progression(client):
    m = jouer(client)
    client.post(reverse("reponse", args=[m.pk]), {"defaut": "NORMAL", "action": ACTION_AUCUNE})
    client.post(reverse("effacer"))
    assert client.session.get("progression", {}) == {}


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
    couts = donnees.regles()["cout_par_famille"]
    regles = {**donnees.regles(), "cout_par_famille": {**couts, "courbe": 17}}
    donnees.regles.cache_clear() if hasattr(donnees.regles, "cache_clear") else None
    import unittest.mock as mock
    with mock.patch.object(donnees, "regles", return_value=regles):
        aide = _aide(client.get(reverse("carte")).content.decode())
    assert "courbes 17" in aide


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


@pytest.mark.django_db
def test_les_pages_html_sont_revalidees_a_chaque_visite(client):
    """Sans Cache-Control, le navigateur réaffichait une ancienne page pointant vers l'ancien jeu.js."""
    for url in (reverse("carte"), reverse("connexion")):
        cc = client.get(url)["Cache-Control"]
        assert "no-cache" in cc and "private" in cc, (url, cc)


def _donnees_figure(html):
    import json
    return json.loads(re.search(r'<script id="etat-figure" type="application/json">(.*?)</script>', html, re.S).group(1))


def test_n0_montre_l_armoire_saine_en_entier_les_autres_niveaux_masquent(client):
    """N0 apprend le cycle sain : évaporateur (liquide, givre) visible d'emblée. Ailleurs, le voir est un indice payant."""
    m = jouer(client, "N0")
    assert _donnees_figure(client.get(reverse("manche", args=[m.pk])).content.decode())["tout_visible"] is True
    client.post(reverse("examen"))
    ex = Manche.objects.latest("debut")
    assert _donnees_figure(client.get(reverse("manche", args=[ex.pk])).content.decode())["tout_visible"] is False
