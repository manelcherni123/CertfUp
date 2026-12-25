"""Préparation des données pour le moteur de recommandation (US08).

Ce module transforme les objets métier (profil étudiant, certifications,
favoris, parcours) en structures simples et en documents texte normalisés.
Il ne dépend pas des vues Django : il peut être testé isolément.

Le petit thésaurus ci-dessous fait le pont entre le vocabulaire français du
profil (centres d'intérêt, filière) et le vocabulaire, souvent anglais, des
intitulés officiels de certification. Il est volontairement explicite pour que
chaque correspondance reste explicable.
"""

import re
import unicodedata
from dataclasses import dataclass, field

DOMAIN_THESAURUS = {
    "cloud": "cloud aws azure huawei infrastructure services virtualisation conteneurs kubernetes "
             "architecture solutions administrator administration",
    "ia_data": "intelligence artificielle ia ai machine learning data science donnees analytics "
               "analyse big data engineering modele",
    "securite": "securite cybersecurite security cyber hacking ethical pentest offensive defensive "
                "forensic reseau protection risque",
    "reseaux": "reseau reseaux network networking routage commutation routing switching cisco "
               "juniper ip infrastructure",
    "developpement": "developpement programmation programming developer code logiciel software "
                     "python java javascript android application web",
    "devops": "devops automatisation automation ci cd pipeline infrastructure code terraform jenkins "
              "conteneurs kubernetes",
    "bases_de_donnees": "bases donnees database sql base relationnelle administration oracle data",
    "gestion_projet": "gestion projet agile scrum management product owner master equipe",
    "administration_systeme": "administration systeme linux windows server sysadmin system "
                              "administrator exploitation operations",
    "gouvernance": "gouvernance audit management securite information iso 27001 itil cobit "
                   "risque service conformite",
    "stockage": "stockage storage donnees sauvegarde infrastructure",
    "telecom": "telecom telecommunications reseaux operateur radio mobile transmission",
}

FILIERE_THESAURUS = {
    "genie_logiciel": "developpement logiciel software programmation application web base donnees "
                      "systeme information cloud devops",
    "data_science": "data science donnees intelligence artificielle machine learning analytics big data "
                    "python base donnees",
    "mobile_embarque": "developpement mobile android application embarque reseau programmation",
    "telecom": "telecom telecommunications reseau radio coeur network routage",
    "cycle_prepa": "programmation fondamentaux python reseau bases",
    "autre": "",
}

# Domain affinity used by the interest component (1 = same domain).
DOMAIN_AFFINITY = {
    ("cloud", "devops"): 0.6, ("cloud", "administration_systeme"): 0.5,
    ("cloud", "stockage"): 0.4, ("cloud", "securite"): 0.3, ("cloud", "ia_data"): 0.3,
    ("ia_data", "bases_de_donnees"): 0.6, ("ia_data", "developpement"): 0.4,
    ("securite", "reseaux"): 0.5, ("securite", "gouvernance"): 0.6,
    ("securite", "administration_systeme"): 0.3,
    ("reseaux", "telecom"): 0.7, ("reseaux", "administration_systeme"): 0.4,
    ("developpement", "devops"): 0.5, ("developpement", "bases_de_donnees"): 0.4,
    ("devops", "administration_systeme"): 0.5,
    ("gestion_projet", "gouvernance"): 0.5, ("stockage", "administration_systeme"): 0.4,
}

FILIERE_DOMAINS = {
    "genie_logiciel": {"developpement": 1.0, "cloud": 0.7, "devops": 0.8, "bases_de_donnees": 0.7,
                       "gestion_projet": 0.5, "securite": 0.4, "administration_systeme": 0.4},
    "data_science": {"ia_data": 1.0, "bases_de_donnees": 0.8, "developpement": 0.6, "cloud": 0.5},
    "mobile_embarque": {"developpement": 1.0, "reseaux": 0.5, "securite": 0.3},
    "telecom": {"telecom": 1.0, "reseaux": 1.0, "securite": 0.4, "cloud": 0.3},
    "cycle_prepa": {"developpement": 0.6, "reseaux": 0.4},
    "autre": {},
}

STUDY_LEVEL_INDEX = {"cp1": 0, "cp2": 1, "ing1": 2, "ing2": 3, "ing3": 4}

# Compatibility table: study level index -> certification level -> [0, 1].
LEVEL_COMPATIBILITY = {
    0: {"debutant": 1.0, "intermediaire": 0.4, "avance": 0.1},
    1: {"debutant": 1.0, "intermediaire": 0.6, "avance": 0.2},
    2: {"debutant": 1.0, "intermediaire": 0.8, "avance": 0.4},
    3: {"debutant": 0.8, "intermediaire": 1.0, "avance": 0.7},
    4: {"debutant": 0.6, "intermediaire": 1.0, "avance": 1.0},
}

# Keyword heuristic used ONLY internally when a certification has no official
# level. It is never displayed as an official level.
LEVEL_KEYWORDS = [
    ("avance", r"\b(professional|expert|specialty|hcie|hcip|lpic-3|lpi30\d|ii\b|osce|oscp|"
               r"lead|nse 7|jncis|ccnp|ocp)\b"),
    ("debutant", r"\b(fundamentals|foundation|foundational|practitioner|entry|pcep|its|"
                 r"lpi10\d|900|ejpt|i\b|hcia|jncia|nse 4|pccsa)\b"),
    ("intermediaire", r"\b(associate|administrator|engineer|developer|lpic-2|lpi20\d|rhcsa|"
                      r"rhce|ccna|nse 5|pcnsa|cka|ckad)\b"),
]

