from django.urls import path

from . import views

urlpatterns = [
    path("", views.accueil, name="accueil"),
    path("figure/<str:empreinte>.svg", views.figure, name="figure"),
    path("jeux/capillaire/", views.carte, name="carte"),
    path("niveau/<str:code>/jouer/", views.jouer, name="jouer"),
    path("manche/<uuid:pk>/", views.manche, name="manche"),
    path("manche/<uuid:pk>/indice/", views.indice, name="indice"),
    path("manche/<uuid:pk>/appli/", views.appli_pt, name="appli_pt"),
    path("manche/<uuid:pk>/etape/", views.etape, name="etape"),
    path("manche/<uuid:pk>/reponse/", views.reponse, name="reponse"),
    path("manche/<uuid:pk>/resultat/", views.resultat, name="resultat"),
    path("manche/<uuid:pk>/intervenir/", views.intervenir, name="intervenir"),
    path("intervention/<uuid:pk>/", views.intervention, name="intervention"),
    path("intervention/<uuid:pk>/geste/", views.geste, name="geste"),
    path("intervention/<uuid:pk>/controle/mesure/", views.controle_mesure, name="controle_mesure"),
    path("intervention/<uuid:pk>/controle/conclure/", views.controle_conclure, name="controle_conclure"),
    path("examen/", views.demarrer_examen, name="examen"),
    path("examen/<uuid:pk>/", views.bilan, name="bilan"),
    path("examen/<uuid:pk>/csv/", views.csv, name="csv"),
    path("progression/effacer/", views.effacer, name="effacer"),
]
