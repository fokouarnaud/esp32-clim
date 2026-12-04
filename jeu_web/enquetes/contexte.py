"""Processeur de contexte : progression de l'en-tête et textes du script de la figure (dans la langue active)."""
from django.utils.translation import gettext as _

from . import presentation, textes


def jeu(request):
    return {
        "progres": presentation.progres(request),
        "textes_js": {
            "mdp_afficher": _("Afficher"), "mdp_masquer": _("Masquer"), "envoi": _("Envoi en cours…"),
            "zoom": _("Zoom évaporateur"), "ensemble": _("Vue d'ensemble"),
            "organes": _("Organes de l'armoire : Tab pour passer de l'un à l'autre, Entrée pour l'inspecter"),
            "inspecter": _("%(organe)s : Entrée pour l'inspecter"),
            "legende_titre": _("Légende : flux et toucher"), "legende_aria": _("Légende de la figure"),
            "legende_toucher": _("Au toucher : %(teinte)s"),
            "organe": {k: str(v) for k, v in textes.ORGANES.items()},
            "phase": {k: str(v) for k, v in textes.PHASES.items()},
            "teinte": {k: str(v) for k, v in textes.TEINTE_COURT.items()},
        },
    }
