from django.apps import AppConfig


class ComptesConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "comptes"
    verbose_name = "Comptes"

    def ready(self):
        from django.contrib.auth.signals import user_logged_in

        from enquetes.services import rattacher_au_compte

        def rattacher(sender, request, user, **kwargs):
            if request is not None and hasattr(request, "session"):
                rattacher_au_compte(request, user)

        user_logged_in.connect(rattacher, dispatch_uid="comptes.rattacher_progression")
