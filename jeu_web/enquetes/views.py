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
from .logique.apprentissage import TYPES_TEST, exporter_tests_csv
from .logique.modele import CODES_CAS, FAMILLES_INDICE, GRANDEURS, ORGANES_TERRAIN, niveau
from .logique.notation import Indice, noter_manche, ouvrir_indice
from .logique.temps_virtuel import cout_indice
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
def quiz(request):
    """Quiz du technicien (G39) : une entrée du catalogue, une page qui les regroupe. Lecture libre ;
    chaque quiz demande un compte connecté, comme les jeux."""
    return render(request, "enquetes/quiz.html", presentation.page_quiz(request))


@require_GET
@login_required
def carte(request):
    # US-H3.35 : l'aide ne s'ouvre plus d'office (elle cachait la carte) ; bandeau de première manche (US-H3.37)
    return render(request, "enquetes/carte.html", presentation.carte(request))


@require_POST
@login_required
def bandeau_n0_vu(request):
    """US-H3.37 : le bandeau de première manche, une fois fermé, ne revient pas (repère en session, G19)."""
    request.session["bandeau_n0_vu"] = True
    if request.headers.get("HX-Request"):
        return HttpResponse("")
    from django.utils.http import url_has_allowed_host_and_scheme
    retour = request.POST.get("retour", "")
    sur = url_has_allowed_host_and_scheme(retour, {request.get_host()}, require_https=request.is_secure())
    return redirect(retour if retour and sur else "carte")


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
            "ordre": len(e.etat.indices), "cout": 0 if atelier else cout_indice(e.etat.indices, i, donnees.regles())})
    onglet = request.POST.get("onglet", famille)
    if not request.headers.get("HX-Request"):
        return redirect(f"{reverse('manche', args=[m.pk])}?onglet={onglet}")
    contexte = presentation.enquete(request, services.enquete(m), onglet)
    contexte["annonce"] = presentation.annonce(contexte, i, ok, deja)
    if request.POST.get("vue") == "carte" and contexte["atelier"]:  # US-H3.36 : réponse dans la carte de l'organe
        liste = contexte["atelier"][{"visuel": "regarder", "toucher": "toucher", "mesure": "mesurer"}[famille]]
        t = next((c for c in liste if c["code"] == cible), None)
        if t is not None:
            return render(request, "enquetes/_constat_reponse.html", {**contexte, "t": t})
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
    grille = {k.removeprefix("grille_"): v for k, v in request.POST.items()
              if k.startswith("grille_") and k.removeprefix("grille_") in presentation.GRILLE and v in ("H", "N", "B")}
    if grille:  # US-H3.16 : grille de symptômes des paires (raisonnement, sans effet sur les étoiles)
        m.calculs = {**(m.calculs or {}), "grille": grille}
    if services.est_atelier(m):
        m.calculs = {**(m.calculs or {}), "saisies": services.saisies_atelier(request.POST, m)}
        m.etoiles = services.etoiles_de_l_atelier(e, note.defaut_ok, note.action_ok)
    m.save()
    services.mettre_a_jour_revision(request.user, e.tiree.diagnostic_attendu, note.defaut_ok)  # US-H3.21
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
    if not ex.test:  # US-H3.22 : un pré-test ou un post-test ne compte pas comme l'examen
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


@require_POST
@login_required
def demarrer_test(request, type_):
    """US-H3.22 : pré-test (une fois) puis post-test (après le pré-test), examen court ; un test en cours reprend."""
    if type_ not in TYPES_TEST:
        raise Http404
    en_cours = Manche.objects.filter(utilisateur=request.user, examen__test=type_, examen__fin__isnull=True,
                                     fin__isnull=True).order_by("-debut").first()
    if en_cours:
        return redirect("manche", en_cours.pk)
    faits = services.tests_apprentissage(request.user)
    if (type_ == "pre" and faits["pre"]) or (type_ == "post" and not faits["pre"]):
        return redirect("carte")
    graine = services.nouvelle_graine()
    ex = Examen.objects.create(graine=graine, test=type_, **services.proprietaire(request),
                               ordre=ordre_examen(graine, donnees.regles()["apprentissage"]["nb_manches_test"]))
    m = Manche.objects.create(niveau_code="EX", graine=graine, examen=ex, rang=0, **services.proprietaire(request))
    return redirect("manche", m.pk)


