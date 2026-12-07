"""Vues du jeu (US-H3.2 à H3.7) : pages complètes, et fragments htmx pour l'ouverture d'un indice.

Accueil et catalogue publics ; tout le reste exige un compte connecté (G19 : les étoiles vivent en base,
rattachées à l'utilisateur). Chaque action qui modifie quelque chose passe en POST (jeton CSRF) ; une
manche ou un examen n'est visible que par son joueur (404 sinon, sans révéler qu'il existe).
"""
from __future__ import annotations

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import Http404, HttpResponse, HttpResponseBadRequest, HttpResponseForbidden
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.http import require_GET, require_POST

from . import donnees, presentation, service_intervention, services
from .logique.atelier import COTES, RELEVES_PANNE, lire_nombre
from .logique.examen import bilan_examen, exporter_csv, ordre_examen
from .logique.modele import CODES_CAS, FAMILLES_INDICE, GRANDEURS, ORGANES_TERRAIN, niveau
from .logique.notation import Indice, noter_manche, ouvrir_indice
from .logique.progression import niveau_debloque
from .models import Examen, IndiceOuvert, Intervention, Manche

CIBLES = {"visuel": ORGANES_TERRAIN, "toucher": ORGANES_TERRAIN, "mesure": GRANDEURS}
# tournée (G23) : l'onglet Mesures donne les relevés bruts
CIBLES_ATELIER = {"visuel": ORGANES_TERRAIN, "toucher": ORGANES_TERRAIN, "mesure": RELEVES_PANNE}


def _manche(request, pk) -> Manche:
    return get_object_or_404(Manche.objects.select_related("examen"), pk=pk, **services.proprietaire(request))


def _examen(request, pk) -> Examen:
    return get_object_or_404(Examen, pk=pk, **services.proprietaire(request))


@require_GET
def figure(request, empreinte: str):
    """US-H3.32 : la figure de l'armoire, servie une fois puis gardée un an par le navigateur (adresse versionnée)."""
    actuelle = presentation.figure_empreinte()
    if empreinte != actuelle:  # page en cache plus ancienne que la figure : on renvoie vers la version actuelle
        return redirect("figure", empreinte=actuelle, permanent=True)
    r = HttpResponse(presentation.figure_svg(), content_type="image/svg+xml; charset=utf-8")
    r["Cache-Control"] = "public, max-age=31536000, immutable"
    return r


@require_GET
def accueil(request):
    return render(request, "enquetes/accueil.html", presentation.accueil(request))


@require_GET
@login_required
def carte(request):
    contexte = presentation.carte(request)
    contexte["aide_auto"] = not request.session.get("aide_vue")  # aide ouverte à la première visite seulement
    request.session["aide_vue"] = True
    return render(request, "enquetes/carte.html", contexte)


@require_POST
@login_required
def jouer(request, code: str):
    n = niveau(code)
    if n is None:
        raise Http404
    if n.type == "examen":
        return demarrer_examen(request)
    if not niveau_debloque(services.progression(request), code, donnees.regles()["etoiles_deblocage"]):
        return HttpResponseForbidden()
    m = services.nouvelle_manche(request, code)
    return redirect("manche", m.pk)


@require_GET
@login_required
def manche(request, pk):
    m = _manche(request, pk)
    if m.fin is not None:
        return redirect("resultat", m.pk)
    onglet = request.GET.get("onglet")
    return render(request, "enquetes/enquete.html", presentation.enquete(request, services.enquete(m), onglet))


