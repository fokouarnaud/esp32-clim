"""Comptes des élèves : identifiant, adresse e-mail vérifiée (G18) et mot de passe ; aucun nom réel exigé."""
import uuid

from django.contrib.auth.models import AbstractUser
from django.db import models


class Utilisateur(AbstractUser):
    """Élève ou formateur. Clé UUID (jamais un compteur devinable) ; adresse e-mail obligatoire, unique et vérifiée."""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    email = models.EmailField("adresse e-mail", unique=True)
    email_verifie = models.BooleanField(default=False)


class EchecConnexion(models.Model):
    """Échec de connexion pour un identifiant saisi (existant ou non) : verrouillage temporaire."""
    identifiant = models.CharField(max_length=150, db_index=True)
    cree_le = models.DateTimeField(auto_now_add=True, db_index=True)


class InscriptionRecente(models.Model):
    """Empreinte HMAC de l'adresse IP d'une inscription (jamais l'adresse en clair)."""
    empreinte_ip = models.CharField(max_length=64, db_index=True)
    cree_le = models.DateTimeField(auto_now_add=True, db_index=True)
