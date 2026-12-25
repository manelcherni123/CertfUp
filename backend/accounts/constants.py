"""Domain constants shared by accounts and catalogue.

Keep every editable choice list here so the platform can be adapted easily.
"""

NIVEAUX_ETUDE = [
    ("cp1", "Cycle préparatoire 1"),
    ("cp2", "Cycle préparatoire 2"),
    ("ing1", "Ingénieur 1"),
    ("ing2", "Ingénieur 2"),
    ("ing3", "Ingénieur 3"),
    ("autre", "Autre"),
]

FILIERES = [
    ("cycle_prepa", "Cycle préparatoire"),
    ("genie_logiciel", "Génie logiciel et systèmes d'information"),
    ("data_science", "Data Science et ingénierie"),
    ("mobile_embarque", "Développement mobile et systèmes embarqués"),
    ("telecom", "Télécommunications (Radio et réseaux cœur)"),
    ("autre", "Autre"),
]

# Domain codes -> French labels. Used both for certifications and student interests.
# Sprint 2 adds "gouvernance", "stockage" and "telecom" to cover every field of the
# official TEK-UP catalogue (https://tek-up.de/certif/).
DOMAINES = [
    ("cloud", "Cloud"),
    ("ia_data", "IA et Data"),
    ("securite", "Cybersécurité"),
    ("reseaux", "Réseaux"),
    ("developpement", "Développement logiciel"),
    ("devops", "DevOps et automatisation"),
    ("bases_de_donnees", "Bases de données"),
    ("gestion_projet", "Gestion de projet"),
    ("administration_systeme", "Administration système"),
    ("gouvernance", "Management, audit et gouvernance des SI"),
    ("stockage", "Stockage"),
    ("telecom", "Télécommunications"),
]

DOMAINE_CODES = [code for code, _label in DOMAINES]
DOMAINE_LABELS = dict(DOMAINES)

# Certification difficulty levels.
NIVEAUX = [
    ("debutant", "Débutant"),
    ("intermediaire", "Intermédiaire"),
    ("avance", "Avancé"),
]

ROLES = [
    ("student", "Étudiant"),
    ("admin", "Administrateur"),
]

MAX_CENTRES_INTERET = 12