@require_GET
@login_required
def tests_csv(request):
    """US-H3.22 : l'élève exporte ses propres tests, sous son identifiant seulement."""
    texte = exporter_tests_csv(services.lignes_tests(request.user), request.user.get_username())
    r = HttpResponse(texte, content_type="text/csv; charset=utf-8")
    r["Content-Disposition"] = 'attachment; filename="tests_apprentissage.csv"'
    return r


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


# ------------------------------------------------------------------ questions éclair (US-H3.19)
def _question_eclair(graine: int):
    from .logique.eclair import generer_question, idees_recues
    _, reference = donnees.series()
    return generer_question(graine, donnees.catalogue(), reference, donnees.regles()["eclair"], idees_recues())


@require_GET
@login_required
def eclair(request):
    """Nouvelle question : graine tirée au hasard, puis adresse rejouable (même graine = même question, NJ4)."""
    import secrets
    return redirect("eclair_question", graine=secrets.randbelow(2**31 - 1) + 1)


@require_GET
@login_required
def recherche(request):
    """US-H3.30 : pannes compatibles avec les tendances choisies (critères inconnus ignorés)."""
    criteres = {g: request.GET[g] for g in GRANDEURS if request.GET.get(g) in ("H", "N", "B")}
    return render(request, "enquetes/recherche.html", presentation.recherche(criteres))


@require_GET
@login_required
def fiches(request):
    """US-H3.30 : les 11 fiches dépliées, imprimables (PDF par le navigateur)."""
    return render(request, "enquetes/fiches.html", {"fiches": [presentation.fiche(c) for c in CODES_CAS]})


@require_GET
@login_required
def tableau(request):
    """US-H3.26 : nouvel exercice de tableau des symptômes, adresse rejouable (même graine = même exercice)."""
    import secrets
    return redirect("tableau_exercice", graine=secrets.randbelow(2**31 - 1) + 1)


@login_required
def tableau_exercice(request, graine: int):
    from .logique.tableau import TENDANCES, corriger, generer_tableau
    t = generer_tableau(graine, donnees.catalogue(), donnees.regles()["tableau"])
    if request.method == "GET":
        return render(request, "enquetes/tableau.html", presentation.tableau(t))
    if request.method != "POST":
        return HttpResponse(status=405)
    grandeurs = {l["grandeur"] for l in t.lignes}
    if t.type == "completer":
        saisie = {g: request.POST.get(f"t_{g}", "") for g in grandeurs}
        if any(v not in TENDANCES for v in saisie.values()):
            return HttpResponseBadRequest()
    else:
        saisie = set(request.POST.getlist("fausses"))
        if not saisie <= grandeurs:
            return HttpResponseBadRequest()
    return render(request, "enquetes/tableau.html", presentation.tableau(t, saisie, corriger(t, saisie)))


@login_required
def eclair_question(request, graine: int):
    import time
    q = _question_eclair(graine)
    cle, duree = f"eclair_{graine}", donnees.regles()["eclair"]["duree_s"]
    if request.method == "GET":
        request.session[cle] = time.time()  # chrono côté serveur (session en base) : aucun état dans le navigateur
        return render(request, "enquetes/eclair.html", presentation.question_eclair(q, duree))
    if request.method != "POST":
        return HttpResponse(status=405)
    choisi = request.POST.get("choix", "")
    if choisi not in q.choix:
        return HttpResponseBadRequest()
    debut = request.session.get(cle)
    tardif = debut is None or time.time() - debut > duree
    compte = services.enregistrer_reponse_eclair(request.user, q, choisi == q.reponse, tardif)
    contexte = {**presentation.retour_eclair(q, choisi, tardif), "bilan": services.bilan_eclair(request.user),
                "compte": compte}
    if request.headers.get("HX-Request"):
        return render(request, "enquetes/_eclair_retour.html", contexte)
    return render(request, "enquetes/eclair.html", {**presentation.question_eclair(q, duree), "retour": contexte})


