"""Tables SQLite du jeu (PRD-8.4) : ResultatNiveau, Examen, Manche, IndiceOuvert.

Une manche appartient à un compte ou, pour un visiteur, à l'identifiant aléatoire gardé dans sa session
(« visiteur ») ; ses valeurs se recalculent depuis la graine, rien d'autre n'est stocké.
"""
import uuid

from django.conf import settings
from django.db import models


class ResultatNiveau(models.Model):
    utilisateur = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="resultats")
    niveau_code = models.CharField(max_length=4)
    meilleures_etoiles = models.PositiveSmallIntegerField(default=0)
    tentatives = models.PositiveIntegerField(default=0)
    derniere_date = models.DateField()

    class Meta:
        constraints = [models.UniqueConstraint(fields=["utilisateur", "niveau_code"], name="un_resultat_par_niveau")]


class Examen(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    utilisateur = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.CASCADE)
    visiteur = models.CharField(max_length=32, blank=True, db_index=True)
    graine = models.BigIntegerField()
    ordre = models.JSONField()
    debut = models.DateTimeField(auto_now_add=True)
    fin = models.DateTimeField(null=True, blank=True)
    etoiles = models.PositiveSmallIntegerField(null=True, blank=True)


class Manche(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    utilisateur = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.CASCADE)
    visiteur = models.CharField(max_length=32, blank=True, db_index=True)
    niveau_code = models.CharField(max_length=4)
    graine = models.BigIntegerField()
    examen = models.ForeignKey(Examen, null=True, blank=True, on_delete=models.CASCADE, related_name="manches")
    rang = models.PositiveSmallIntegerField(null=True, blank=True)
    debut = models.DateTimeField(auto_now_add=True)
    fin = models.DateTimeField(null=True, blank=True)
    defaut_choisi = models.CharField(max_length=8, blank=True)
    action_choisie = models.CharField(max_length=200, blank=True)
    duree_s = models.PositiveIntegerField(null=True, blank=True)
    etoiles = models.PositiveSmallIntegerField(null=True, blank=True)
    points = models.PositiveSmallIntegerField(null=True, blank=True)
    action_ok = models.BooleanField(null=True)


class IndiceOuvert(models.Model):
    manche = models.ForeignKey(Manche, on_delete=models.CASCADE, related_name="indices")
    ordre = models.PositiveSmallIntegerField()
    famille = models.CharField(max_length=8)
    cible = models.CharField(max_length=10)
    cout = models.PositiveSmallIntegerField()

    class Meta:
        ordering = ["ordre"]
        constraints = [models.UniqueConstraint(fields=["manche", "famille", "cible"], name="indice_unique")]
