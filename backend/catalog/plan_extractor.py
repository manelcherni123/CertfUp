"""Extraction contrôlée des modules / poids depuis un guide d'examen officiel.

Ordre de priorité :
1. Guide officiel (URL) + extraction LLM structurée → confiance « officielle »
2. Compétences de la fiche certification → confiance « estimee »
3. Plan minimal unique → confiance « estimee »

Les contrôles de qualité (somme des poids, titres présents dans le texte,
nombre de modules) bloquent une invention de l'IA. Le calendrier reste
calculé par le moteur déterministe (ai_engine.planner), jamais par le LLM.
"""

from __future__ import annotations

import html as html_lib
import ipaddress
import logging
import re
import socket
import urllib.error
import urllib.request
from dataclasses import dataclass, field
from decimal import Decimal
from urllib.parse import urlparse

from django.core.cache import cache
from django.db import transaction
from django.utils import timezone

logger = logging.getLogger(__name__)

# Limites de lecture (protection mémoire) et fréquence des tentatives automatiques.
MAX_HTML_BYTES = 6_000_000
MAX_PDF_BYTES = 20_000_000
MAX_LLM_CHARS = 24_000
AUTO_RETRY_SECONDS = 6 * 3600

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
- Les titres doivent provenir du texte fourni (domaines / task domains / skills).
- Entre 2 et 12 modules.
- Chaque module a au moins un chapitre (sous-sujet / skill / objective).
- Ne préfixe jamais un titre par « Étudier » ou « Réviser ».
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
    methode: str = "llm"  # llm | heuristique | competences


class PlanExtractionError(Exception):
    def __init__(self, message: str, code: str = "extraction_failed"):
        super().__init__(message)
        self.message = message
        self.code = code


def is_allowed_url(url: str | None) -> bool:
    """URL http(s) syntaxiquement valide. L'admin choisit le site officiel : pas de liste blanche."""
    try:
        parsed = urlparse(url or "")
        return parsed.scheme in ("http", "https") and bool(parsed.hostname)
    except Exception:
        return False


def check_public_url(url: str) -> None:
    """Refuse localhost / réseaux privés (protection SSRF) — l'URL vient d'un formulaire."""
    if not is_allowed_url(url):
        raise PlanExtractionError("URL invalide (http ou https requis).", "url_invalide")
    parsed = urlparse(url)
    port = parsed.port or (443 if parsed.scheme == "https" else 80)
    try:
        infos = socket.getaddrinfo(parsed.hostname, port, proto=socket.IPPROTO_TCP)
    except socket.gaierror:
        raise PlanExtractionError(f"Site introuvable : {parsed.hostname}.", "hote_introuvable")
    for info in infos:
        if not ipaddress.ip_address(info[4][0]).is_global:
            raise PlanExtractionError(
                "Adresse non publique refusée (réseau interne).", "domaine_interdit"
            )


