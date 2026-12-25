from django.contrib.auth.models import AbstractUser
from django.db import models

from .constants import FILIERES, NIVEAUX_ETUDE, ROLES
from .managers import UserManager


class User(AbstractUser):
    """Custom user identified by email. Students and administrators share it."""

    username = None
    email = models.EmailField(unique=True, max_length=254)
    first_name = models.CharField(max_length=100)
    last_name = models.CharField(max_length=100)
    role = models.CharField(max_length=10, choices=ROLES, default="student")

    # Student profile fields (null for administrators).
    niveau_etude = models.CharField(
        max_length=20, choices=NIVEAUX_ETUDE, null=True, blank=True
    )
    filiere = models.CharField(
        max_length=30, choices=FILIERES, null=True, blank=True
    )
    # Stored as a comma-separated list of domain codes, exposed as a list by the API.
    centres_interet = models.CharField(max_length=255, null=True, blank=True)
    objectifs_carriere = models.TextField(null=True, blank=True)
    # Compétences déclarées par l'étudiant (une par ligne) — utilisées par le
    # moteur de recommandation (US08).
    competences = models.TextField(null=True, blank=True)
    # Style d'avatar généré (dégradé + initiales) choisi dans le profil.
    avatar_style = models.PositiveSmallIntegerField(default=0)

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = ["first_name", "last_name"]

    objects = UserManager()

    class Meta:
        ordering = ["id"]

    def __str__(self):
        return self.email

    @property
    def full_name(self):
        return f"{self.first_name} {self.last_name}".strip()

    def get_centres_interet(self):
        if not self.centres_interet:
            return []
        return [code for code in self.centres_interet.split(",") if code]

    def get_competences(self):
        if not self.competences:
            return []
        return [line.strip() for line in self.competences.splitlines() if line.strip()]

    def set_centres_interet(self, codes):
        codes = [code for code in (codes or []) if code]
        self.centres_interet = ",".join(codes) if codes else None
