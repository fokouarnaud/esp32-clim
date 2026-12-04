"""Relie chaque champ à son aide et à son message d'erreur (aria-describedby, aria-invalid) pour les lecteurs d'écran."""
from django import template

register = template.Library()


@register.filter
def relie(champ):
    ids = []
    if champ.help_text:
        ids.append(f"{champ.auto_id}_helptext")
    attrs = {}
    if champ.errors:
        ids.append(f"{champ.auto_id}_erreur")
        attrs["aria-invalid"] = "true"
    if ids:
        attrs["aria-describedby"] = " ".join(ids)
    return champ.as_widget(attrs=attrs)
