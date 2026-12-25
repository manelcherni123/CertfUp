"""Moteur de recommandation de certifications (US08) — basé sur le contenu.

Méthode (explicable et testable, sans apprentissage supervisé faute de données
étiquetées) :

1. Vectorisation TF-IDF (scikit-learn) des documents « certification »
   (intitulé, fournisseur, domaine, sous-domaine, description, compétences,
   débouchés, programme) et du document « profil étudiant » (centres d'intérêt
   enrichis par un thésaurus, filière, objectifs, compétences).
2. Similarité cosinus entre le profil et chaque certification.
3. Score final = somme pondérée de sept composantes comprises entre 0 et 1 :

   ========================  =====  ============================================
   Composante                Poids  Calcul
   ========================  =====  ============================================
   similarite_profil         0.30   cosinus(profil, certif) / max des cosinus
   centres_interet           0.20   1 si domaine choisi, affinité sinon
   objectifs_carriere        0.15   cosinus(objectifs, certif) / max
   compatibilite_niveau      0.10   table niveau d'étude × niveau certification
   filiere                   0.10   affinité filière × domaine
   favoris                   0.10   1 si favori, sinon cosinus max aux favoris
   historique                0.05   cosinus max aux certifications du parcours
   ========================  =====  ============================================

4. Exclusions : certification déjà présente dans le parcours (commencée,
   obtenue ou abandonnée), inactive ou retirée par l'éditeur ; doublons de
   lien officiel (garde la meilleure). Seuil minimal de pertinence : 0.30, et
   au moins un signal de contenu (domaine d'intérêt ou similarité textuelle).

Le score affiché est ce score réel (×100). Rien n'est inventé : si aucune
certification ne dépasse le seuil, la liste est vide.
"""

from dataclasses import dataclass

import re

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from .data_preparation import (
    FILIERE_DOMAINS,
    LEVEL_COMPATIBILITY,
    STOP_WORDS,
    STUDY_LEVEL_INDEX,
    CertificationData,
    StudentData,
    domain_affinity,
    normalize,
)

MODEL_VERSION = "contenu-tfidf-1.0"

WEIGHTS = {
    "similarite_profil": 0.30,
    "centres_interet": 0.20,
    "objectifs_carriere": 0.15,
    "compatibilite_niveau": 0.10,
    "filiere": 0.10,
    "favoris": 0.10,
    "historique": 0.05,
}
MIN_SCORE = 0.30
MAX_RESULTS = 12

LEVEL_LABELS = {"debutant": "débutant", "intermediaire": "intermédiaire", "avance": "avancé"}
STUDY_LABELS = {"cp1": "CP1", "cp2": "CP2", "ing1": "Ingénieur 1", "ing2": "Ingénieur 2",
                "ing3": "Ingénieur 3"}


@dataclass
class RecommendationResult:
    certification_id: int
    score: float
    composantes: dict
    explication: str
    raisons: list
    mots_cles: list
    competences_correspondantes: list
    niveau_utilise: str | None
    niveau_estime: bool


def _vectorizer():
    return TfidfVectorizer(
        stop_words=STOP_WORDS,
        ngram_range=(1, 2),
        sublinear_tf=True,
        min_df=1,
        token_pattern=r"(?u)\b[a-z0-9][a-z0-9+#\-]+\b",
    )


def _safe_max_normalize(values):
    peak = float(values.max()) if values.size else 0.0
    if peak <= 0:
        return np.zeros_like(values)
    return values / peak


