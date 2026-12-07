"""Fluidité sur téléphone : la figure (809 tracés) ne doit pas occuper le fil principal en continu.

Mesuré le 05/12/2026 (Chrome, 360 px, processeur ralenti ×6) : avec l'animation CSS des flux (60 images/s)
et les hélices (22 images/s), le fil principal était occupé à 100 % au repos et la page ne suivait le doigt
qu'après ~600 ms. Règle : une seule horloge JavaScript à cadence limitée, en pause quand le doigt touche
l'écran, pendant le défilement et quand la figure est hors de l'écran."""
import re
from pathlib import Path

STATIQUE = Path(__file__).resolve().parent.parent / "enquetes" / "static" / "enquetes"
CSS = (STATIQUE / "jeu.css").read_text(encoding="utf-8")
JS = (STATIQUE / "jeu.js").read_text(encoding="utf-8")


def test_aucune_animation_css_sans_fin():
    assert "infinite" not in CSS


def test_une_seule_horloge_a_cadence_limitee():
    m = re.search(r"const IMAGE_MS = (\d+);", JS)
    assert m and int(m.group(1)) >= 60  # au plus ~16 images/s pour la figure
    assert JS.count("requestAnimationFrame(tourner)") == 0


def test_la_figure_se_met_en_pause_au_toucher_au_defilement_et_hors_ecran():
    for evenement in ("touchstart", "scroll"):
        assert re.search(rf'addEventListener\("{evenement}", [^\n]*passive: true', JS), evenement
    assert "IntersectionObserver" in JS and "visibilitychange" in JS


def test_aucun_ecouteur_tactile_bloquant():
    """Un écouteur touch/wheel non passif oblige le navigateur à attendre le script avant de défiler."""
    for m in re.finditer(r'addEventListener\("(touchstart|touchmove|wheel)"[^\n]*', JS):
        assert "passive: true" in m.group(0)


# ---------------------------------------------------------------- gouverneur (mesuré sur Infinix X6525D, 05/12/2026)
# Sur ce téléphone, chaque pas d'animation fait re-rastériser toute la figure par le GPU (~700 ms) : le geste
# du doigt attendait cette rastérisation (700 ms à 3 s). Figure fixe : 8 à 44 ms. Comme un moteur de jeu, le
# script mesure la cadence réelle au démarrage et passe la figure en « fixe » si l'appareil ne tient pas le budget.
def test_un_gouverneur_mesure_la_cadence_et_fige_la_figure_si_l_appareil_ne_suit_pas():
    fps = re.search(r"const FPS_MIN = (\d+);", JS)
    sonde = re.search(r"const SONDE_MS = (\d+);", JS)
    assert fps and 30 <= int(fps.group(1)) <= 55
    assert sonde and 500 <= int(sonde.group(1)) <= 2000


def test_un_bouton_arrete_ou_relance_l_animation(rf):
    """WCAG 2.2.2 : un contenu animé plus de 5 s doit pouvoir être arrêté ; il sert aussi à forcer l'animation."""
    from enquetes.contexte import jeu
    from django.contrib.auth.models import AnonymousUser
    requete = rf.get("/")
    requete.user = AnonymousUser()
    textes = jeu(requete)["textes_js"]
    assert textes["animer"] and textes["arreter"]
    assert 'bouton-animation' in JS and "T.animer" in JS and "T.arreter" in JS


def test_la_boucle_d_animation_n_alloue_pas(  ):
    """Pas de querySelectorAll à chaque pas : la liste des flux est mise en cache (moins de ramasse-miettes)."""
    corps = JS[JS.index("const image = (temps) =>"):JS.index("const relancer")]
    assert "querySelectorAll" not in corps


def test_la_figure_a_son_propre_calque():
    assert re.search(r"\.scene-figure \{[^}]*contain: layout paint", CSS)


def test_la_sonde_ignore_la_chauffe_du_chargement_et_confirme_avant_de_figer():
    """Infinix X6525D, 05/12/2026 : animée, la figure tient 58-60 images/s une fois la page affichée ; la sonde
    lancée pendant le chargement en voyait moins de 40 et la figeait à tort. On attend CHAUFFE_MS, et il faut
    ECHECS_MAX mesures lentes de suite pour figer."""
    chauffe = re.search(r"const CHAUFFE_MS = (\d+);", JS)
    echecs = re.search(r"const ECHECS_MAX = (\d+);", JS)
    assert chauffe and int(chauffe.group(1)) >= 1500
    assert echecs and int(echecs.group(1)) >= 2


def test_sur_la_page_d_intervention_un_organe_mene_a_ses_gestes():
    """US-H3.11 point 2 : le clic ou Entrée sur un organe de la figure amène au groupe de gestes de cet organe
    (#gestes-<organe>) au lieu d'ouvrir un indice ; le manifold y est cliquable."""
    assert "dataset.intervention" in JS
    assert "#gestes-" in JS or "gestes-${" in JS
    assert 'code === "MANIFOLD" && !enIntervention' in JS or "enIntervention" in JS


CSS = (STATIQUE / "jeu.css").read_text(encoding="utf-8")


def test_les_conteneurs_du_jeu_peuvent_retrecir_sous_leur_contenu():
    """360 px avec barre de défilement (345 px utiles) : un conteneur flex ou grille garde sinon la largeur de son
    plus long contenu (min-width: auto) et le relevé du journal sort de l'écran, coupé à droite."""
    import re
    regle = re.search(r"([^{}]*)\{\s*min-width:\s*0;?\s*\}", CSS.split("/* 360 px : conteneurs rétrécissables */")[-1])
    assert regle, "règle min-width: 0 absente"
    selecteurs = {s.strip() for s in regle.group(1).split(",")}
    assert {".principal", ".enquete-corps", ".panneau", ".panneau-indices", ".journal", ".journal-liste li"} <= selecteurs


def _regle(selecteur):
    m = re.search(rf"(?m)^{re.escape(selecteur)}\s*\{{([^}}]*)\}}", CSS)
    assert m, selecteur
    return m.group(1)


def _px(decl, prop):
    m = re.search(rf"(?<![-\w]){prop}:\s*(\d+)px", decl)
    return int(m.group(1)) if m else 0


def test_les_cibles_de_l_entete_font_au_moins_44_px():
    """NJ3 : FR / EN, Aide et le logo seul (téléphone) sont des cibles tactiles d'au moins 44 px."""
    assert _px(_regle(".langue"), "min-height") >= 44 and _px(_regle(".langue"), "min-width") >= 44
    assert _px(_regle(".bouton-aide"), "min-height") >= 44
    marque = _regle(".marque")
    assert _px(marque, "min-height") >= 44 and _px(marque, "min-width") >= 44


def test_l_entete_du_visiteur_passe_sur_deux_lignes_au_telephone():
    """À 360 px, logo + FR/EN + Connexion + Aide ne tiennent pas sur une ligne : l'en-tête se replie au lieu de déborder."""
    bloc = re.search(r"@media \(max-width: 420px\)\s*\{\s*\.entete \{[^}]*flex-wrap:\s*wrap[^}]*height:\s*auto", CSS)
    assert bloc


def test_les_autres_cibles_font_au_moins_44_px():
    """Audit 360 px : étoiles de l'en-tête, onglets de la manche, Afficher le mot de passe, Mot de passe oublié."""
    assert _px(_regle(".entete-progres"), "min-height") >= 44
    assert _px(_regle(".onglet"), "min-height") >= 44
    assert _px(re.search(r"\.mdp-voir \{([^}]*)\}", CSS).group(1), "min-height") >= 44
    assert _px(_regle(".champ-lien"), "min-height") >= 44
