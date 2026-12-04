from django.contrib.auth import views as auth_views
from django.urls import path

from . import views
from .formulaires import ConnexionLimitee

urlpatterns = [
    path("connexion/", auth_views.LoginView.as_view(template_name="comptes/connexion.html",
                                                    authentication_form=ConnexionLimitee), name="connexion"),
    path("deconnexion/", auth_views.LogoutView.as_view(), name="deconnexion"),
    path("inscription/", views.inscription, name="inscription"),
]
