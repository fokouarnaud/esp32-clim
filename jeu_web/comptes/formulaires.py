"""Formulaires des comptes : inscription (identifiant, e-mail vérifié, mot de passe) et connexion à verrouillage."""
import hashlib
import hmac
from datetime import timedelta

from django import forms
from django.conf import settings
from django.contrib.auth.forms import AuthenticationForm, PasswordResetForm, SetPasswordForm, UserCreationForm
from django.core.exceptions import ValidationError
from django.utils import timezone
from django.utils.translation import gettext_lazy as _

from .models import EchecConnexion, InscriptionRecente, Utilisateur


class Inscription(UserCreationForm):
    # Champ piège : masqué par la feuille de style, seuls les robots le remplissent.
    site_web = forms.CharField(required=False, label=_("Site web"),
                               widget=forms.TextInput(attrs={"tabindex": "-1", "autocomplete": "off"}))

    class Meta:
        model = Utilisateur
        fields = ("username", "email")

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["username"].label = _("Identifiant")
        self.fields["username"].help_text = _("Lettres, chiffres et @ . + - _ ; c'est ce que voit votre formateur.")
        self.fields["email"].required = True
        self.fields["email"].label = _("Adresse e-mail")
        self.fields["email"].help_text = _("Un lien de confirmation vous y sera envoyé.")
        self.fields["email"].widget.attrs.update(autocomplete="email", inputmode="email")
        # une phrase courte au lieu de la liste des quatre règles de Django (les règles restent appliquées)
        self.fields["password1"].help_text = _("8 caractères minimum, pas seulement des chiffres.")
        self.fields["password2"].label = _("Confirmer le mot de passe")
        self.fields["password2"].help_text = ""

    def clean_email(self):
        email = self.cleaned_data["email"].strip()
        if Utilisateur.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError(_("Un compte utilise déjà cette adresse e-mail."))
        return email.lower()

    @property
    def est_robot(self) -> bool:
        return bool(self.data.get("site_web"))


def empreinte_ip(request) -> str:
    """HMAC de l'adresse IP : on limite les inscriptions sans jamais stocker l'adresse en clair."""
    ip = (request.META.get(settings.INSCRIPTION_ENTETE_IP) or request.META.get("REMOTE_ADDR", "")).split(",")[0].strip()
    return hmac.new(settings.SECRET_KEY.encode(), ip.encode(), hashlib.sha256).hexdigest()


def inscriptions_depassees(empreinte: str) -> bool:
    depuis = timezone.now() - timedelta(hours=1)
    InscriptionRecente.objects.filter(cree_le__lt=depuis).delete()
    return InscriptionRecente.objects.filter(empreinte_ip=empreinte).count() >= settings.INSCRIPTIONS_MAX_PAR_HEURE


def _cle(identifiant) -> str:
    return (identifiant or "").strip().lower()[:150]


class ConnexionLimitee(AuthenticationForm):
    """Verrouille un identifiant (existant ou non) après trop d'échecs : ne révèle pas quels comptes existent.

    L'adresse IP n'est pas utilisée : derrière le proxy de PythonAnywhere, elle est commune à tous.
    """

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["username"].label = _("Identifiant")

    def clean(self):
        cle = _cle(self.cleaned_data.get("username"))
        depuis = timezone.now() - settings.CONNEXION_VERROU
        if EchecConnexion.objects.filter(identifiant=cle, cree_le__gte=depuis).count() >= settings.CONNEXION_ECHECS_MAX:
            raise ValidationError(_("Trop de tentatives de connexion. Réessayez dans quelques minutes."), code="verrou")
        try:
            return super().clean()
        except ValidationError:
            if self._compte_non_active():
                raise ValidationError(
                    _("Votre compte n'est pas encore activé. Ouvrez le lien reçu par e-mail : regardez aussi dans les "
                      "courriers indésirables (Spam)."), code="inactif")
            EchecConnexion.objects.filter(cree_le__lt=depuis).delete()
            EchecConnexion.objects.create(identifiant=cle)
            raise

    def _compte_non_active(self) -> bool:
        """Vrai seulement si l'identifiant et le mot de passe sont justes : un compte inconnu reste indiscernable."""
        u = Utilisateur.objects.filter(username__iexact=(self.cleaned_data.get("username") or "").strip(),
                                       is_active=False).first()
        return bool(u and u.check_password(self.cleaned_data.get("password") or ""))

    def confirm_login_allowed(self, user):
        super().confirm_login_allowed(user)
        EchecConnexion.objects.filter(identifiant=_cle(self.cleaned_data.get("username"))).delete()


class DemandeMotDePasse(PasswordResetForm):
    """Mot de passe oublié : mêmes libellés que l'inscription ; Django n'indique jamais si l'adresse existe."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["email"].label = _("Adresse e-mail")
        self.fields["email"].widget.attrs.update(autocomplete="email", inputmode="email")


class NouveauMotDePasse(SetPasswordForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["new_password1"].label = _("Nouveau mot de passe")
        self.fields["new_password1"].help_text = _("8 caractères minimum, pas seulement des chiffres.")
        self.fields["new_password2"].label = _("Confirmer le mot de passe")
        self.fields["new_password2"].help_text = ""