# ------------------------------------------------------------------ jeu P/T éclair (US-H4.2)
@require_GET
@login_required
def pt(request):
    return render(request, "enquetes/pt.html", presentation.accueil_pt(request))


@require_POST
@login_required
def pt_demarrer(request):
    import secrets
    from .models import PartiePT
    p = PartiePT.objects.create(utilisateur=request.user, graine=secrets.randbelow(2**31 - 1) + 1)
    return redirect("pt_partie", p.pk)


@login_required
def pt_partie(request, pk):
    from django.shortcuts import get_object_or_404
    from django.utils import timezone

    from .logique.pt import etoiles_pt, serie_pt
    from .models import PartiePT
    p = get_object_or_404(PartiePT, pk=pk, utilisateur=request.user)
    if request.method == "POST":
        r = donnees.regles()["pt"]
        k = len(p.reponses)
        rang = request.POST.get("rang")
        if p.fin is None and (rang is None or rang == str(k)):  # double appui : la question est déjà répondue
            q = serie_pt(p.graine, donnees.catalogue(), r)[k]
            juste = request.POST.get("choix") == q.reponse
            p.reponses = [*p.reponses, {"choix": request.POST.get("choix", "")[:16], "reponse": q.reponse, "juste": juste}]
            p.bonnes += juste
            if len(p.reponses) >= r["nb_questions"]:
                p.fin, p.etoiles = timezone.now(), etoiles_pt(p.bonnes, r)
            p.save()
        return redirect("pt_partie", p.pk)
    return render(request, "enquetes/pt_partie.html", presentation.partie_pt(p))


# ------------------------------------------------------------------ jeu Mise en service (US-H4.3)
@require_GET
@login_required
def mes(request):
    return render(request, "enquetes/mes.html", presentation.accueil_mes(request))


def _demarrer_procedure(request, jeu: str, url_partie: str):
    import secrets
    from .models import PartieMES
    p = PartieMES.objects.create(utilisateur=request.user, graine=secrets.randbelow(2**31 - 1) + 1, jeu=jeu)
    return redirect(url_partie, p.pk)


@require_POST
@login_required
def mes_demarrer(request):
    return _demarrer_procedure(request, "mes", "mes_partie")


@login_required
def mes_partie(request, pk):
    return _jouer_procedure(request, pk, "mes", "mes_partie")


# ------------------------------------------------------------------ Pose du boîtier (US-H4.6, G37)
@require_GET
@login_required
def montage(request):
    return render(request, "enquetes/mes.html", presentation.accueil_mes(request, "montage"))


@require_POST
@login_required
def montage_demarrer(request):
    return _demarrer_procedure(request, "montage", "montage_partie")


@login_required
def montage_partie(request, pk):
    return _jouer_procedure(request, pk, "montage", "montage_partie")


def _jouer_procedure(request, pk, jeu: str, url_partie: str):
    from django.shortcuts import get_object_or_404
    from django.utils import timezone

    from .logique.intervention import intervention_terminee, jouer_geste, noter_intervention
    from .logique.mise_en_service import procedure_mes
    from .models import PartieMES
    p = get_object_or_404(PartieMES, pk=pk, utilisateur=request.user, jeu=jeu)
    if request.method == "POST":
        proc = procedure_mes(presentation.sources_procedure(jeu)[0](), donnees.catalogue())
        code = request.POST.get("geste", "")[:40]
        meme_appui = request.POST.get("rang") == str(len(p.faits)) and p.dernier.get("code") == code and not p.dernier.get("juste")
        if p.fin is None and request.POST.get("rang") in (None, str(len(p.faits))) and not meme_appui:
            ok, _explication = jouer_geste(proc, tuple(p.faits), code)
            if ok:
                p.faits = [*p.faits, code]
            elif any(g.code == code for g in proc):
                p.erreurs += 1
            p.dernier = {"code": code, "juste": ok}
            if intervention_terminee(proc, tuple(p.faits)):
                p.fin, p.etoiles = timezone.now(), noter_intervention(p.erreurs, donnees.regles())
            p.save()
        return redirect(url_partie, p.pk)
    return render(request, "enquetes/mes_partie.html", presentation.partie_mes(p))


