from django.urls import path

from . import views

urlpatterns = [
    path("", views.carte, name="carte"),
    path("niveau/<str:code>/jouer/", views.jouer, name="jouer"),
    path("manche/<int:pk>/", views.manche, name="manche"),
    path("manche/<int:pk>/indice/", views.indice, name="indice"),
    path("manche/<int:pk>/reponse/", views.reponse, name="reponse"),
    path("manche/<int:pk>/resultat/", views.resultat, name="resultat"),
    path("examen/", views.demarrer_examen, name="examen"),
    path("examen/<int:pk>/", views.bilan, name="bilan"),
    path("examen/<int:pk>/csv/", views.csv, name="csv"),
    path("progression/effacer/", views.effacer, name="effacer"),
]
