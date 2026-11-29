"""Messages d'accompagnement générés par IA (le calendrier reste algorithmique)."""

from __future__ import annotations

import logging

logger = logging.getLogger(__name__)


def _fallback_message(motif: str, plan) -> str:
    mapping = {
        "generation": (
            f"Votre planning de révision est prêt. Fin estimée : {plan.date_fin_estimee}. "
            "Suivez les séances jour par jour et cochez les tâches terminées."
        ),
        "progression": (
            "Bravo pour la progression. Le reste du planning a été ajusté "
            "à partir d'aujourd'hui."
        ),
        "disponibilites": (
            "Vos disponibilités ont changé : le calendrier restant a été recalculé."
        ),
        "taches_en_retard": (
            "Des tâches étaient en retard. Elles ont été reportées sur les prochains créneaux."
        ),
        "replanification": (
            "Le planning a été mis à jour. Les tâches terminées sont conservées."
        ),
    }
    return mapping.get(motif, mapping["replanification"])


def generate_planning_message(
    plan, *, motif: str = "generation", warnings=None, nb_taches=None, provenance=None
) -> str:
    from ai_engine.llm import LLMError, LLMNotConfigured, chat_text, is_configured

    if not is_configured():
        return _fallback_message(motif, plan)

    cert_name = ""
    try:
        cert_name = plan.parcours_certification.certification.nom
    except Exception:
        pass
    warnings = warnings or getattr(plan, "avertissements", None) or []
    params = getattr(plan, "parametres", None) or {}
    provenance = provenance or params.get("provenance") or ""

    system = (
        "Tu es un coach de révision bienveillant et concis pour des étudiants "
        "en école d'ingénieurs (TEK-UP). Réponds en français, 2 à 4 phrases maximum, "
        "sans markdown, sans listes à puces."
    )
    user = (
        f"Certification : « {cert_name} ».\n"
        f"Motif : {motif}.\n"
        f"Début : {plan.date_debut}. Fin estimée : {plan.date_fin_estimee}.\n"
        f"Volume : {plan.volume_total_minutes} min. Tâches : {nb_taches}.\n"
        f"Provenance : {provenance}.\n"
        f"Avertissements : {warnings}.\n"
        "Rédige le message d'accompagnement affiché avec le planning."
    )
    try:
        return chat_text(system, user, temperature=0.5, max_tokens=350)
    except (LLMNotConfigured, LLMError) as exc:
        logger.info("Message IA indisponible (%s)", exc)
        return _fallback_message(motif, plan)