# ------------------------------------------------------------------ jeu Écran de surveillance (US-H4.4, G34)
@require_GET
@login_required
def ecran(request):
    return render(request, "enquetes/ecran.html", presentation.accueil_ecran(request))


@require_POST
@login_required
def ecran_demarrer(request):
    import secrets
    from .models import PartieEcran
    p = PartieEcran.objects.create(utilisateur=request.user, graine=secrets.randbelow(2**31 - 1) + 1)
    return redirect("ecran_partie", p.pk)


@login_required
def ecran_partie(request, pk):
    from django.shortcuts import get_object_or_404
    from django.utils import timezone

    from .logique.pt import etoiles_pt
    from .models import PartieEcran
    p = get_object_or_404(PartieEcran, pk=pk, utilisateur=request.user)
    if request.method == "POST":
        r = donnees.regles()["ecran"]
        k = len(p.reponses)
        if p.fin is None and request.POST.get("rang") in (None, str(k)):  # double appui ignoré
            q = presentation.questions_ecran(p)[k]
            juste = request.POST.get("choix") == q.reponse
            p.reponses = [*p.reponses, {"choix": request.POST.get("choix", "")[:16], "juste": juste}]
            p.bonnes += juste
            if len(p.reponses) >= r["nb_questions"]:
                p.fin, p.etoiles = timezone.now(), etoiles_pt(p.bonnes, r)
            p.save()
        return redirect("ecran_partie", p.pk)
    return render(request, "enquetes/ecran_partie.html", presentation.partie_ecran(p))


# ------------------------------------------------------------------ diagramme P-h (US-H3.29, G34)
@require_GET
@login_required
def diagramme_ph(request, pk):
    m = _manche(request, pk)
    if m.fin is None:  # tracé après la réponse seulement : le cycle trahirait la panne
        return HttpResponse(status=409)
    return render(request, "enquetes/_diagramme_ph.html", presentation.diagramme_ph(services.enquete(m)))


# ------------------------------------------------------------------ application installable (US-H3.31, P-18)
_FICHIERS_VERSION = ("enquetes/kit.css", "enquetes/jeu.css", "enquetes/jeu.js", "enquetes/htmx-2.0.11.min.js",
                     "enquetes/sw.js")


@require_GET
def manifeste(request):
    import json

    from django.templatetags.static import static
    from django.utils.translation import get_language
    from django.utils.translation import gettext as _
    m = {"name": _("Enquêtes au capillaire"), "short_name": _("Enquêtes"),
         "description": _("Jeu d'enquêtes pour apprendre à reconnaître les défauts F1 à F10 d'une armoire frigorifique négative à tube capillaire."),
         "lang": (get_language() or "fr")[:2], "start_url": "/", "scope": "/", "display": "standalone",
         "background_color": "#101412", "theme_color": "#0b7a4b",
         "icons": [{"src": static(f"enquetes/icones/icone-{n}.png"), "sizes": f"{n}x{n}", "type": "image/png",
                    "purpose": "any"} for n in (192, 512)]}
    return HttpResponse(json.dumps(m, ensure_ascii=False), content_type="application/manifest+json; charset=utf-8")


@require_GET
def service_worker(request):
    import hashlib

    from django.contrib.staticfiles import finders

    from .templatetags.version import empreinte
    version = hashlib.sha256("".join(empreinte(f) for f in _FICHIERS_VERSION).encode()).hexdigest()[:12]
    js = open(finders.find("enquetes/sw.js"), encoding="utf-8").read()
    js = js.replace("__VERSION__", version).replace("__HORS_LIGNE__", reverse("hors_ligne"))
    r = HttpResponse(js, content_type="text/javascript; charset=utf-8")
    r["Service-Worker-Allowed"] = "/"
    r["Cache-Control"] = "no-cache"
    return r


