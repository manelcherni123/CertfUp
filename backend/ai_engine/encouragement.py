"""Génération de messages d'encouragement personnalisés (US26).

Réutilise le client LLM existant (``ai_engine.llm``) et fournit un fallback
déterministe par scénario lorsque l'IA n'est pas configurée ou indisponible.
Seules des données de progression non sensibles sont transmises au modèle.
"""

from __future__ import annotations

import logging

logger = logging.getLogger(__name__)

SYSTEM_PROMPT = (
    "Tu es un coach de motivation bienveillant pour des étudiants en école "
    "d'ingénieurs qui préparent des certifications TEK-UP. "
    "Réponds en français, en 2 ou 3 phrases chaleureuses, naturelles et "
    "encourageantes, sans markdown, sans listes, sans tutoiement forcé "
    "(tutoie l'étudiant). Ne mentionne jamais de nom, d'email ni de donnée "
    "personnelle. Appuie-toi uniquement sur les chiffres de progression fournis. "
    "Si la progression est faible ou l'activité ancienne, reste positif et "
    "propose une petite action concrète."
)


def construire_contexte(stats: dict) -> dict:
    """Extrait uniquement les indicateurs de progression_utiles pour le LLM."""
    certs = stats["certifications"]
    exams = stats["examens"]
    return {
        "certifications_total": certs["total"],
        "certifications_obtenues": certs["obtenues"],
        "certifications_en_cours": certs["en_cours"],
        "certifications_restantes": certs["restantes"],
        "pourcentage_completion": certs["pourcentage_completion"],
        "derniere_certification_obtenue": stats["derniere_obtention"],
        "examens_termines": exams["tentatives_terminees"],
        "moyenne_examens": exams["moyenne_pourcentage"],
        "meilleur_examen": exams["meilleur_pourcentage"],
        "examens_reussis": exams["reussites"],
        "dernier_examen": stats["dernier_examen"],
        "taches_terminees": stats["revision"]["taches_terminees"],
        "taches_en_retard": stats["revision"]["taches_en_retard"],
        "jours_depuis_derniere_activite": stats["jours_depuis_activite"],
    }


def _scenario(stats: dict) -> str:
    certs = stats["certifications"]
    exams = stats["examens"]
    last_exam = stats["dernier_examen"] or {}
    if certs["total"] == 0:
        return "premier_pas"
    if last_exam.get("pourcentage") is not None and float(last_exam["pourcentage"]) >= 70:
        return "bon_examen"
    if certs["obtenues"] > 0 and stats["derniere_obtention"]:
        return "certification_obtenue"
    if certs["pourcentage_completion"] >= 50 or certs["obtenues"] >= 2:
        return "bonne_progression"
    if (stats["jours_depuis_activite"] is not None and stats["jours_depuis_activite"] >= 14) or (
        stats["revision"]["taches_en_retard"] > 0
    ):
        return "difficulte"
    return "en_cours"


TITRES = {
    "premier_pas": "Votre aventure commence ici",
    "bon_examen": "Bravo pour ce résultat !",
    "certification_obtenue": "Félicitations pour votre réussite !",
    "bonne_progression": "Vous avancez à grands pas",
    "difficulte": "Un pas à la fois, vous y arriverez",
    "en_cours": "Continuez sur votre lancée",
}


def titre_pour_progression(stats: dict) -> str:
    return TITRES[_scenario(stats)]


def message_fallback(stats: dict, variation: int = 0) -> str:
    """Motivations de secours adaptées à la situation réelle de l'étudiant."""
    certs = stats["certifications"]
    exams = stats["examens"]
    obtenues = certs["obtenues"]
    en_cours = certs["en_cours"]
    pct = certs["pourcentage_completion"]
    scenario = _scenario(stats)
    last = stats["dernier_examen"] or {}
    last_pct = last.get("pourcentage")

    if scenario == "premier_pas":
        options = [
            "Chaque grande aventure commence par un premier pas. Choisissez votre première certification dans le catalogue et commencez à bâtir votre avenir dès aujourd'hui !",
            "Le plus difficile est souvent de se lancer : explorez les certifications qui vous correspondent et faites votre premier pas vers la réussite.",
        ]
    elif scenario == "bon_examen":
        been = f" avec {last_pct} %" if last_pct is not None else ""
        options = [
            f"Fantastique résultat{been} à votre dernier examen blanc ! Votre travail paie, continuez à vous challenger et visez encore plus haut.",
            f"Très beau score{been} ! La régularité porte ses fruits : gardez ce rythme et préparez sereinement la suite de votre parcours.",
        ]
    elif scenario == "certification_obtenue":
        options = [
            f"Félicitations pour votre {obtenues}e certification obtenue ! Vous avez franchi une étape importante de votre parcours, et le meilleur reste à venir.",
            f"Bravo : {obtenues} certification(s) déjà validée(s) ! Chaque réussite renforce vos compétences, continuez sur cette dynamique.",
        ]
    elif scenario == "bonne_progression":
        options = [
            f"Excellent travail : {obtenues} certification(s) obtenue(s) sur {certs['total']} ({pct} % de complétion) ! Continuez à développer vos compétences, vous êtes sur la bonne voie.",
            f"Votre progression est remarquable ({pct} %). Gardez ce cap, chaque certification franchie vous rapproche de vos objectifs.",
        ]
    elif scenario == "difficulte":
        options = [
            "Ne lâchez rien ! La progression prend du temps et chaque petit effort compte. Concentrez-vous sur un seul objectif à la fois : vous y arriverez.",
            "Un passage plus calme ne remet pas en cause vos progrès. Reprenez une séance légère aujourd'hui, un pas à la fois suffit pour avancer.",
        ]
    else:
        options = [
            f"Vous avez déjà {en_cours} certification(s) en cours et {exams['tentatives_terminees']} examen(s) blanc(s) terminé(s). Chaque séance vous rapproche de votre objectif, gardez le rythme !",
            "Votre parcours est bien engagé : avancez à votre rythme, une séance après l'autre, et laissez vos progrès parler d'eux-mêmes.",
        ]
    return options[variation % len(options)]


def generer_message(stats: dict, variation: int = 0) -> tuple[str, str, str]:
    """Retourne (titre, message, source) en privilégiant le LLM existant."""
    titre = titre_pour_progression(stats)
    fallback = message_fallback(stats, variation)

    from ai_engine.llm import LLMError, LLMNotConfigured, chat_text, is_configured

    if not is_configured():
        return titre, fallback, "fallback"

    contexte = construire_contexte(stats)
    import json

    user = (
        "Voici la progression actuelle de l'étudiant (données anonymes) :\n"
        f"{json.dumps(contexte, ensure_ascii=False)}\n"
        f"Style souhaité : {titre}.\n"
        "Écris un message d'encouragement personnalisé et positif, "
        "différent d'un message générique, adapté à cette situation précise."
    )
    try:
        message = (chat_text(SYSTEM_PROMPT, user, temperature=0.75 + (variation % 3) * 0.05,
                             max_tokens=260) or "").strip()
        if not message:
            return titre, fallback, "fallback"
        message = message.strip('"').strip()
        message = message.replace("**", "").replace("##", "").strip()
        if len(message) > 600:
            message = message[:597].rstrip() + "..."
        return titre, message, "llm"
    except (LLMNotConfigured, LLMError) as exc:
        logger.info("Encouragement IA indisponible, fallback utilisé : %s", exc)
        return titre, fallback, "fallback"
    except Exception as exc:
        logger.warning("Encouragement IA échoué, fallback utilisé : %s", exc)
        return titre, fallback, "fallback"