def recommend(student: StudentData, certifications: list[CertificationData],
              limit=MAX_RESULTS):
    """Returns an ordered list of RecommendationResult (best first)."""
    excluded = set(student.parcours)
    candidates = [c for c in certifications if c.id not in excluded]
    if not candidates or (not student.centres_interet and not student.objectifs.strip()
                          and not student.competences):
        return []

    corpus = [c.document for c in certifications]
    vectorizer = _vectorizer()
    matrix = vectorizer.fit_transform(corpus + [student.document, student.objectives_document])
    cert_matrix = matrix[: len(certifications)]
    profile_vec = matrix[len(certifications)]
    objectives_vec = matrix[len(certifications) + 1]
    features = np.array(vectorizer.get_feature_names_out())
    index_of = {c.id: i for i, c in enumerate(certifications)}

    profile_sim = cosine_similarity(profile_vec, cert_matrix).ravel()
    objectives_sim = (
        cosine_similarity(objectives_vec, cert_matrix).ravel()
        if objectives_vec.nnz else np.zeros(len(certifications))
    )
    cand_idx = np.array([index_of[c.id] for c in candidates])
    profile_norm = np.zeros(len(certifications))
    profile_norm[cand_idx] = _safe_max_normalize(profile_sim[cand_idx])
    objectives_norm = np.zeros(len(certifications))
    objectives_norm[cand_idx] = _safe_max_normalize(objectives_sim[cand_idx])

    cert_cert = cosine_similarity(cert_matrix)
    own_words = _own_words(student)
    fav_idx = [index_of[i] for i in student.favoris if i in index_of]
    hist_idx = [index_of[i] for i in student.parcours if i in index_of]
    study_index = STUDY_LEVEL_INDEX.get(student.niveau_etude or "")
    filiere_map = FILIERE_DOMAINS.get(student.filiere or "", {})

    results = []
    for cert in candidates:
        i = index_of[cert.id]
        comps = {}
        comps["similarite_profil"] = float(profile_norm[i])
        comps["objectifs_carriere"] = float(objectives_norm[i])
        comps["centres_interet"] = max(
            [domain_affinity(cert.domaine, code) for code in student.centres_interet] or [0.0]
        )
        level = cert.niveau or cert.niveau_estime
        if study_index is None or not level:
            comps["compatibilite_niveau"] = 0.5
        else:
            comps["compatibilite_niveau"] = LEVEL_COMPATIBILITY[study_index][level]
        comps["filiere"] = float(filiere_map.get(cert.domaine, 0.0))
        if cert.id in student.favoris:
            comps["favoris"] = 1.0
        elif fav_idx:
            comps["favoris"] = float(max(cert_cert[i, j] for j in fav_idx))
        else:
            comps["favoris"] = 0.0
        comps["historique"] = float(max(cert_cert[i, j] for j in hist_idx)) if hist_idx else 0.0

        score = sum(WEIGHTS[key] * value for key, value in comps.items())
        has_signal = comps["centres_interet"] > 0 or profile_sim[i] > 0.05
        if score < MIN_SCORE or not has_signal:
            continue

        shared = profile_vec.multiply(cert_matrix[i])
        if objectives_vec.nnz:
            shared = shared + objectives_vec.multiply(cert_matrix[i])
        shared = shared.toarray().ravel()
        ranked = [features[k] for k in np.argsort(shared)[::-1][:40] if shared[k] > 0]
        cert_tokens = set(cert.own_text.split())
        keywords = _display_keywords(
            [t for t in ranked if all(tok in cert_tokens for tok in t.split())], own_words)
        matched_skills = _matched_skills(cert, student, keywords)
        raisons = _reasons(cert, student, comps, level, keywords)
        results.append(
            RecommendationResult(
                certification_id=cert.id,
                score=round(score, 4),
                composantes={k: round(v, 4) for k, v in comps.items()},
                explication=" ".join(r["texte"] for r in raisons[:3]),
                raisons=raisons,
                mots_cles=keywords,
                competences_correspondantes=matched_skills,
                niveau_utilise=level,
                niveau_estime=not cert.niveau and bool(level),
            )
        )

    results.sort(key=lambda r: (-r.score, r.certification_id))
    by_id = {c.id: c for c in certifications}
    seen_links, unique = set(), []
    for result in results:
        link = by_id[result.certification_id].source_url
        if link and link in seen_links:
            continue
        if link:
            seen_links.add(link)
        unique.append(result)
    return unique[:limit]


