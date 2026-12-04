from django.contrib.auth import views as auth_views
from django.urls import path, reverse_lazy

from . import views
from .views import visuel
from .formulaires import ConnexionLimitee, DemandeMotDePasse, NouveauMotDePasse

urlpatterns = [
    path("connexion/", auth_views.LoginView.as_view(template_name="comptes/connexion.html",
                                                    authentication_form=ConnexionLimitee,
                                                    extra_context=visuel(lien_oubli=True)), name="connexion"),
    path("deconnexion/", auth_views.LogoutView.as_view(), name="deconnexion"),
    path("inscription/", views.inscription, name="inscription"),
    path("inscription/envoyee/", views.inscription_envoyee, name="inscription_envoyee"),
    path("verifier/<str:uidb64>/<str:jeton>/", views.verifier, name="verifier"),
    # Mot de passe oublié : vues de Django, qui ne révèlent pas si l'adresse existe.
    path("mot-de-passe/", auth_views.PasswordResetView.as_view(
        template_name="comptes/mdp_demande.html", form_class=DemandeMotDePasse, email_template_name="comptes/email/mot_de_passe.txt",
        subject_template_name="comptes/email/mot_de_passe_sujet.txt",
        success_url=reverse_lazy("mot_de_passe_envoye")), name="mot_de_passe"),
    path("mot-de-passe/envoye/", auth_views.PasswordResetDoneView.as_view(
        template_name="comptes/mdp_envoye.html"), name="mot_de_passe_envoye"),
    path("mot-de-passe/<uidb64>/<token>/", auth_views.PasswordResetConfirmView.as_view(
        template_name="comptes/mdp_nouveau.html", form_class=NouveauMotDePasse, success_url=reverse_lazy("mot_de_passe_fait")), name="mot_de_passe_nouveau"),
    path("mot-de-passe/termine/", auth_views.PasswordResetCompleteView.as_view(
        template_name="comptes/mdp_fait.html"), name="mot_de_passe_fait"),
]
