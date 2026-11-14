"""Extraction contrôlée des modules / poids depuis un guide d'examen officiel (LLM actif)."""

from __future__ import annotations

import logging
import re
from dataclasses import dataclass, field
from decimal import Decimal
from urllib.parse import urlparse

from django.db import transaction
from django.utils import timezone

logger = logging.getLogger(__name__)

ALLOWED_DOMAINS = {
    "docs.aws.amazon.com", "aws.amazon.com",
    "learn.microsoft.com", "docs.microsoft.com",
    "pythoninstitute.org", "www.pythoninstitute.org",
    "www.comptia.org", "comptia.org",
    "www.isc2.org", "isc2.org",
    "www.cisco.com", "learningnetwork.cisco.com",
    "www.redhat.com", "www.oracle.com", "education.oracle.com",
    "www.hashicorp.com", "learn.hashicorp.com",
    "cloud.google.com", "www.cloudskillsboost.google",
    "www.salesforce.com", "trailhead.salesforce.com",
    "www.pmi.org", "www.axelos.com", "www.peoplecert.org",
    "tek-up.de", "www.tek-up.de",
}

HEURES_PAR_NIVEAU = {
    "debutant": 20, "débutant": 20,
    "intermediaire": 40, "intermédiaire": 40,
    "avance": 80, "avancé": 80, "expert": 120,
}

SYSTEM_EXTRACT = (
    "Tu es un extracteur strict de guides d'examen officiels. "
    "Tu n'inventes jamais de domaine, de pourcentage ou de sous-sujet. "
    "Tu réponds uniquement en JSON valide."
)

PROMPT_EXTRACTION = """Voici le texte du guide d'examen officiel d'une certification.

Extrais les domaines de l'examen avec leur pourcentage et leurs sous-sujets.
Réponds uniquement en JSON :
{
  "version": "...",
  "modules": [
    {
      "titre": "...",
      "poids": 24,
      "chapitres": ["..."]
    }
  ]
}
Règles :
- N'invente rien. Si un pourcentage n'est pas écrit, mets null.
- Les titres doivent provenir du texte fourni.
- Entre 2 et 12 modules.
- Chaque module a au moins un chapitre (sous-sujet / skill / objective).
"""


@dataclass
class ExtractedChapter:
    titre: str


@dataclass
class ExtractedModule:
    titre: str
    poids: float | None
    chapitres: list = field(default_factory=list)


@dataclass
class ExtractedPlan:
    version: str | None
    modules: list
    source_url: str | None = None
    confiance: str = "estimee"
    raw_text_sample: str = ""


class PlanExtractionError(Exception):
    def __init__(self, message: str, code: str = "extraction_failed"):
        super().__init__(message)
        self.message = message
        self.code = code


def is_allowed_url(url: str | None) -> bool:
    if not url:
        return False
    try:
        host = (urlparse(url).hostname or "").lower().removeprefix("www.")
        return any(host == d or host.endswith("." + d) for d in ALLOWED_DOMAINS)
    except Exception:
        return False


