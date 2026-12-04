"""Inscription : compte créé et connecté aussitôt ; la progression du visiteur y est rattachée (signal)."""
from django.contrib.auth import login
from django.http import HttpResponse
from django.shortcuts import redirect, render
from django.utils.translation import gettext as _

from .formulaires import Inscription, empreinte_ip, inscriptions_depassees
from .models import InscriptionRecente


def inscription(request):
    form = Inscription(request.POST or None)
    if request.method == "POST":
        if form.est_robot:  # on simule un succès sans rien créer
            return redirect("carte")
        empreinte = empreinte_ip(request)
        if inscriptions_depassees(empreinte):
            return HttpResponse(_("Trop d'inscriptions depuis cette connexion. Réessayez dans une heure."), status=429)
        if form.is_valid():
            InscriptionRecente.objects.create(empreinte_ip=empreinte)
            utilisateur = form.save()
            login(request, utilisateur, backend="django.contrib.auth.backends.ModelBackend")
            return redirect("carte")
    return render(request, "comptes/inscription.html", {"form": form})
