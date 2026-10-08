from django.db import models

from accounts.constants import DOMAINES, NIVEAUX


class Certification(models.Model):
    code = models.CharField(max_length=30, unique=True)
    nom = models.CharField(max_length=200)
    fournisseur = models.CharField(max_length=100)
    domaine = models.CharField(max_length=30, choices=DOMAINES)
    niveau = models.CharField(max_length=20, choices=NIVEAUX)

    # Text fields are stored as NCLOB by Oracle: never filter/search/order them.
    description = models.TextField(null=True, blank=True)
    competences = models.TextField(null=True, blank=True)
    prerequis = models.TextField(null=True, blank=True)
    debouches = models.TextField(null=True, blank=True)

    duree_preparation_heures = models.PositiveIntegerField()
    duree_examen_minutes = models.PositiveIntegerField(null=True, blank=True)
    prix = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    devise = models.CharField(max_length=3, default="TND")
    incluse_bourse = models.BooleanField(default=False)
    est_active = models.BooleanField(default=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["nom", "id"]

    def __str__(self):
        return f"{self.code} - {self.nom}"
