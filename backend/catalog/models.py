from django.db import models

from accounts.constants import DOMAINES, NIVEAUX

STATUTS_VERIFICATION = [
    ("verifie", "Fiche vérifiée (source officielle)"),
    ("partiel", "Référencée TEK-UP — fiche à compléter"),
    ("admin", "Complétée par l'administration"),
    ("non_verifie", "Non vérifiée"),
    ("hors_catalogue", "Hors catalogue TEK-UP"),
]

STATUTS_EDITEUR = [
    ("active", "Proposée par l'éditeur"),
    ("retiree", "Retirée par l'éditeur"),
]

# Where a value comes from. Stored per field in Certification.provenance.
PROVENANCES = ("officiel", "admin", "estimation")

NIVEAUX_CONFIANCE = [
    ("officielle", "Basée sur le guide officiel de l'éditeur"),
    ("estimee", "Estimée à partir des compétences / fallback"),
]


class Certification(models.Model):
    # --- Identification --------------------------------------------------
    code = models.CharField(
        max_length=40, unique=True, help_text="Référence catalogue Certi-Up (unique)."
    )
    code_examen = models.CharField(
        max_length=40, null=True, blank=True, help_text="Code d'examen officiel de l'éditeur."
    )
    nom = models.CharField(max_length=200)
    libelle_tekup = models.CharField(max_length=200, null=True, blank=True)
    fournisseur = models.CharField(max_length=100)
    domaine = models.CharField(max_length=30, choices=DOMAINES)
    sous_domaine = models.CharField(max_length=150, null=True, blank=True)
    categorie_tekup = models.CharField(max_length=255, null=True, blank=True)
    niveau = models.CharField(max_length=20, choices=NIVEAUX, null=True, blank=True)
    niveau_officiel = models.CharField(max_length=100, null=True, blank=True)

    # --- Présentation (texte libre : une ligne = un élément pour les listes) ---
    description = models.TextField(null=True, blank=True)
    objectifs = models.TextField(null=True, blank=True)
    public_cible = models.TextField(null=True, blank=True)
    competences = models.TextField(null=True, blank=True)
    prerequis = models.TextField(null=True, blank=True)
    debouches = models.TextField(null=True, blank=True)
    technologies = models.TextField(null=True, blank=True)

    # --- Préparation --------------------------------------------------------
    # Volume horaire de préparation, en heures (null = non renseigné).
    duree_preparation_heures = models.PositiveIntegerField(null=True, blank=True)
    duree_preparation_semaines = models.PositiveIntegerField(null=True, blank=True)

    # --- Examen -----------------------------------------------------------
    duree_examen_minutes = models.PositiveIntegerField(null=True, blank=True)
    format_examen = models.TextField(null=True, blank=True)
    nombre_questions = models.PositiveIntegerField(null=True, blank=True)
    note_reussite = models.CharField(max_length=100, null=True, blank=True)
    langue_examen = models.TextField(null=True, blank=True)
    modalites_examen = models.TextField(null=True, blank=True)

    # --- Finances ---------------------------------------------------------
    # Valeur indicative publique de l'examen : ce n'est PAS un montant demandé
    # à l'étudiant.
    valeur_indicative = models.DecimalField(
        max_digits=10, decimal_places=2, null=True, blank=True
    )
    prix_etudiant = models.DecimalField(
        max_digits=10, decimal_places=2, null=True, blank=True,
        help_text="Montant réellement payé par l'étudiant, uniquement s'il est officiel.",
    )
    devise = models.CharField(max_length=3, null=True, blank=True)
    incluse_frais_tekup = models.BooleanField(null=True, blank=True)
    incluse_bourse = models.BooleanField(null=True, blank=True)

    # --- Visuel & sources -------------------------------------------------------
    image = models.CharField(max_length=500, null=True, blank=True)
    source_url = models.URLField(max_length=500, null=True, blank=True)
    provider_url = models.URLField(max_length=500, null=True, blank=True)
    source_catalogue = models.URLField(max_length=500, null=True, blank=True)
    # Lien collé par l'admin vers le guide d'examen officiel (domaine autorisé).
    # L'admin ne saisit jamais modules ni poids : uniquement ce lien.
    guide_officiel_url = models.URLField(
        max_length=500, null=True, blank=True,
        help_text="URL du guide d'examen officiel de l'éditeur (extraction automatique).",
    )
    sources_complementaires = models.JSONField(default=list, blank=True)
    note_source = models.TextField(null=True, blank=True)
    statut_verification = models.CharField(
        max_length=20, choices=STATUTS_VERIFICATION, default="non_verifie"
    )
    statut_editeur = models.CharField(
        max_length=20, choices=STATUTS_EDITEUR, null=True, blank=True
    )
    date_consultation_source = models.DateField(null=True, blank=True)
    # {"champ": "officiel" | "admin" | "estimation"}
    provenance = models.JSONField(default=dict, blank=True)

    est_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["nom", "id"]

    def __str__(self):
        return f"{self.code} - {self.nom}"


