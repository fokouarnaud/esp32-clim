from django.apps import AppConfig


class ComptesConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "comptes"
    verbose_name = "Comptes"

    def ready(self):
        from django.contrib.auth.signals import user_logged_in

        from .signaux import rattacher

        # weak=False : un récepteur tenu par référence faible peut être libéré (constaté en Python 3.12)
        user_logged_in.connect(rattacher, weak=False, dispatch_uid="comptes.rattacher_progression")
