"""Vérification de l'adresse e-mail (comme electroschool) : jeton à usage unique, envoyé par SMTP (Gmail)."""
from django.contrib.auth.tokens import PasswordResetTokenGenerator
from django.core.mail import send_mail
from django.template.loader import render_to_string
from django.urls import reverse
from django.utils.encoding import force_bytes
from django.utils.http import urlsafe_base64_encode
from django.utils.translation import gettext as _


class JetonVerification(PasswordResetTokenGenerator):
    """Le jeton change dès que le compte est activé : le lien ne sert qu'une fois."""
    key_salt = "comptes.verification.JetonVerification"

    def _make_hash_value(self, user, timestamp):
        return f"{user.pk}{timestamp}{user.is_active}{user.email_verifie}{user.email}"


jeton_verification = JetonVerification()


def objet_verification() -> str:
    """Objet du mail de confirmation, aussi affiché à l'élève pour qu'il le retrouve dans ses spams (G45)."""
    return _("Confirmez votre inscription aux Enquêtes au capillaire")


def envoyer_verification(request, utilisateur) -> None:
    uid = urlsafe_base64_encode(force_bytes(utilisateur.pk))
    lien = request.build_absolute_uri(reverse("verifier", args=[uid, jeton_verification.make_token(utilisateur)]))
    send_mail(subject=objet_verification(),
              message=render_to_string("comptes/email/verification.txt", {"utilisateur": utilisateur, "lien": lien}),
              from_email=None, recipient_list=[utilisateur.email])