@require_POST
@login_required
def indice(request, pk):
    m = _manche(request, pk)
    famille, cible = request.POST.get("famille", ""), request.POST.get("cible", "")
    atelier = services.est_atelier(m)
    cibles = CIBLES_ATELIER if atelier else CIBLES
    if famille not in cibles or cible not in cibles[famille]:
        return HttpResponseBadRequest()
    if atelier and famille == "mesure" and cible not in services.releves(m):  # pince ampèremétrique : N1 (G24)
        return HttpResponseBadRequest()
    if m.fin is not None:
        return HttpResponse(status=409)
    e = services.enquete(m)
    i = Indice(famille, cible)
    deja = i in e.etat.indices
    ok = True
    if not atelier:
        ok, _ = ouvrir_indice(e.etat, i, donnees.regles())
    if ok and not deja:  # en atelier, mesurer, toucher et regarder sont gratuits (G23)
        IndiceOuvert.objects.get_or_create(manche=m, famille=famille, cible=cible, defaults={
            "ordre": len(e.etat.indices), "cout": 0 if atelier else donnees.regles()["cout_par_famille"][famille]})
    onglet = request.POST.get("onglet", famille)
    if not request.headers.get("HX-Request"):
        return redirect(f"{reverse('manche', args=[m.pk])}?onglet={onglet}")
    contexte = presentation.enquete(request, services.enquete(m), onglet)
    contexte["annonce"] = presentation.annonce(contexte, i, ok, deja)
    return render(request, "enquetes/_indice_reponse.html", contexte)


@require_POST
@login_required
def etape(request, pk):
    """US-H3.15 : valide l'étape courante de la tournée (une étape validée est verrouillée)."""
    m = _manche(request, pk)
    if not services.est_atelier(m):
        raise Http404
    if m.fin is not None:
        return HttpResponse(status=409)
    nom = request.POST.get("etape", "")
    deja = nom in services.etapes_validees(m) and nom != "conclure"
    if not deja and not services.valider_etape(m, nom, request.POST):
        return HttpResponseBadRequest()
    if not request.headers.get("HX-Request"):
        return redirect("manche", m.pk)
    e = services.enquete(m)
    contexte = presentation.enquete(request, e, None)
    contexte["panneau_oob"] = True
    return render(request, "enquetes/_etape_reponse.html", contexte)


@require_POST
@login_required
def reponse(request, pk):
    m = _manche(request, pk)
    if m.fin is not None:
        return redirect("resultat", m.pk)
    defaut, action = request.POST.get("defaut", ""), request.POST.get("action", "").strip()
    if defaut not in CODES_CAS or not action:
        return HttpResponseBadRequest()
    e = services.enquete(m)
    m.fin = timezone.now()
    m.duree_s = max(0, round((m.fin - m.debut).total_seconds()))
    note = noter_manche(e.etat, defaut, action, m.duree_s, donnees.regles(), donnees.catalogue())
    m.defaut_choisi, m.action_choisie = defaut, action[:200]
    m.etoiles, m.points, m.action_ok = note.etoiles, note.points, note.action_ok
    if services.est_atelier(m):
        m.calculs = {**(m.calculs or {}), "saisies": services.saisies_atelier(request.POST, m)}
        m.etoiles = services.etoiles_de_l_atelier(e, note.defaut_ok, note.action_ok)
    m.save()
    if m.examen_id is None:
        services.enregistrer_resultat(request, m.niveau_code, m.etoiles)
        return redirect("resultat", m.pk)
    ex = m.examen
    if m.rang + 1 < len(ex.ordre):
        suivante = Manche.objects.create(niveau_code="EX", graine=ex.graine + m.rang + 1, examen=ex, rang=m.rang + 1,
                                         **services.proprietaire(request))
        return redirect("manche", suivante.pk)
    ex.fin = timezone.now()
    ex.etoiles = services.etoiles_examen(bilan_examen(services.manches_passees(ex)))
    ex.save()
    services.enregistrer_resultat(request, "EX", ex.etoiles)
    return redirect("bilan", ex.pk)


@require_GET
@login_required
def resultat(request, pk):
    m = _manche(request, pk)
    if m.fin is None:
        return redirect("manche", m.pk)
    if m.examen_id is not None:
        return redirect("bilan" if m.examen.fin else "manche", m.examen.pk if m.examen.fin else m.pk)
    return render(request, "enquetes/resultat.html", presentation.resultat(request, services.enquete(m)))


@require_POST
@login_required
def demarrer_examen(request):
    graine = services.nouvelle_graine()
    ex = Examen.objects.create(graine=graine, ordre=ordre_examen(graine, donnees.regles()["nb_manches_examen"]),
                               **services.proprietaire(request))
    m = Manche.objects.create(niveau_code="EX", graine=graine, examen=ex, rang=0, **services.proprietaire(request))
    return redirect("manche", m.pk)