@require_GET
def hors_ligne(request):
    return render(request, "enquetes/hors_ligne.html")


# ------------------------------------------------------------------ Électricité du groupe (US-H4.5, G36)
@require_GET
@login_required
def elec(request):
    return render(request, "enquetes/elec.html", presentation.accueil_elec(request))


@require_POST
@login_required
def elec_demarrer(request):
    import secrets
    from .models import PartieElec
    p = PartieElec.objects.create(utilisateur=request.user, graine=secrets.randbelow(2**31 - 1) + 1)
    return redirect("elec_partie", p.pk)


@login_required
def elec_partie(request, pk):
    from django.utils import timezone

    from .logique.pt import etoiles_pt
    from .models import PartieElec
    p = get_object_or_404(PartieElec, pk=pk, utilisateur=request.user)
    if request.method == "POST":
        r = donnees.regles()["electricite"]
        k = len(p.reponses)
        if p.fin is None and request.POST.get("rang") in (None, str(k)):  # double appui ignoré
            q = presentation.questions_elec(p)[k]
            juste = request.POST.get("choix") == q.reponse
            p.reponses = [*p.reponses, {"choix": request.POST.get("choix", "")[:16], "juste": juste}]
            p.bonnes += juste
            if len(p.reponses) >= r["nb_questions"]:
                p.fin, p.etoiles = timezone.now(), etoiles_pt(p.bonnes, r)
            p.save()
        return redirect("elec_partie", p.pk)
    return render(request, "enquetes/elec_partie.html", presentation.partie_elec(p))


# ------------------------------------------------------------------ Fluides, huiles et moteurs (US-H5.2, US-H5.3)
@require_GET
@login_required
def fluides(request):
    return render(request, "enquetes/fluides.html", presentation.accueil_fluides(request))


@require_POST
@login_required
def fluides_demarrer(request):
    import secrets
    from .models import PartieFluides
    p = PartieFluides.objects.create(utilisateur=request.user, graine=secrets.randbelow(2**31 - 1) + 1)
    return redirect("fluides_partie", p.pk)


@login_required
def fluides_partie(request, pk):
    from django.utils import timezone

    from .logique.pt import etoiles_pt
    from .models import PartieFluides
    p = get_object_or_404(PartieFluides, pk=pk, utilisateur=request.user)
    if request.method == "POST":
        r = donnees.regles()["fluides"]
        k = len(p.reponses)
        if p.fin is None and request.POST.get("rang") in (None, str(k)):  # double appui ignoré
            q = presentation.questions_fluides(p)[k]
            juste = request.POST.get("choix") == q.reponse
            p.reponses = [*p.reponses, {"choix": request.POST.get("choix", "")[:16], "juste": juste}]
            p.bonnes += juste
            if len(p.reponses) >= r["nb_questions"]:
                p.fin, p.etoiles = timezone.now(), etoiles_pt(p.bonnes, r)
            p.save()
        return redirect("fluides_partie", p.pk)
    return render(request, "enquetes/fluides_partie.html", presentation.partie_fluides(p))


# ------------------------------------------------------------------ Banc de sélection du compresseur (US-H5.9, G41)
@require_GET
@login_required
def banc(request):
    return render(request, "enquetes/banc.html", presentation.accueil_banc(request))


@require_POST
@login_required
def banc_demarrer(request):
    from .models import PartieBanc
    return redirect("banc_partie", PartieBanc.objects.create(utilisateur=request.user).pk)