def _own_words(student):
    """Words the student actually wrote (objectives, skills), normalized -> original."""
    words = {}
    for raw in re.findall(r"[\w+#\-]+", " ".join([student.objectifs] + student.competences)):
        key = normalize(raw)
        if len(key) > 2 and key not in STOP_WORDS:
            words.setdefault(key, raw.lower() if not raw.isupper() else raw)
    return words


def _display_keywords(terms, own_words):
    """Keeps only shared terms written by the student (never the internal
    thesaurus), shown with the student's own spelling."""
    kept = []
    for term in terms:
        tokens = term.split()
        if not all(token in own_words for token in tokens):
            continue
        label = " ".join(own_words[token] for token in tokens)
        if any(label in other or other in label for other in kept):
            continue
        kept.append(label)
        if len(kept) == 5:
            break
    return kept


def _matched_skills(cert, student, keywords):
    student_terms = set(normalize(" ".join(student.competences + [student.objectifs])).split())
    student_terms -= set(STOP_WORDS)
    matched = []
    for skill in cert.competences:
        tokens = set(normalize(skill).split())
        if tokens & student_terms:
            matched.append(skill)
    return matched[:4]


def _reasons(cert, student, comps, level, keywords):
    reasons = []
    if comps["centres_interet"] >= 1:
        reasons.append({"type": "centres_interet", "poids": WEIGHTS["centres_interet"],
                        "texte": f"Le domaine « {cert.domaine_label} » fait partie de vos centres d'intérêt."})
    elif comps["centres_interet"] > 0:
        reasons.append({"type": "centres_interet", "poids": WEIGHTS["centres_interet"],
                        "texte": f"Le domaine « {cert.domaine_label} » est proche de vos centres d'intérêt."})
    if comps["objectifs_carriere"] >= 0.5:
        reasons.append({"type": "objectifs_carriere", "poids": WEIGHTS["objectifs_carriere"],
                        "texte": "Son contenu correspond à vos objectifs de carrière."})
    if comps["similarite_profil"] >= 0.5:
        if keywords:
            text = "Mots de votre profil retrouvés dans la fiche : " + ", ".join(keywords[:4]) + "."
        else:
            text = "Son contenu est proche de votre profil (domaine, filière et centres d'intérêt)."
        reasons.append({"type": "similarite_profil", "poids": WEIGHTS["similarite_profil"],
                        "texte": text})
    if comps["favoris"] >= 1:
        reasons.append({"type": "favoris", "poids": WEIGHTS["favoris"],
                        "texte": "Elle figure dans vos favoris et correspond à votre profil."})
    elif comps["favoris"] >= 0.3:
        reasons.append({"type": "favoris", "poids": WEIGHTS["favoris"],
                        "texte": "Elle est proche de certifications que vous avez mises en favori."})
    if comps["filiere"] >= 0.7:
        reasons.append({"type": "filiere", "poids": WEIGHTS["filiere"],
                        "texte": "Elle est cohérente avec votre filière."})
    if level and comps["compatibilite_niveau"] >= 0.8 and student.niveau_etude in STUDY_LABELS:
        suffix = " (niveau estimé d'après l'intitulé)" if not cert.niveau else ""
        reasons.append({"type": "compatibilite_niveau", "poids": WEIGHTS["compatibilite_niveau"],
                        "texte": f"Niveau {LEVEL_LABELS[level]} adapté à votre niveau "
                                 f"{STUDY_LABELS[student.niveau_etude]}{suffix}."})
    if comps["historique"] >= 0.3:
        reasons.append({"type": "historique", "poids": WEIGHTS["historique"],
                        "texte": "Elle prolonge une certification de votre parcours."})
    reasons.sort(key=lambda r: -r["poids"])
    if not reasons:
        reasons.append({"type": "similarite_profil", "poids": WEIGHTS["similarite_profil"],
                        "texte": "Son contenu présente des similarités avec votre profil."})
    return reasons
