"""G44 : les adresses d'un jeu du catalogue encore fermé renvoient vers le catalogue.

Les jeux s'ouvrent au fil des Enquêtes au capillaire (seuils dans regles_jeu.json, `catalogue`) ; l'équipe (is_staff)
voit tout ; un visiteur n'est pas concerné (jouer exige déjà un compte, G19)."""
from django.conf import settings
from django.shortcuts import redirect
from django.urls import resolve, reverse
from django.urls.exceptions import Resolver404

from . import donnees
from .logique.progression import jeux_ouverts
from .services import progression

# nom d'adresse (préfixe avant « _ ») → jeu du catalogue
JEU_DE_L_ADRESSE = {**dict.fromkeys(("pt", "ecran", "elec", "mes", "montage"), "quiz"),
                    **dict.fromkeys(("fluides", "moteur", "banc", "compresseurs"), "fluides")}


def jeu_de(nom: str | None) -> str | None:
    if nom == "quiz":
        return "quiz"
    return JEU_DE_L_ADRESSE.get((nom or "").split("_", 1)[0])


def ouverts(request) -> dict:
    """Jeux ouverts pour cette requête ; tout est ouvert si la règle est coupée ou pour l'équipe."""
    if not getattr(settings, "JEUX_PROGRESSIFS", True) or (request.user.is_authenticated and request.user.is_staff):
        return {cle: True for cle in ("capillaire", *donnees.regles()["catalogue"])}
    return jeux_ouverts(progression(request), donnees.regles())


class VerrouJeuxMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        if request.user.is_authenticated:
            try:
                jeu = jeu_de(resolve(request.path_info).url_name)
            except Resolver404:
                jeu = None
            if jeu and not ouverts(request).get(jeu, True):
                return redirect(reverse("accueil") + "#catalogue")
        return self.get_response(request)
