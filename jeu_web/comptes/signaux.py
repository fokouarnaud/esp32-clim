"""Récepteur de connexion : rattache au compte la progression et les manches jouées en visiteur."""
from enquetes.services import rattacher_au_compte


def rattacher(sender, request, user, **kwargs):
    if request is not None and hasattr(request, "session"):
        rattacher_au_compte(request, user)
