"""Tables SQLite du jeu (PRD-8.4) : ResultatNiveau, Examen, Manche, IndiceOuvert.

Toute manche, tout examen et toute étoile appartiennent à un compte (G19 : jouer exige d'être connecté) ;
les valeurs d'une manche se recalculent depuis la graine, rien d'autre n'est stocké.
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
    utilisateur = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    graine = models.BigIntegerField()
    ordre = models.JSONField()
    debut = models.DateTimeField(auto_now_add=True)
    fin = models.DateTimeField(null=True, blank=True)
    etoiles = models.PositiveSmallIntegerField(null=True, blank=True)
    test = models.CharField(max_length=4, blank=True, default="")  # US-H3.22 : "" (examen), "pre" ou "post"


class Manche(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    utilisateur = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    niveau_code = models.CharField(max_length=4)
    graine = models.BigIntegerField()
    lisibilite = models.CharField(max_length=8, blank=True, default="")  # US-H3.23 : "", "lisible" ou "subtil"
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
    calculs = models.JSONField(null=True, blank=True)  # atelier N0 (G22) : saisies brutes de l'élève


class IndiceOuvert(models.Model):
    manche = models.ForeignKey(Manche, on_delete=models.CASCADE, related_name="indices")
    ordre = models.PositiveSmallIntegerField()
    famille = models.CharField(max_length=8)
    cible = models.CharField(max_length=10)
    cout = models.PositiveSmallIntegerField()

    class Meta:
        ordering = ["ordre"]
        constraints = [models.UniqueConstraint(fields=["manche", "famille", "cible"], name="indice_unique")]


class Intervention(models.Model):
    """Procédure de dépannage jouée après un bon diagnostic (US-H3.11), notée à part de la manche."""

    DIFFICULTES = [("guidee", "guidée"), ("aidee", "aidée"), ("autonome", "autonome")]  # US-H3.12

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    manche = models.OneToOneField(Manche, on_delete=models.CASCADE, related_name="intervention")
    difficulte = models.CharField(max_length=8, choices=DIFFICULTES, default="autonome")
    debut = models.DateTimeField(auto_now_add=True)
    fin = models.DateTimeField(null=True, blank=True)
    etoiles = models.PositiveSmallIntegerField(null=True, blank=True)
    remise_en_service_ok = models.BooleanField(null=True)
    mesures_controle = models.JSONField(default=list, blank=True)  # tournée de contrôle : grandeurs mesurées


class GesteJoue(models.Model):
    intervention = models.ForeignKey(Intervention, on_delete=models.CASCADE, related_name="gestes")
    rang = models.PositiveSmallIntegerField()
    geste_code = models.CharField(max_length=32)
    accepte = models.BooleanField()
    ts = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["rang"]
        constraints = [models.UniqueConstraint(fields=["intervention", "rang"], name="un_geste_par_rang")]


class ReponseEclair(models.Model):
    """Réponse à une question éclair (US-H3.19, US-H3.20) : une par élève et par question (graine), en base (G19).
    La question se recalcule depuis la graine ; seuls le type, la justesse et le délai sont gardés."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    utilisateur = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="reponses_eclair")
    graine = models.BigIntegerField()
    type = models.CharField(max_length=12)
    juste = models.BooleanField()
    tardif = models.BooleanField()
    ts = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["ts"]
        constraints = [models.UniqueConstraint(fields=["utilisateur", "graine"], name="une_reponse_eclair_par_question")]


class Revision(models.Model):
    """Panne ratée à revoir (US-H3.21) : une ligne par élève et par cas, en base (G19)."""

    utilisateur = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="revisions")
    cas_code = models.CharField(max_length=8)
    rang = models.PositiveSmallIntegerField(default=0)  # intervalle courant (regles_jeu.json, revision.intervalles_j)
    prochaine_date = models.DateField()
    ratees = models.PositiveSmallIntegerField(default=1)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["utilisateur", "cas_code"], name="une_revision_par_cas")]