def validate_plan(data: dict, source_text: str = "") -> ExtractedPlan:
    if not isinstance(data, dict):
        raise PlanExtractionError("Réponse IA non-JSON objet.", "format_invalide")
    modules_raw = data.get("modules") or []
    if not (2 <= len(modules_raw) <= 12):
        raise PlanExtractionError(
            f"Nombre de modules hors plage (2–12) : {len(modules_raw)}.",
            "nb_modules_invalide",
        )
    modules = []
    weights = []
    source_lower = (source_text or "").lower()
    for m in modules_raw:
        titre = (m.get("titre") or "").strip()
        if not titre:
            raise PlanExtractionError("Module sans titre.", "titre_manquant")
        if source_text:
            words = [w for w in re.split(r"\W+", titre.lower()) if len(w) > 3]
            if words and sum(1 for w in words if w in source_lower) / len(words) < 0.5:
                raise PlanExtractionError(
                    f"Titre non retrouvé dans le texte source : « {titre} ».",
                    "titre_absent_source",
                )
        poids = m.get("poids")
        if poids is not None:
            try:
                poids = float(poids)
            except (TypeError, ValueError):
                poids = None
        if poids is not None and not (0 < poids <= 100):
            raise PlanExtractionError(f"Poids hors plage pour « {titre} ».", "poids_invalide")
        chapitres = []
        for c in m.get("chapitres") or []:
            ct = (c if isinstance(c, str) else (c.get("titre") or "")).strip()
            if ct:
                chapitres.append(ExtractedChapter(titre=ct))
        if not chapitres:
            chapitres = [ExtractedChapter(titre=titre)]
        modules.append(ExtractedModule(titre=titre, poids=poids, chapitres=chapitres))
        if poids is not None:
            weights.append(poids)
    if weights:
        total = sum(weights)
        if abs(total - 100) > 1.5:
            raise PlanExtractionError(
                f"Somme des poids = {total:.1f} (attendu ≈ 100).", "somme_poids"
            )
        if 0.01 < abs(total - 100) <= 1.5:
            for mod in modules:
                if mod.poids is not None:
                    mod.poids = round(mod.poids * 100 / total, 2)
    version = (data.get("version") or "").strip() or None
    return ExtractedPlan(
        version=version, modules=modules, confiance="officielle",
        raw_text_sample=source_text[:500] if source_text else "",
    )