@require_GET
@login_required
def bilan(request, pk):
    ex = _examen(request, pk)
    if ex.fin is None:
        en_cours = ex.manches.filter(fin__isnull=True).first()
        return redirect("manche", en_cours.pk) if en_cours else redirect("carte")
    return render(request, "enquetes/bilan.html", presentation.bilan(request, ex))


@require_GET
@login_required
def csv(request, pk):
    ex = _examen(request, pk)
    profil = request.user.get_username()
    texte = exporter_csv(services.manches_passees(ex), ex.debut.date().isoformat(), profil)
    r = HttpResponse(texte, content_type="text/csv; charset=utf-8")
    r["Content-Disposition"] = f'attachment; filename="examen_{ex.debut.date().isoformat()}.csv"'
    return r


@require_POST
@login_required
def effacer(request):
    services.effacer_progression(request)
    return redirect("carte")



@require_POST
@login_required
def appli_pt(request, pk):
    """Appli P/T de l'atelier N0 (G23) : fluide, pression relative, rosée / bulle → Tsat (table du firmware)."""
    m = _manche(request, pk)
    if not services.est_atelier(m):
        raise Http404
    if m.fin is not None:
        return HttpResponse(status=409)
    fluide, cote = request.POST.get("fluide", ""), request.POST.get("cote", "")
    p_rel = lire_nombre(request.POST.get("pression"))
    if fluide not in donnees.catalogue()["fluides_pt"] or cote not in COTES or p_rel is None:
        return HttpResponseBadRequest()
    # sous −1,013 bar relatif, la pression absolue serait négative : c'est presque toujours une Tsat tapée à la place
    impossible = p_rel + donnees.catalogue()["fluides_pt"][fluide]["p_atm_bar"] <= 0
    tsat = None if impossible else services.consulter_appli(m, fluide, cote, p_rel)
    contexte = presentation.appli(m, {"fluide": fluide, "cote": cote, "p_rel": p_rel, "tsat": tsat, "impossible": impossible})
    if not request.headers.get("HX-Request"):
        return redirect("manche", m.pk)
    return render(request, "enquetes/_appli.html", contexte)


# ------------------------------------------------------------------ intervention (US-H3.11, US-H3.12)
def _intervention(request, pk) -> Intervention:
    return get_object_or_404(Intervention.objects.select_related("manche"), pk=pk,
                             manche__utilisateur=request.user)


@require_POST
@login_required
def intervenir(request, pk):
    m = _manche(request, pk)
    try:
        i = service_intervention.demarrer_intervention(m, request.POST.get("difficulte", "autonome"))
    except ValueError:
        return HttpResponseBadRequest()
    return redirect("intervention", i.pk)


@require_GET
@login_required
def intervention(request, pk):
    i = _intervention(request, pk)
    return render(request, "enquetes/intervention.html", presentation.intervention(i))


@require_POST
@login_required
def geste(request, pk):
    i = _intervention(request, pk)
    code = request.POST.get("geste", "")
    if code not in {g.code for g in service_intervention.procedure_de(i.manche)}:
        return HttpResponseBadRequest()
    if service_intervention.phase(i) == "gestes":
        service_intervention.jouer(i, code)
    return redirect("intervention", i.pk)


@require_POST
@login_required
def controle_mesure(request, pk):
    i = _intervention(request, pk)
    grandeur = request.POST.get("grandeur", "")
    if grandeur not in service_intervention.grandeurs_controle():
        return HttpResponseBadRequest()
    if service_intervention.phase(i) == "controle":
        service_intervention.mesurer_controle(i, grandeur)
    return redirect(f"{reverse('intervention', args=[i.pk])}#controle")


@require_POST
@login_required
def controle_conclure(request, pk):
    i = _intervention(request, pk)
    if service_intervention.phase(i) == "controle":
        jugements = {g: request.POST.get(f"jugement_{g}", "") for g in service_intervention.grandeurs_controle()}
        c = service_intervention.conclure_controle(i, jugements)
        if not c.juste:
            messages.error(request, presentation.refus_controle(c))
    return redirect(f"{reverse('intervention', args=[i.pk])}#controle")