class PartiePT(models.Model):
    """Partie du jeu « P/T éclair » (US-H4.2) : questions tirées de graine, graine + 1… ; en base (G19)."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    utilisateur = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="parties_pt")
    graine = models.PositiveIntegerField()
    debut = models.DateTimeField(auto_now_add=True)
    fin = models.DateTimeField(null=True, blank=True)
    reponses = models.JSONField(default=list)  # [{"choix", "reponse", "juste"}], dans l'ordre des questions
    bonnes = models.PositiveSmallIntegerField(default=0)
    etoiles = models.PositiveSmallIntegerField(default=0)


class PartieMES(models.Model):
    """Partie du jeu « Mise en service » (US-H4.3) : gestes faits dans l'ordre, erreurs, étoiles ; en base (G19)."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    utilisateur = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="parties_mes")
    graine = models.PositiveIntegerField()  # ordre de présentation des gestes
    jeu = models.CharField(max_length=12, default="mes")  # mes (US-H4.3) ou montage (US-H4.6) : même moteur
    debut = models.DateTimeField(auto_now_add=True)
    fin = models.DateTimeField(null=True, blank=True)
    faits = models.JSONField(default=list)
    erreurs = models.PositiveSmallIntegerField(default=0)
    dernier = models.JSONField(default=dict, blank=True)  # retour du dernier appui : {"code", "juste"}
    etoiles = models.PositiveSmallIntegerField(default=0)


class PartieEcran(models.Model):
    """Partie du jeu « Écran de surveillance » (US-H4.4, G34) ; questions tirées de la graine ; en base (G19)."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    utilisateur = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="parties_ecran")
    graine = models.PositiveIntegerField()
    debut = models.DateTimeField(auto_now_add=True)
    fin = models.DateTimeField(null=True, blank=True)
    reponses = models.JSONField(default=list)  # [{"choix", "juste"}], dans l'ordre des questions
    bonnes = models.PositiveSmallIntegerField(default=0)
    etoiles = models.PositiveSmallIntegerField(default=0)


class PartieElec(models.Model):
    """Partie du jeu « Électricité du groupe » (US-H4.5, G36) ; questions tirées de la graine ; en base (G19)."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    utilisateur = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="parties_elec")
    graine = models.PositiveIntegerField()
    debut = models.DateTimeField(auto_now_add=True)
    fin = models.DateTimeField(null=True, blank=True)
    reponses = models.JSONField(default=list)  # [{"choix", "juste"}], dans l'ordre des questions
    bonnes = models.PositiveSmallIntegerField(default=0)
    etoiles = models.PositiveSmallIntegerField(default=0)


class PartieFluides(models.Model):
    """Partie du jeu « Fluides, huiles et moteurs » (US-H5.2, US-H5.3) ; questions tirées de la graine ; en base (G19)."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    utilisateur = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="parties_fluides")
    graine = models.PositiveIntegerField()
    debut = models.DateTimeField(auto_now_add=True)
    fin = models.DateTimeField(null=True, blank=True)
    reponses = models.JSONField(default=list)  # [{"choix", "juste"}], dans l'ordre des questions
    bonnes = models.PositiveSmallIntegerField(default=0)
    etoiles = models.PositiveSmallIntegerField(default=0)


class PartieBanc(models.Model):
    """Partie du banc de sélection du compresseur (US-H5.9, G41) : chaque mise en marche est un essai ; en base (G19)."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    utilisateur = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="parties_banc")
    debut = models.DateTimeField(auto_now_add=True)
    fin = models.DateTimeField(null=True, blank=True)
    essais = models.JSONField(default=list)  # [{"fluide", "huile", "plage", "cv", "codes"}]
    etoiles = models.PositiveSmallIntegerField(default=0)


class PartieMoteur(models.Model):
    """Partie du jeu « Moteur et cheval-vapeur » (US-H5.6) ; questions tirées de la graine ; en base (G19)."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    utilisateur = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="parties_moteur")
    graine = models.PositiveIntegerField()
    debut = models.DateTimeField(auto_now_add=True)
    fin = models.DateTimeField(null=True, blank=True)
    reponses = models.JSONField(default=list)  # [{"choix", "juste"}], dans l'ordre des questions
    bonnes = models.PositiveSmallIntegerField(default=0)
    etoiles = models.PositiveSmallIntegerField(default=0)


class PartieCompresseurs(models.Model):
    """Partie du jeu « Types de compresseurs » (US-H5.10, G43) ; questions tirées de la graine ; en base (G19)."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    utilisateur = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="parties_compresseurs")
    graine = models.PositiveIntegerField()
    debut = models.DateTimeField(auto_now_add=True)
    fin = models.DateTimeField(null=True, blank=True)
    reponses = models.JSONField(default=list)  # [{"choix", "juste"}], dans l'ordre des questions
    bonnes = models.PositiveSmallIntegerField(default=0)
    etoiles = models.PositiveSmallIntegerField(default=0)