class ModuleFormation(models.Model):
    certification = models.ForeignKey(
        Certification, on_delete=models.CASCADE, related_name="modules"
    )
    titre = models.CharField(max_length=255)
    description = models.TextField(null=True, blank=True)
    objectifs = models.TextField(null=True, blank=True)
    duree_estimee_minutes = models.PositiveIntegerField(null=True, blank=True)
    # Texte libre conservé pour compatibilité (ex. « 25–30 % »).
    poids_examen = models.CharField(
        max_length=30, null=True, blank=True, help_text="Pondération officielle, ex. « 25–30 % »."
    )
    # Poids numérique normalisé (0–100) utilisé par le moteur de planification.
    poids_pourcent = models.DecimalField(
        max_digits=5, decimal_places=2, null=True, blank=True,
        help_text="Poids numérique du domaine (somme ≈ 100). Rempli par extraction officielle.",
    )
    ordre = models.PositiveIntegerField(default=1)
    source = models.CharField(max_length=20, default="admin")
    source_url = models.URLField(max_length=500, null=True, blank=True)
    # Métadonnées d'extraction (exigence : source officielle, transparence).
    niveau_confiance = models.CharField(
        max_length=20, choices=NIVEAUX_CONFIANCE, default="estimee"
    )
    version_guide = models.CharField(max_length=80, null=True, blank=True)
    date_recuperation = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["certification_id", "ordre", "id"]

    def __str__(self):
        return f"{self.certification_id} · {self.ordre}. {self.titre}"

    @property
    def poids_effectif(self):
        """Poids utilisé par le planificateur (numérique ou parsé)."""
        if self.poids_pourcent is not None:
            return float(self.poids_pourcent)
        from ai_engine.planner import parse_weight
        return parse_weight(self.poids_examen)


class Chapitre(models.Model):
    module = models.ForeignKey(
        ModuleFormation, on_delete=models.CASCADE, related_name="chapitres"
    )
    titre = models.CharField(max_length=255)
    description = models.TextField(null=True, blank=True)
    contenu = models.TextField(null=True, blank=True)
    duree_estimee_minutes = models.PositiveIntegerField(null=True, blank=True)
    competences = models.TextField(null=True, blank=True)
    ordre = models.PositiveIntegerField(default=1)

    class Meta:
        ordering = ["module_id", "ordre", "id"]

    def __str__(self):
        return self.titre


TYPES_RESSOURCE = [
    ("cours", "Cours"),
    ("document", "Document"),
    ("video", "Vidéo"),
    ("exercice", "Exercice"),
    ("lien", "Lien officiel"),
    ("autre", "Autre"),
]


class RessourcePedagogique(models.Model):
    certification = models.ForeignKey(
        Certification, on_delete=models.CASCADE, related_name="ressources"
    )
    module = models.ForeignKey(
        ModuleFormation, on_delete=models.SET_NULL, null=True, blank=True,
        related_name="ressources",
    )
    chapitre = models.ForeignKey(
        Chapitre, on_delete=models.SET_NULL, null=True, blank=True, related_name="ressources"
    )
    titre = models.CharField(max_length=255)
    description = models.TextField(null=True, blank=True)
    type_ressource = models.CharField(max_length=20, choices=TYPES_RESSOURCE, default="lien")
    url = models.URLField(max_length=500, null=True, blank=True)
    source = models.CharField(max_length=255, null=True, blank=True)
    ordre = models.PositiveIntegerField(default=1)

    class Meta:
        ordering = ["certification_id", "ordre", "id"]

    def __str__(self):
        return self.titre