def _clean_title(titre: str) -> str:
    t = (titre or "").strip()
    t = re.sub(r"^(étudier|etudier|réviser|reviser)\s*[:\-–—]?\s*", "", t, flags=re.I)
    return t.strip() or "Contenu de la certification"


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
        titre = _clean_title(m.get("titre") or "")
        if not titre:
            raise PlanExtractionError("Module sans titre.", "titre_manquant")
        if source_text:
            words = [w for w in re.split(r"\W+", titre.lower()) if len(w) > 3]
            if words and sum(1 for w in words if w in source_lower) / len(words) < 0.45:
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
            ct = _clean_title(c if isinstance(c, str) else (c.get("titre") or ""))
            if ct:
                chapitres.append(ExtractedChapter(titre=ct[:200]))
        if not chapitres:
            chapitres = [ExtractedChapter(titre=titre)]
        modules.append(ExtractedModule(titre=titre[:200], poids=poids, chapitres=chapitres))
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
    """Fallback : compétences de la fiche, une par chapitre, poids égaux."""
    lines = [
        _clean_title(ln)
        for ln in (certification.competences or "").splitlines()
        if ln.strip() and len(ln.strip()) > 3
    ]
    lines = [ln for ln in lines if ln]
    cert_label = (certification.nom or certification.code or "la certification").strip()

    if not lines:
        # Plan minimal honnête — titres propres, sans double « Étudier »
        return ExtractedPlan(
            version=None,
            modules=[ExtractedModule(
                titre=f"Préparation — {cert_label}"[:200],
                poids=100.0,
                chapitres=[
                    ExtractedChapter(titre=f"Concepts et objectifs de {cert_label}"[:200]),
                    ExtractedChapter(titre=f"Mise en pratique — {cert_label}"[:200]),
                    ExtractedChapter(titre=f"Révision et examen blanc — {cert_label}"[:200]),
                ],
            )],
            confiance="estimee",
        )

    n = len(lines)
    if n <= 8:
        modules = [
            ExtractedModule(
                titre=line[:120],
                poids=round(100.0 / n, 2),
                chapitres=[ExtractedChapter(titre=line[:200])],
            )
            for line in lines
        ]
    else:
        size = max(1, (n + 4) // 5)
        modules = []
        for i in range(0, n, size):
            chunk = lines[i:i + size]
            titre = chunk[0][:80] + ("…" if len(chunk) > 1 else "")
            modules.append(ExtractedModule(
                titre=titre,
                poids=None,
                chapitres=[ExtractedChapter(titre=c[:200]) for c in chunk],
            ))
        equal = round(100.0 / len(modules), 2)
        for m in modules:
            m.poids = equal
    return ExtractedPlan(version=None, modules=modules, confiance="estimee")


_FOCUS_RE = re.compile(
    r"skills measured|exam domains?|content outline|exam objectives|domain 1|"
    r"compétences évaluées|domaines de l'examen",
    re.I,
)


def _focus(text: str) -> str:
    """Garde l'essentiel du guide (à partir de « Skills measured » / « Domain 1 »…)."""
    if len(text) <= MAX_LLM_CHARS:
        return text
    m = _FOCUS_RE.search(text)
    start = max(0, m.start() - 300) if m else 0
    return text[start:start + MAX_LLM_CHARS]


def call_llm_extract(text: str) -> dict:
    from ai_engine.llm import LLMError, LLMNotConfigured, chat_json
    try:
        return chat_json(
            SYSTEM_EXTRACT,
            PROMPT_EXTRACTION + "\n\n--- TEXTE DU GUIDE ---\n\n" + _focus(text),
            temperature=0.05, max_tokens=4000,
        )
    except LLMNotConfigured:
        raise PlanExtractionError(
            "OPENAI_API_KEY absente : extraction IA désactivée.", "llm_non_configure"
        )
    except LLMError as exc:
        raise PlanExtractionError(str(exc), "llm_error") from exc


# --- Extraction sans IA : titres de domaine suivis d'un pourcentage ---------

_PCT = r"(?P<a>\d{1,3}(?:[.,]\d+)?)\s*(?:[–—-]|à|to)?\s*(?P<b>\d{1,3}(?:[.,]\d+)?)?\s*%"
_HEAD_PATTERNS = [
    # Microsoft : « Describe cloud concepts (25–30%) »
    re.compile(rf"^(?P<t>[^()]{{4,160}}?)\s*[(\[]\s*{_PCT}\s*(?:of\s+(?:the\s+)?(?:exam|scored\s+content))?\s*[)\]]\s*:?$", re.I),
    # AWS : « Domain 1: Cloud Concepts 24% of scored content »
    re.compile(rf"^Domain\s*\d+\s*[:.\-–—]?\s*(?P<t>.{{4,160}}?)\s*[:\-–—]?\s*{_PCT}(?:\s*of\s+scored\s+content)?$", re.I),
    # Tableaux : « 1.0 Network Fundamentals 20% »
    re.compile(rf"^(?:\d+(?:\.\d+)*\s*[.)]?\s+)?(?P<t>[A-Za-zÀ-ÿ][^%]{{4,160}}?)\s*[:\-–—]?\s+{_PCT}$", re.I),
]
_NOT_A_DOMAIN = re.compile(
    r"passing|pass mark|score|réussite|discount|réduction|reduction|complete|achèvement", re.I
)
_TASK_RE = re.compile(r"^(?:task statement|objective|skill|objectif)\s*\d+(?:\.\d+)*\s*[:.\-–—]?\s*(.+)$", re.I)
_VERSION_RE = re.compile(
    r"(?:updated|last updated|mis à jour(?: le)?)\s*:?\s*"
    r"([A-Za-zéû]+\.? \d{1,2},? \d{4}|[A-Za-zéû]+\.? \d{4}|\d{1,2}/\d{1,2}/\d{4})", re.I)


def _parse_weight(m) -> float | None:
    try:
        a = float(m.group("a").replace(",", "."))
        b = m.group("b")
        w = (a + float(b.replace(",", "."))) / 2 if b else a
    except (TypeError, ValueError):
        return None
    return w if 0 < w <= 100 else None


def extract_heuristic(text: str) -> ExtractedPlan:
    """Lit les domaines et leur poids directement dans le texte du guide, sans IA."""
    lines = [ln.strip() for ln in text.splitlines()]
    heads, seen = [], set()
    for i, ln in enumerate(lines):
        if not ln or len(ln) > 200 or ln.startswith(("- ", "• ", "* ")):
            continue
        for pat in _HEAD_PATTERNS:
            m = pat.match(ln)
            if not m:
                continue
            titre = _clean_title(m.group("t").strip(" :-–—\u00a0"))
            weight = _parse_weight(m)
            key = titre.lower()
            if weight and len(titre) >= 4 and not _NOT_A_DOMAIN.search(titre) and key not in seen:
                seen.add(key)
                heads.append((i, titre, weight))
            break
    if len(heads) < 2:
        raise PlanExtractionError(
            "Aucun domaine avec pourcentage détecté dans la page.", "heuristique_vide")
    if len(heads) > 12:
        raise PlanExtractionError(f"Trop de domaines détectés ({len(heads)}).", "nb_modules_invalide")
    total = sum(w for _, _, w in heads)
    if not 85 <= total <= 115:
        raise PlanExtractionError(
            f"Somme des poids détectés = {total:.1f} (attendu ≈ 100).", "somme_poids")

    modules = []
    for n, (idx, titre, weight) in enumerate(heads):
        end = heads[n + 1][0] if n + 1 < len(heads) else min(len(lines), idx + 80)
        chapters, seen_c = [], set()
        for ln in lines[idx + 1:end]:
            task = _TASK_RE.match(ln)
            if ln.startswith(("- ", "• ", "* ")) or task:
                c = (task.group(1) if task else ln[2:]).strip(" ;.,")
                if 4 <= len(c) <= 200 and c.lower() not in seen_c and len(chapters) < 12:
                    seen_c.add(c.lower())
                    chapters.append(ExtractedChapter(titre=_clean_title(c)))
        modules.append(ExtractedModule(
            titre=titre[:200], poids=round(weight * 100 / total, 2),
            chapitres=chapters or [ExtractedChapter(titre=titre[:200])],
        ))
    vm = _VERSION_RE.search(text)
    return ExtractedPlan(
        version=vm.group(1).strip() if vm else None, modules=modules,
        confiance="officielle", methode="heuristique", raw_text_sample=text[:500],
    )


def extract_from_text(text: str, source_url: str | None = None) -> ExtractedPlan:
    """IA si disponible, sinon (ou si l'IA échoue / invente) lecture directe de la page."""
    if not text or len(text.strip()) < 80:
        raise PlanExtractionError("Texte du guide trop court.", "texte_insuffisant")
    try:
        plan = validate_plan(call_llm_extract(text), source_text=text)
        plan.methode = "llm"
    except PlanExtractionError as llm_exc:
        try:
            plan = extract_heuristic(text)
        except PlanExtractionError as heur_exc:
            raise PlanExtractionError(
                f"{llm_exc.message} Lecture directe de la page : {heur_exc.message}",
                llm_exc.code,
            ) from heur_exc
    plan.source_url = source_url
    return plan


class _SafeRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        check_public_url(newurl)  # une redirection ne doit pas mener vers le réseau interne
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def html_to_text(raw_html: str) -> str:
    """HTML -> texte structuré : une ligne par titre / élément de liste / ligne de tableau."""
    t = re.sub(r"(?is)<(script|style|noscript|svg|nav|footer|form)\b.*?</\1>", " ", raw_html)
    main = re.search(r"(?is)<main\b.*?</main>", t) or re.search(r"(?is)<article\b.*?</article>", t)
    if main and len(main.group(0)) > 2000:
        t = main.group(0)
    t = re.sub(r"(?i)<li\b[^>]*>", "\n- ", t)
    t = re.sub(r"(?i)</?(p|div|br|h[1-6]|tr|table|ul|ol|section|dt|dd)\b[^>]*>", "\n", t)
    t = re.sub(r"(?s)<[^>]+>", " ", t)
    t = html_lib.unescape(t).replace("\u00a0", " ")
    lines = (re.sub(r"[ \t]+", " ", ln).strip() for ln in t.splitlines())
    return "\n".join(ln for ln in lines if ln)


def _pdf_to_text(raw: bytes) -> str:
    try:
        from io import BytesIO
        from pypdf import PdfReader
    except ImportError:
        raise PlanExtractionError(
            "Lecture des PDF indisponible : installez pypdf (pip install pypdf).",
            "pdf_support_manquant",
        )
    try:
        reader = PdfReader(BytesIO(raw))
        pages = [(page.extract_text() or "") for page in reader.pages[:60]]
    except Exception as exc:
        raise PlanExtractionError(f"PDF illisible : {exc}", "pdf_illisible")
    return "\n".join(ln.strip() for ln in "\n".join(pages).splitlines() if ln.strip())


def fetch_guide_text(url: str) -> str:
    check_public_url(url)
    opener = urllib.request.build_opener(_SafeRedirect)
    req = urllib.request.Request(url, headers={
        "User-Agent": "Mozilla/5.0 (compatible; CertiUp-PlanExtractor/1.0)",
        "Accept": "text/html,application/pdf;q=0.9,*/*;q=0.5",
        "Accept-Language": "en,fr;q=0.8",
    })
    try:
        with opener.open(req, timeout=25) as resp:
            ctype = (resp.headers.get("Content-Type") or "").lower()
            is_pdf = "pdf" in ctype or urlparse(url).path.lower().endswith(".pdf")
            limit = MAX_PDF_BYTES if is_pdf else MAX_HTML_BYTES
            raw = resp.read(limit + 1)
            charset = resp.headers.get_content_charset()
    except PlanExtractionError:
        raise
    except urllib.error.HTTPError as exc:
        raise PlanExtractionError(f"Le site a répondu HTTP {exc.code}.", "http_error")
    except (urllib.error.URLError, TimeoutError, OSError) as exc:
        raise PlanExtractionError(f"Site inaccessible : {exc}", "reseau")
    if len(raw) > limit:
        raise PlanExtractionError("Page trop volumineuse.", "page_trop_grande")
    if is_pdf or raw[:5] == b"%PDF-":
        return _pdf_to_text(raw)
    try:
        html_text = raw.decode(charset or "utf-8", errors="replace")
    except LookupError:
        html_text = raw.decode("utf-8", errors="replace")
    return html_to_text(html_text)


def default_heures_preparation(certification) -> int:
    if certification.duree_preparation_heures:
        return int(certification.duree_preparation_heures)
    niveau = (certification.niveau or "").lower().strip()
    return HEURES_PAR_NIVEAU.get(niveau, 40)


def _assign_chapter_durations(certification, modules_qs):
    """Répartit duree_preparation_heures × poids sur les chapitres (code pur)."""
    total_h = default_heures_preparation(certification)
    total_min = total_h * 60
    modules = list(modules_qs)
    if not modules:
        return
    weights = []
    for m in modules:
        w = None
        if getattr(m, "poids_pourcent", None) is not None:
            try:
                w = float(m.poids_pourcent)
            except (TypeError, ValueError):
                w = None
        if w is None and m.poids_examen:
            nums = re.findall(r"\d+(?:[.,]\d+)?", m.poids_examen)
            if nums:
                vals = [float(n.replace(",", ".")) for n in nums[:2]]
                w = sum(vals) / len(vals)
        weights.append(w if w and w > 0 else 1.0)
    sw = sum(weights) or 1.0
    for module, w in zip(modules, weights):
        mod_min = total_min * (w / sw)
        chapters = list(module.chapitres.order_by("ordre", "id"))
        n = max(len(chapters), 1)
        if not chapters:
            module.duree_estimee_minutes = int(round(mod_min))
            module.save(update_fields=["duree_estimee_minutes"])
            continue
        per = mod_min / n
        for ch in chapters:
            ch.duree_estimee_minutes = max(15, int(round(per)))
            ch.save(update_fields=["duree_estimee_minutes"])
        module.duree_estimee_minutes = sum(c.duree_estimee_minutes for c in chapters)
        module.save(update_fields=["duree_estimee_minutes"])


@transaction.atomic
def apply_plan_to_certification(certification, plan: ExtractedPlan) -> dict:
    from .models import Chapitre, ModuleFormation

    now = timezone.now()
    source_label = "officiel" if plan.confiance == "officielle" else "extraction"
    wanted_titles = []
    created_m = created_c = 0

    for index, mod in enumerate(plan.modules, start=1):
        titre = _clean_title(mod.titre)[:255]
        wanted_titles.append(titre)
        module, was_created = ModuleFormation.objects.get_or_create(
            certification=certification,
            titre=titre,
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
                module.poids_pourcent = Decimal(str(round(float(mod.poids), 2)))
            module.poids_examen = f"{float(mod.poids):.0f} %"
        module.description = (
            f"Domaine extrait du guide officiel (confiance {plan.confiance})."
            if plan.confiance == "officielle"
            else "Module estimé à partir des compétences de la fiche."
        )
        module.save()

        chapter_titles = []
        for c_index, ch in enumerate(mod.chapitres, start=1):
            ct = _clean_title(ch.titre)[:255]
            chapter_titles.append(ct)
            chapter, c_created = Chapitre.objects.get_or_create(
                module=module, titre=ct, defaults={"ordre": c_index},
            )
            created_c += int(c_created)
            chapter.ordre = c_index
            chapter.save()
        module.chapitres.exclude(titre__in=chapter_titles).delete()

    ModuleFormation.objects.filter(
        certification=certification, source__in=("officiel", "extraction"),
    ).exclude(titre__in=wanted_titles).delete()

    # Calcul des durées dans le code (jamais par l'IA)
    _assign_chapter_durations(
        certification,
        ModuleFormation.objects.filter(certification=certification).order_by("ordre", "id"),
    )

    return {
        "modules_crees": created_m,
        "chapitres_crees": created_c,
        "confiance": plan.confiance,
        "version_guide": plan.version,
        "nb_modules": len(plan.modules),
    }


_PLACEHOLDER_RE = re.compile(r"contenu de la certification|^préparation\s*[—-]", re.I)


def candidate_urls(certification) -> list:
    """Lien du guide fourni par l'admin d'abord, puis les autres liens de la fiche."""
    urls = []
    for url in (
        getattr(certification, "guide_officiel_url", None),
        certification.source_url,
        certification.provider_url,
    ):
        if url and is_allowed_url(url) and url not in urls:
            urls.append(url)
    return urls


def extract_official_plan(certification, urls=None):
    """Essaie chaque lien ; retourne (plan | None, liste d'erreurs lisibles)."""
    errors = []
    for url in urls or candidate_urls(certification):
        try:
            return extract_from_text(fetch_guide_text(url), source_url=url), errors
        except PlanExtractionError as exc:
            errors.append(f"{url} → {exc.message}")
            logger.info("Extraction %s (%s) : %s", certification.code, exc.code, exc.message)
        except Exception as exc:
            errors.append(f"{url} → {exc}")
            logger.exception("fetch/extract %s", certification.code)
    return None, errors


def _is_extracted(module) -> bool:
    """Module créé par l'extracteur (par opposition à saisi par l'admin / importé)."""
    return module.source == "extraction" or module.date_recuperation is not None


def _has_placeholder(modules) -> bool:
    for m in modules:
        if _PLACEHOLDER_RE.search(m.titre or ""):
            return True
        if any(_PLACEHOLDER_RE.search(c.titre or "") for c in m.chapitres.all()):
            return True
    return False


def ensure_plan_for_certification(certification, force: bool = False,
                                  allow_fallback: bool = True,
                                  remplacer: bool = False) -> dict:
    """Construit / rafraîchit modules + chapitres depuis le guide officiel.

    - Un programme saisi par l'admin (ou importé) n'est jamais écrasé, sauf `remplacer=True`.
    - `allow_fallback=False` : en cas d'échec, rien n'est modifié (action explicite de l'admin).
    """
    from .models import ModuleFormation

    modules = list(certification.modules.prefetch_related("chapitres"))
    curated = [m for m in modules if not _is_extracted(m)]
    official = any(m.niveau_confiance == "officielle" for m in modules)

    if modules and not force and (curated or official):
        if any(m.duree_estimee_minutes is None for m in modules):
            _assign_chapter_durations(certification, certification.modules.order_by("ordre", "id"))
        return {"status": "deja_present", "nb_modules": len(modules),
                "confiance": "existante", "errors": []}
    if curated and not remplacer:
        return {"status": "programme_existant", "nb_modules": len(modules),
                "confiance": "existante", "errors": []}

    plan, errors = extract_official_plan(certification)
    if plan is None:
        if not allow_fallback:
            return {"status": "echec", "nb_modules": len(modules), "confiance": None,
                    "errors": errors or ["Aucun lien de guide officiel renseigné."]}
        plan = plan_from_competences(certification)
        plan.methode = "competences"
        errors.append("fallback_competences")

    if remplacer:
        ModuleFormation.objects.filter(certification=certification).delete()
    report = apply_plan_to_certification(certification, plan)
    report.update(status="ok", errors=errors, source_url=plan.source_url,
                  confiance=plan.confiance, methode=plan.methode)
    return report


def auto_ensure_plan(certification):
    """Appelé à la génération du planning : remplace les plans génériques par le guide officiel.

    Tentative au plus toutes les 6 h par certification ; ne touche jamais au programme admin.
    """
    modules = list(certification.modules.prefetch_related("chapitres"))
    if any(not _is_extracted(m) for m in modules):
        return None
    if any(m.niveau_confiance == "officielle" for m in modules):
        return None
    placeholder = _has_placeholder(modules)
    if modules and not placeholder and not candidate_urls(certification):
        return None
    key = f"plan_auto:{certification.pk}"
    if cache.get(key):
        return None
    cache.set(key, 1, AUTO_RETRY_SECONDS)
    return ensure_plan_for_certification(
        certification, force=True, allow_fallback=(not modules) or placeholder,
    )