STOP_WORDS = sorted(set("""
a au aux avec ce ces dans de des du elle en et eux il je la le les leur lui ma mais me meme mes moi
mon ne nos notre nous on ou par pas pour qu que qui sa se ses son sur ta te tes toi ton tu un une
vos votre vous c d j l m n s t y ete etre avoir fait faire plus tres bien comme cette cet afin
devenir souhaite veux voudrais travailler etre metier carriere objectif objectifs
the of and to in for on with by an or as is are be from at this that your you
examen exam certification certified certifie microsoft describe decrire identifier identify
""".split()))


def normalize(text):
    """Lowercase, strip accents, keep letters/digits/+/#."""
    if not text:
        return ""
    text = unicodedata.normalize("NFKD", str(text))
    text = "".join(ch for ch in text if not unicodedata.combining(ch))
    text = text.lower()
    text = re.sub(r"[^a-z0-9+#\- ]+", " ", text)
    return re.sub(r"\s+", " ", text).strip()


@dataclass
class CertificationData:
    id: int
    code: str
    nom: str
    fournisseur: str
    domaine: str
    domaine_label: str
    sous_domaine: str
    niveau: str | None
    niveau_estime: str | None
    source_url: str | None
    competences: list = field(default_factory=list)
    document: str = ""
    # Certification text WITHOUT the internal thesaurus (used for explanations).
    own_text: str = ""


@dataclass
class StudentData:
    id: int
    niveau_etude: str | None
    filiere: str | None
    centres_interet: list
    objectifs: str
    competences: list
    favoris: list
    parcours: list  # certification ids (any status)
    missing: list = field(default_factory=list)

    @property
    def document(self):
        parts = []
        for code in self.centres_interet:
            parts.append(DOMAIN_THESAURUS.get(code, ""))
            parts.append(code.replace("_", " "))
        if self.filiere:
            parts.append(FILIERE_THESAURUS.get(self.filiere, ""))
        parts.append(self.objectifs or "")
        parts.extend(self.competences)
        return normalize(" ".join(parts))

    @property
    def objectives_document(self):
        return normalize(self.objectifs or "")


def estimate_level(cert_name, code, official_level):
    if official_level:
        return official_level
    haystack = normalize(f"{cert_name} {code}")
    for level, pattern in LEVEL_KEYWORDS:
        if re.search(pattern, haystack):
            return level
    return None


def certification_document(cert, modules=(), thesaurus=True):
    lines = lambda value: " ".join((value or "").splitlines())  # noqa: E731
    parts = [
        cert.nom, cert.nom, cert.code, cert.code_examen or "", cert.fournisseur,
        cert.get_domaine_display(), DOMAIN_THESAURUS.get(cert.domaine, "") if thesaurus else "",
        cert.sous_domaine or "", cert.description or "", lines(cert.objectifs),
        lines(cert.competences), lines(cert.competences), lines(cert.debouches),
        lines(cert.technologies), cert.public_cible or "",
    ]
    for module in modules:
        parts.append(module.titre)
        for chapter in module.chapitres.all():
            parts.append(chapter.titre)
    return normalize(" ".join(parts))


def prepare_certifications(queryset):
    data = []
    for cert in queryset.prefetch_related("modules__chapitres"):
        data.append(
            CertificationData(
                id=cert.id,
                code=cert.code,
                nom=cert.nom,
                fournisseur=cert.fournisseur,
                domaine=cert.domaine,
                domaine_label=cert.get_domaine_display(),
                sous_domaine=cert.sous_domaine or "",
                niveau=cert.niveau,
                niveau_estime=estimate_level(cert.nom, cert.code, cert.niveau),
                source_url=cert.source_url,
                competences=[c.strip() for c in (cert.competences or "").splitlines() if c.strip()],
                document=certification_document(cert, cert.modules.all()),
                own_text=certification_document(cert, cert.modules.all(), thesaurus=False),
            )
        )
    return data


REQUIRED_PROFILE_FIELDS = {
    "niveau_etude": "Niveau d'étude",
    "filiere": "Filière",
    "centres_interet": "Centres d'intérêt",
    "objectifs_carriere": "Objectifs de carrière",
}


def prepare_student(user):
    missing = []
    if not user.niveau_etude:
        missing.append("niveau_etude")
    if not user.filiere:
        missing.append("filiere")
    if not user.get_centres_interet():
        missing.append("centres_interet")
    if not (user.objectifs_carriere or "").strip():
        missing.append("objectifs_carriere")
    return StudentData(
        id=user.id,
        niveau_etude=user.niveau_etude,
        filiere=user.filiere,
        centres_interet=user.get_centres_interet(),
        objectifs=user.objectifs_carriere or "",
        competences=user.get_competences(),
        favoris=list(user.favoris.values_list("certification_id", flat=True)),
        parcours=list(user.parcours.values_list("certification_id", flat=True)),
        missing=missing,
    )


def domain_affinity(a, b):
    if a == b:
        return 1.0
    return DOMAIN_AFFINITY.get((a, b)) or DOMAIN_AFFINITY.get((b, a)) or 0.0