def plan_from_competences(certification) -> ExtractedPlan:
    lines = [
        ln.strip()
        for ln in (certification.competences or "").splitlines()
        if ln.strip() and len(ln.strip()) > 3
    ]
    if not lines:
        return ExtractedPlan(
            version=None,
            modules=[ExtractedModule(
                titre="Préparation globale", poids=100.0,
                chapitres=[ExtractedChapter(titre="Étudier le contenu de la certification")],
            )],
            confiance="estimee",
        )
    n = len(lines)
    if n <= 6:
        modules = [
            ExtractedModule(titre=line[:120], poids=round(100.0 / n, 2),
                            chapitres=[ExtractedChapter(titre=line[:200])])
            for line in lines
        ]
    else:
        size = max(1, (n + 4) // 5)
        modules = []
        for i in range(0, n, size):
            chunk = lines[i:i + size]
            titre = chunk[0][:80] + ("…" if len(chunk) > 1 else "")
            modules.append(ExtractedModule(
                titre=titre, poids=None,
                chapitres=[ExtractedChapter(titre=c[:200]) for c in chunk],
            ))
        equal = round(100.0 / len(modules), 2)
        for m in modules:
            m.poids = equal
    return ExtractedPlan(version=None, modules=modules, confiance="estimee")


def call_llm_extract(text: str) -> dict:
    from ai_engine.llm import LLMError, LLMNotConfigured, chat_json
    clipped = text[:14000] if len(text) > 14000 else text
    try:
        return chat_json(
            SYSTEM_EXTRACT,
            PROMPT_EXTRACTION + "\n\n--- TEXTE DU GUIDE ---\n\n" + clipped,
            temperature=0.05, max_tokens=4000,
        )
    except LLMNotConfigured:
        raise PlanExtractionError(
            "OPENAI_API_KEY absente : extraction IA désactivée.", "llm_non_configure"
        )
    except LLMError as exc:
        raise PlanExtractionError(str(exc), "llm_error") from exc


def extract_from_text(text: str, source_url: str | None = None) -> ExtractedPlan:
    if not text or len(text.strip()) < 80:
        raise PlanExtractionError("Texte du guide trop court.", "texte_insuffisant")
    data = call_llm_extract(text)
    plan = validate_plan(data, source_text=text)
    plan.source_url = source_url
    return plan


def fetch_guide_text(url: str) -> str:
    import urllib.request
    if not is_allowed_url(url):
        raise PlanExtractionError(f"Domaine non autorisé : {url}", "domaine_interdit")
    req = urllib.request.Request(
        url,
        headers={"User-Agent": "CertfUp-PlanExtractor/1.0 (academic)"},
    )
    with urllib.request.urlopen(req, timeout=25) as resp:
        raw = resp.read()
        ctype = resp.headers.get("Content-Type", "")
    if "pdf" in ctype.lower() or url.lower().endswith(".pdf"):
        raise PlanExtractionError("PDF non supporté ici (utilisez une page HTML).", "pdf_non_supporte")
    try:
        text = raw.decode("utf-8", errors="replace")
    except Exception:
        text = raw.decode("latin-1", errors="replace")
    text = re.sub(r"(?is)<script.*?>.*?</script>", " ", text)
    text = re.sub(r"(?is)<style.*?>.*?</style>", " ", text)
    text = re.sub(r"(?s)<[^>]+>", " ", text)
    return re.sub(r"\s+", " ", text).strip()


@transaction.atomic
def apply_plan_to_certification(certification, plan: ExtractedPlan) -> dict:
    from .models import Chapitre, ModuleFormation
    now = timezone.now()
    source_label = "officiel" if plan.confiance == "officielle" else "extraction"
    wanted_titles = []
    created_m = created_c = 0
    for index, mod in enumerate(plan.modules, start=1):
        wanted_titles.append(mod.titre)
        module, was_created = ModuleFormation.objects.get_or_create(
            certification=certification, titre=mod.titre,
            defaults={"ordre": index, "source": source_label},
        )
        created_m += int(was_created)
        module.ordre = index
        module.source = source_label
        module.source_url = (
            plan.source_url
            or getattr(certification, "guide_officiel_url", None)
            or certification.source_url
        )
        if hasattr(module, "niveau_confiance"):
            module.niveau_confiance = plan.confiance
        if hasattr(module, "version_guide"):
            module.version_guide = plan.version
        if hasattr(module, "date_recuperation"):
            module.date_recuperation = now
        if mod.poids is not None:
            if hasattr(module, "poids_pourcent"):
                module.poids_pourcent = Decimal(str(round(mod.poids, 2)))
            module.poids_examen = f"{mod.poids:.0f} %"
        module.description = (
            f"Domaine extrait du guide officiel (confiance {plan.confiance})."
            if plan.confiance == "officielle"
            else "Module estimé à partir des compétences de la fiche."
        )
        module.save()
        chapter_titles = []
        for c_index, ch in enumerate(mod.chapitres, start=1):
            chapter_titles.append(ch.titre)
            chapter, c_created = Chapitre.objects.get_or_create(
                module=module, titre=ch.titre, defaults={"ordre": c_index},
            )
            created_c += int(c_created)
            chapter.ordre = c_index
            chapter.save()
        module.chapitres.exclude(titre__in=chapter_titles).delete()
    ModuleFormation.objects.filter(
        certification=certification, source__in=("officiel", "extraction"),
    ).exclude(titre__in=wanted_titles).delete()
    return {
        "modules_crees": created_m, "chapitres_crees": created_c,
        "confiance": plan.confiance, "version_guide": plan.version,
        "nb_modules": len(plan.modules),
    }


def ensure_plan_for_certification(certification, force: bool = False) -> dict:
    from .models import ModuleFormation
    existing = ModuleFormation.objects.filter(
        certification=certification, source__in=("officiel", "extraction"),
    ).count()
    if existing >= 2 and not force:
        return {"status": "deja_present", "nb_modules": existing}
    url = getattr(certification, "guide_officiel_url", None) or certification.source_url
    plan = None
    errors = []
    if url and is_allowed_url(url):
        try:
            text = fetch_guide_text(url)
            plan = extract_from_text(text, source_url=url)
        except PlanExtractionError as exc:
            errors.append(f"{exc.code}: {exc.message}")
            logger.info("Extraction %s : %s", certification.code, exc.message)
        except Exception as exc:
            errors.append(str(exc))
            logger.exception("fetch/extract %s", certification.code)
    if plan is None:
        plan = plan_from_competences(certification)
        errors.append("fallback_competences")
    report = apply_plan_to_certification(certification, plan)
    report["status"] = "ok"
    report["errors"] = errors
    report["source_url"] = plan.source_url
    return report


def default_heures_preparation(certification) -> int:
    if certification.duree_preparation_heures:
        return certification.duree_preparation_heures
    niveau = (certification.niveau or "").lower().strip()
    return HEURES_PAR_NIVEAU.get(niveau, 40)
