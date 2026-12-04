"""Comptes des élèves : identifiant et mot de passe seulement (aucune donnée personnelle exigée, NJ7)."""
from django.contrib.auth.models import AbstractUser
from django.db import models


class Utilisateur(AbstractUser):
    """Modèle personnalisé dès le départ (bonne pratique Django), extensible sans migration de rupture."""


class EchecConnexion(models.Model):
    """Échec de connexion pour un identifiant saisi (existant ou non) : verrouillage temporaire."""
    identifiant = models.CharField(max_length=150, db_index=True)
    cree_le = models.DateTimeField(auto_now_add=True, db_index=True)


class InscriptionRecente(models.Model):
    """Empreinte HMAC de l'adresse IP d'une inscription (jamais l'adresse en clair)."""
    empreinte_ip = models.CharField(max_length=64, db_index=True)
    cree_le = models.DateTimeField(auto_now_add=True, db_index=True)
