"""Réglages Django du jeu de dépannage CF-DDF (US-H3, G17). Secrets : environnement ou .env du serveur."""
import os
from datetime import timedelta
from pathlib import Path

from django.core.exceptions import ImproperlyConfigured
from django.utils.translation import gettext_lazy as _

from .env import charger_env

BASE_DIR = Path(__file__).resolve().parent.parent
charger_env(BASE_DIR / ".env")  # fichier du serveur, ignoré par git

CLE_DEV = "dev-non-securisee-ne-jamais-utiliser-en-production"
SECRET_KEY = os.environ.get("DJANGO_SECRET_KEY") or CLE_DEV
DEBUG = os.environ.get("DJANGO_DEBUG", "1") == "1"
if not DEBUG and (SECRET_KEY == CLE_DEV or len(SECRET_KEY) < 50 or len(set(SECRET_KEY)) < 5):
    raise ImproperlyConfigured("DJANGO_SECRET_KEY doit être définie (au moins 50 caractères variés) en production.")
ALLOWED_HOSTS = [h for h in os.environ.get("DJANGO_ALLOWED_HOSTS", "localhost,127.0.0.1,testserver").split(",") if h]
CSRF_TRUSTED_ORIGINS = [f"https://{h}" for h in ALLOWED_HOSTS if "." in h and h != "127.0.0.1"]

# Données du jeu : jeu_web/donnees du dépôt (générées depuis le firmware), sauf réglage contraire.
JEU_DONNEES = Path(os.environ.get("JEU_DONNEES", BASE_DIR / "donnees"))

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "comptes",
    "enquetes",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.locale.LocaleMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "enquetes.verrous.VerrouJeuxMiddleware",  # G44 : jeux ouverts au fil de la progression
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

JEUX_PROGRESSIFS = True  # G44 ; coupé dans les tests qui jouent un jeu sans progression

ROOT_URLCONF = "config.urls"
TEMPLATES = [{
    "BACKEND": "django.template.backends.django.DjangoTemplates",
    "DIRS": [BASE_DIR / "templates"],
    "APP_DIRS": True,
    "OPTIONS": {"context_processors": [
        "django.template.context_processors.request",
        "django.contrib.auth.context_processors.auth",
        "django.contrib.messages.context_processors.messages",
        "django.template.context_processors.i18n",
        "enquetes.contexte.jeu",
    ]},
}]
WSGI_APPLICATION = "config.wsgi.application"

DATABASES = {"default": {
    "ENGINE": "django.db.backends.sqlite3",
    "NAME": Path(os.environ.get("DJANGO_DB_PATH", BASE_DIR / "db.sqlite3")),
    # US-H3.32 (fluidité) : le journal est tronqué au lieu d'être recréé à chaque commit ; synchronous reste FULL.
    # Pas de WAL : il exige une mémoire partagée, peu sûre sur le disque réseau de PythonAnywhere.
    "OPTIONS": {"init_command": "PRAGMA journal_mode=TRUNCATE; PRAGMA synchronous=FULL;"},
}}
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

AUTH_USER_MODEL = "comptes.Utilisateur"
LOGIN_URL = "connexion"
LOGIN_REDIRECT_URL = "carte"
LOGOUT_REDIRECT_URL = "accueil"
AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator", "OPTIONS": {"min_length": 8}},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]
# Force brute : verrouillage d'un identifiant après CONNEXION_ECHECS_MAX échecs pendant CONNEXION_VERROU.
CONNEXION_ECHECS_MAX = 5
CONNEXION_VERROU = timedelta(minutes=15)
# Inscriptions par adresse IP (empreinte HMAC, jamais en clair) et par heure.
INSCRIPTIONS_MAX_PAR_HEURE = int(os.environ.get("INSCRIPTIONS_MAX_PAR_HEURE", "10"))
INSCRIPTION_ENTETE_IP = os.environ.get("INSCRIPTION_ENTETE_IP", "REMOTE_ADDR")

# E-mail sortant (comme electroschool) : Gmail SMTP, seul autorisé sur le plan gratuit de PythonAnywhere ;
# mot de passe d'application dans le .env du serveur, jamais dans git. Sans mot de passe : console.
EMAIL_HOST = os.environ.get("EMAIL_HOST", "smtp.gmail.com")
EMAIL_PORT = int(os.environ.get("EMAIL_PORT", "587"))
EMAIL_USE_TLS = os.environ.get("EMAIL_USE_TLS", "1") == "1"
EMAIL_HOST_USER = os.environ.get("EMAIL_HOST_USER", "")
EMAIL_HOST_PASSWORD = os.environ.get("EMAIL_HOST_PASSWORD", "")
EMAIL_BACKEND = ("django.core.mail.backends.smtp.EmailBackend" if EMAIL_HOST_PASSWORD
                 else "django.core.mail.backends.console.EmailBackend")
DEFAULT_FROM_EMAIL = f"Enquêtes au capillaire <{EMAIL_HOST_USER}>" if EMAIL_HOST_USER else "webmaster@localhost"
PASSWORD_RESET_TIMEOUT = 3600 * 24

LANGUAGE_CODE = "fr"
LANGUAGES = [("fr", _("Français")), ("en", _("English"))]
LOCALE_PATHS = [BASE_DIR / "locale"]
TIME_ZONE = "Africa/Douala"
USE_I18N = True
USE_TZ = True

STATIC_URL = "static/"
STATIC_ROOT = Path(os.environ.get("DJANGO_STATIC_ROOT", BASE_DIR / "staticfiles"))

SESSION_COOKIE_AGE = 60 * 60 * 24 * 180  # connexion gardée six mois (session en base SQLite)
if not DEBUG:
    SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
    SECURE_SSL_REDIRECT = True
    SESSION_COOKIE_SECURE = True
    CSRF_COOKIE_SECURE = True
    SECURE_HSTS_SECONDS = 60 * 60 * 24 * 30
    SECURE_CONTENT_TYPE_NOSNIFF = True
    SECURE_REFERRER_POLICY = "same-origin"
