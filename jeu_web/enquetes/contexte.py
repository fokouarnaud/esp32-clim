"""Processeur de contexte : progression de l'en-tête et textes du script de la figure (dans la langue active)."""
from django.utils.translation import gettext as _

from . import donnees, presentation, textes


def jeu(request):
    return {
        "progres": presentation.progres(request),
        "a_valider": presentation.contenu_a_valider(),  # US-H3.9 : bandeau du pied de page
        "temps": donnees.regles()["temps_virtuel"],  # aide : durées des gestes lues dans regles_jeu.json (US-H3.24)
        "textes_js": {
            "mdp_afficher": _("Afficher"), "mdp_masquer": _("Masquer"), "envoi": _("Envoi en cours…"),
            "zoom": _("Zoom évaporateur"),
            "aucun_geste": _("Aucun geste à faire sur cet organe."), "ensemble": _("Vue d'ensemble"),
            "animer": _("Animer la figure"), "arreter": _("Arrêter l'animation"),
            "pause": _("Animation mise en pause après une minute. Appuyez sur « Animer la figure » pour la relancer."),
            "tropLent": _("Animation arrêtée : ce téléphone ne la suit pas. La figure fixe montre le même état."),
            "organes": _("Organes de l'armoire : Tab pour passer de l'un à l'autre, Entrée pour l'inspecter"),
            "inspecter": _("%(organe)s : Entrée pour l'inspecter"),
            "legende_titre": _("Légende : flux et toucher"), "legende_aria": _("Légende de la figure"),
            "legende_toucher": _("Au toucher : %(teinte)s"),
            "repere_toucher": _("Organe déjà touché"), "repere_visuel": _("Organe déjà regardé"),
            "organe": {k: str(v) for k, v in textes.ORGANES.items()},
            "phase": {k: str(v) for k, v in textes.PHASES.items()},
            "teinte": {k: str(v) for k, v in textes.TEINTE_COURT.items()},
        },
    }