@login_required
def banc_partie(request, pk):
    from django.http import HttpResponseBadRequest
    from django.utils import timezone

    from .logique.selection import Choix, choix_valide, consequences
    from .models import PartieBanc
    p = get_object_or_404(PartieBanc, pk=pk, utilisateur=request.user)
    if request.method == "POST":
        choix = Choix(*(request.POST.get(c, "")[:12] for c in ("fluide", "huile", "plage", "cv")))
        if not choix_valide(choix, donnees.banc_selection(), donnees.fluides_huiles()):
            return HttpResponseBadRequest()
        if p.fin is None:
            codes = [c.code for c in consequences(choix, donnees.banc_selection(), donnees.selection(),
                                                  donnees.fluides_huiles(), donnees.catalogue())]
            p.essais = [*p.essais, {**choix.__dict__, "codes": codes}]
            if not codes:
                seuils = donnees.banc_selection()["etoiles_essais"]
                p.fin, p.etoiles = timezone.now(), 1 + sum(len(p.essais) <= s for s in seuils)
            p.save()
        return redirect("banc_partie", p.pk)
    return render(request, "enquetes/banc_partie.html", presentation.partie_banc(p))


# ------------------------------------------------------------------ Moteur et cheval-vapeur (US-H5.6)
@require_GET
@login_required
def moteur(request):
    return render(request, "enquetes/moteur.html", presentation.accueil_moteur(request))


@require_POST
@login_required
def moteur_demarrer(request):
    import secrets
    from .models import PartieMoteur
    p = PartieMoteur.objects.create(utilisateur=request.user, graine=secrets.randbelow(2**31 - 1) + 1)
    return redirect("moteur_partie", p.pk)


@login_required
def moteur_partie(request, pk):
    from django.utils import timezone

    from .logique.pt import etoiles_pt
    from .models import PartieMoteur
    p = get_object_or_404(PartieMoteur, pk=pk, utilisateur=request.user)
    if request.method == "POST":
        r = donnees.regles()["moteur"]
        k = len(p.reponses)
        if p.fin is None and request.POST.get("rang") in (None, str(k)):  # double appui ignoré
            q = presentation.questions_moteur(p)[k]
            juste = request.POST.get("choix") == q.reponse
            p.reponses = [*p.reponses, {"choix": request.POST.get("choix", "")[:16], "juste": juste}]
            p.bonnes += juste
            if len(p.reponses) >= r["nb_questions"]:
                p.fin, p.etoiles = timezone.now(), etoiles_pt(p.bonnes, r)
            p.save()
        return redirect("moteur_partie", p.pk)
    return render(request, "enquetes/moteur_partie.html", presentation.partie_moteur(p))


# ------------------------------------------------------------------ Types de compresseurs (US-H5.10, G43)
@require_GET
@login_required
def compresseurs(request):
    return render(request, "enquetes/compresseurs.html", presentation.accueil_compresseurs(request))


@require_POST
@login_required
def compresseurs_demarrer(request):
    import secrets
    from .models import PartieCompresseurs
    p = PartieCompresseurs.objects.create(utilisateur=request.user, graine=secrets.randbelow(2**31 - 1) + 1)
    return redirect("compresseurs_partie", p.pk)


@login_required
def compresseurs_partie(request, pk):
    from django.utils import timezone

    from .logique.pt import etoiles_pt
    from .models import PartieCompresseurs
    p = get_object_or_404(PartieCompresseurs, pk=pk, utilisateur=request.user)
    if request.method == "POST":
        r = donnees.regles()["compresseurs"]
        k = len(p.reponses)
        if p.fin is None and request.POST.get("rang") in (None, str(k)):  # double appui ignoré
            q = presentation.questions_compresseurs(p)[k]
            juste = request.POST.get("choix") == q.reponse
            p.reponses = [*p.reponses, {"choix": request.POST.get("choix", "")[:24], "juste": juste}]
            p.bonnes += juste
            if len(p.reponses) >= r["nb_questions"]:
                p.fin, p.etoiles = timezone.now(), etoiles_pt(p.bonnes, r)
            p.save()
        return redirect("compresseurs_partie", p.pk)
    return render(request, "enquetes/compresseurs_partie.html", presentation.partie_compresseurs(p))
