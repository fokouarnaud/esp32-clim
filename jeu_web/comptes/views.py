"""Inscription avec e-mail vérifié : compte inactif jusqu'au clic sur le lien ; le clic connecte l'élève,
qui peut alors jouer (G19 : jouer exige un compte, étoiles en base)."""
from django.contrib.auth import login
from django.contrib.auth import views as auth_views
from django.http import HttpResponse, HttpResponseBadRequest
from django.shortcuts import redirect, render
from django.utils.encoding import force_str
from django.utils.http import urlsafe_base64_decode
from django.utils.translation import gettext as _

from .formulaires import Inscription, empreinte_ip, inscriptions_depassees
from .models import InscriptionRecente, Utilisateur
from .verification import envoyer_verification, jeton_verification, objet_verification


def visuel(**extra) -> dict:
    """Contexte des pages de compte : la figure de l'armoire saine (statique, identique pour tous)."""
    from enquetes.presentation import figure_reference
    return {"figure": figure_reference(), **extra}


def inscription(request):
    form = Inscription(request.POST or None)
    if request.method == "POST":
        if form.est_robot:  # on simule un succès sans rien créer
            return redirect("inscription_envoyee")
        empreinte = empreinte_ip(request)
        if inscriptions_depassees(empreinte):
            return HttpResponse(_("Trop d'inscriptions depuis cette connexion. Réessayez dans une heure."), status=429)
        if form.is_valid():
            InscriptionRecente.objects.create(empreinte_ip=empreinte)
            utilisateur = form.save(commit=False)
            utilisateur.is_active = False
            utilisateur.save()
            envoyer_verification(request, utilisateur)
            return redirect("inscription_envoyee")
    return render(request, "comptes/inscription.html", visuel(form=form))


def inscription_envoyee(request):
    return render(request, "comptes/inscription_envoyee.html", {"objet_mail": objet_verification()})


def verifier(request, uidb64, jeton):
    try:
        utilisateur = Utilisateur.objects.get(pk=force_str(urlsafe_base64_decode(uidb64)))
    except (Utilisateur.DoesNotExist, ValueError, TypeError, OverflowError, Exception):
        utilisateur = None
    if utilisateur is None or not jeton_verification.check_token(utilisateur, jeton):
        return HttpResponseBadRequest(_("Ce lien de confirmation est invalide ou a déjà servi."))
    utilisateur.is_active = True
    utilisateur.email_verifie = True
    utilisateur.save(update_fields=["is_active", "email_verifie"])
    login(request, utilisateur, backend="django.contrib.auth.backends.ModelBackend")
    return redirect("carte")


class Deconnexion(auth_views.LogoutView):
    """Déconnexion qui vide aussi le cache du téléphone (US-H3.31) : pages vues d'un compte sur un appareil partagé."""

    def post(self, request, *args, **kwargs):
        r = super().post(request, *args, **kwargs)
        r["Clear-Site-Data"] = '"cache", "storage"'
        return r
