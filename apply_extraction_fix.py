#!/usr/bin/env python3
"""
Applique le correctif d'extraction universelle CertiUp
(indépendant des numéros de ligne / fins de ligne Windows).

Usage (depuis la racine du projet, avec ou sans .venv) :
    python apply_extraction_fix.py

Fichiers modifiés :
    backend/ai_engine/llm.py
    backend/catalog/plan_extractor.py
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
LLM = ROOT / "backend" / "ai_engine" / "llm.py"
EXTRACTOR = ROOT / "backend" / "catalog" / "plan_extractor.py"


def die(msg: str) -> None:
    print(f"ERREUR: {msg}", file=sys.stderr)
    sys.exit(1)


def read(path: Path) -> str:
    if not path.is_file():
        die(f"fichier introuvable: {path}")
    # Normalise CRLF → LF pour les remplacements, on réécrit en LF
    return path.read_text(encoding="utf-8").replace("\r\n", "\n")


def write(path: Path, text: str) -> None:
    path.write_text(text, encoding="utf-8", newline="\n")
    print(f"  OK  {path.relative_to(ROOT)}")


def patch_llm(text: str) -> str:
    if "def _friendly_http_error" in text:
        print("  (llm.py) _friendly_http_error déjà présent — skip helper")
    else:
        helper = '''
def _friendly_http_error(code: int, detail: str, cfg: dict) -> str:
    """Message lisible pour les erreurs HTTP courantes (403 Cloudflare, 401, etc.)."""
    base = cfg.get("base_url") or ""
    model = cfg.get("model") or ""
    low = (detail or "").lower()
    if code == 401:
        return (
            f"API LLM HTTP 401 (clé refusée) [{base} | {model}]. "
            "Vérifiez OPENAI_API_KEY dans .env."
        )
    if code == 403 or "error code: 1010" in low or "access denied" in low:
        return (
            f"API LLM HTTP 403 (accès refusé, souvent Cloudflare/Groq code 1010) "
            f"[{base} | {model}]. Régénérez la clé API, vérifiez le compte "
            "ou changez de fournisseur (OPENAI_BASE_URL / OPENAI_MODEL)."
        )
    if code == 429:
        return f"API LLM HTTP 429 (quota / rate-limit) [{base} | {model}]. Réessayez plus tard."
    return f"API LLM HTTP {code} [{base} | {model}]: {detail}"


'''
        # Insérer juste avant chat_json
        m = re.search(r"\ndef chat_json\(", text)
        if not m:
            die("llm.py: def chat_json introuvable")
        text = text[: m.start()] + "\n" + helper + text[m.start() :]

    # Remplacer les raise LLMError HTTP génériques
    text2 = text
    text2 = re.sub(
        r'return LLMError\(f"API LLM HTTP \{exc2\.code\}: \{detail2\}"\) from exc2',
        "raise LLMError(_friendly_http_error(exc2.code, detail2, cfg)) from exc2",
        text2,
    )
    # variantes raise
    text2 = text2.replace(
        'raise LLMError(f"API LLM HTTP {exc2.code}: {detail2}") from exc2',
        "raise LLMError(_friendly_http_error(exc2.code, detail2, cfg)) from exc2",
    )
    text2 = text2.replace(
        'raise LLMError(f"API LLM HTTP {exc.code}: {detail}") from exc',
        "raise LLMError(_friendly_http_error(exc.code, detail, cfg)) from exc",
    )
    if text2 == text and " _friendly_http_error(exc" not in text:
        # Déjà patché ou format différent — tenter un remplacement plus large
        text2 = re.sub(
            r'raise LLMError\(f"API LLM HTTP \{exc2\.code\}:[^"]*"\) from exc2',
            "raise LLMError(_friendly_http_error(exc2.code, detail2, cfg)) from exc2",
            text2,
        )
        text2 = re.sub(
            r'raise LLMError\(f"API LLM HTTP \{exc\.code\}:[^"]*"\) from exc',
            "raise LLMError(_friendly_http_error(exc.code, detail, cfg)) from exc",
            text2,
        )
    if "_friendly_http_error(exc" not in text2 and "def _friendly_http_error" in text2:
        print("  ATTENTION: helper ajouté mais raise non remplacés — vérifiez manuellement llm.py")
    return text2


def patch_extractor(text: str) -> str:
    # --- 1) Prompt LLM plus large ---
    if "Formats couverts : Microsoft" not in text:
        old = re.search(
            r'PROMPT_EXTRACTION = """.*?"""',
            text,
            re.S,
        )
        if not old:
            die("plan_extractor: PROMPT_EXTRACTION introuvable")
        new_prompt = '''PROMPT_EXTRACTION = """Voici le texte d'un guide d'examen ou d'une page d'objectifs de certification.

Extrais les domaines / groupes d'objectifs / skills areas avec leurs sous-sujets.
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
Règles STRICTES :
- N'invente RIEN. Titres et chapitres doivent provenir du texte fourni.
- Si un pourcentage / poids est écrit, mets-le dans "poids" (nombre). Sinon mets null.
- Entre 2 et 12 modules (domaines, sections, skill groups, task domains).
- Chaque module a au moins un chapitre (sous-sujet, objective, skill, bullet).
- Formats couverts : Microsoft, AWS, Azure, Google, CompTIA, Cisco, Red Hat,
  Linux Foundation, PMI, Scrum, Python Institute, etc.
- Ne préfixe jamais un titre par « Étudier » ou « Réviser ».
- Si le texte liste seulement des objectifs sans %, crée quand même les modules
  à partir des sections / titres de groupes.
"""'''
        text = text[: old.start()] + new_prompt + text[old.end() :]
        print("  (extractor) prompt LLM élargi")
    else:
        print("  (extractor) prompt déjà à jour")

    # --- 2) _FOCUS_RE élargi ---
    if "study points" not in text[text.find("_FOCUS_RE") : text.find("_FOCUS_RE") + 400]:
        text = re.sub(
            r"_FOCUS_RE = re\.compile\(\s*r\"[^\"]+\",\s*re\.I,\s*\)",
            '''_FOCUS_RE = re.compile(
    r"skills measured|exam domains?|content outline|exam objectives|domain 1|"
    r"compétences évaluées|domaines de l'examen|study points|objectives|"
    r"what you'll learn|exam topics|topic areas|task domains?|"
    r"exam content|blueprint|syllabus|skill areas?",
    re.I,
)''',
            text,
            count=1,
        )
        print("  (extractor) _FOCUS_RE élargi")

    # --- 3) validate_plan : poids égaux si absents ---
    if "Poids absents ou incomplets" not in text:
        old_block = re.search(
            r"    if weights:\n"
            r"        total = sum\(weights\)\n"
            r"        if abs\(total - 100\) > 1\.5:\n"
            r"            raise PlanExtractionError\(\n"
            r"                f\"Somme des poids = \{total:.1f\} \(attendu ≈ 100\)\.\", \"somme_poids\"\n"
            r"            \)\n"
            r"        if 0\.01 < abs\(total - 100\) <= 1\.5:\n"
            r"            for mod in modules:\n"
            r"                if mod\.poids is not None:\n"
            r"                    mod\.poids = round\(mod\.poids \* 100 / total, 2\)\n",
            text,
        )
        if not old_block:
            # variante un peu différente
            old_block = re.search(
                r"    if weights:\n"
                r"        total = sum\(weights\).*?"
                r"                    mod\.poids = round\(mod\.poids \* 100 / total, 2\)\n",
                text,
                re.S,
            )
        if not old_block:
            die("plan_extractor: bloc poids validate_plan introuvable")
        replacement = '''    if weights and len(weights) == len(modules):
        total = sum(weights)
        if abs(total - 100) > 1.5:
            raise PlanExtractionError(
                f"Somme des poids = {total:.1f} (attendu ≈ 100).", "somme_poids"
            )
        if 0.01 < abs(total - 100) <= 1.5:
            for mod in modules:
                if mod.poids is not None:
                    mod.poids = round(mod.poids * 100 / total, 2)
    else:
        # Poids absents ou incomplets → répartition égale (guides sans %)
        n = len(modules)
        equal = round(100.0 / n, 2)
        for i, mod in enumerate(modules):
            mod.poids = round(100.0 - equal * (n - 1), 2) if i == n - 1 else equal
'''
        text = text[: old_block.start()] + replacement + text[old_block.end() :]
        print("  (extractor) validate_plan poids égaux")

    # --- 4) _HEAD_PATTERNS enrichi ---
    if "Topic|Area" not in text:
        m = re.search(r"_HEAD_PATTERNS = \[.*?\n\]", text, re.S)
        if not m:
            die("plan_extractor: _HEAD_PATTERNS introuvable")
        new_heads = '''_HEAD_PATTERNS = [
    # Microsoft / Azure / Google : « Describe cloud concepts (25–30%) »
    re.compile(rf"^(?P<t>[^()]{{4,160}}?)\\s*[(\\[]\\s*{_PCT}\\s*(?:of\\s+(?:the\\s+)?(?:exam|scored\\s+content))?\\s*[)\\]]\\s*:?$", re.I),
    # AWS / Cisco : « Domain 1: Cloud Concepts 24% of scored content »
    re.compile(rf"^Domain\\s*\\d+\\s*[:.\\-–—]?\\s*(?P<t>.{{4,160}}?)\\s*[:\\-–—]?\\s*{_PCT}(?:\\s*of\\s+scored\\s+content)?$", re.I),
    # CompTIA / tables : « 1.0 Network Fundamentals 20% »
    re.compile(rf"^(?:\\d+(?:\\.\\d+)*\\s*[.)]?\\s+)?(?P<t>[A-Za-zÀ-ÿ][^%]{{4,160}}?)\\s*[:\\-–—]?\\s+{_PCT}$", re.I),
    # « Section 01: … 17% »
    re.compile(
        rf"^(?:Section|Bloc|Module|Partie|Domain|Topic|Area)\\s*\\d+\\s*[:.\\-–—]?\\s*(?P<t>.{{4,160}}?)\\s*[:\\-–—]?\\s*{_PCT}$",
        re.I,
    ),
    # « Security 15% »
    re.compile(rf"^(?P<t>[A-Za-zÀ-ÿ][^%()]{{3,80}}?)\\s+{_PCT}\\s*$", re.I),
    # Tableau : « | Cloud Concepts | 24% | »
    re.compile(rf"^\\|?\\s*(?:Domain\\s*\\d+\\s*[:.\\-–—]?)?\\s*(?P<t>[A-Za-zÀ-ÿ][^|%]{{4,100}}?)\\s*\\|?\\s*{_PCT}\\s*\\|?\\s*$", re.I),
]'''
        text = text[: m.start()] + new_heads + text[m.end() :]
        print("  (extractor) _HEAD_PATTERNS enrichi")

    # --- 5) syllabus discovery ---
    if "exam[-_]?objectives" not in text:
        text = text.replace(
            r"""blueprint|skills[-_]?measured|exam[-_]?guide)[^"']*)["']""",
            r"""blueprint|skills[-_]?measured|exam[-_]?guide|exam[-_]?objectives|"""
            r"""study[-_]?guide|certification[-_]?guide|objectives)[^"']*)["']""",
            1,
        )
        text = text.replace(
            r"""content\s*outline|skills\s*measured|exam\s*guide)""",
            r"""content\s*outline|skills\s*measured|exam\s*guide|exam\s*objectives|"""
            r"""study\s*guide|objectives|blueprint)""",
            1,
        )
        # élargir la fenêtre texte du 2e pattern si besoin
        text = text.replace(
            r'href=["\']([^"\']+)["\'][^>]*>[^<]{0,120}(?:syllabus',
            r'href=["\']([^"\']+)["\'][^>]*>[^<]{0,160}(?:syllabus',
            1,
        )
        print("  (extractor) découverte syllabus élargie")

    # --- 6) html_to_text amélioré ---
    if "Titres → lignes dédiées" not in text:
        m = re.search(
            r"def html_to_text\(raw_html: str\) -> str:.*?\n    return \"\\n\"\.join\(ln for ln in lines if ln\)\n",
            text,
            re.S,
        )
        if not m:
            die("plan_extractor: html_to_text introuvable")
        new_html = '''def html_to_text(raw_html: str) -> str:
    """HTML -> texte structuré : une ligne par titre / élément de liste / ligne de tableau."""
    t = re.sub(r"(?is)<(script|style|noscript|svg|nav|footer|form|header)\\b.*?</\\1>", " ", raw_html)
    main = (
        re.search(r"(?is)<main\\b.*?</main>", t)
        or re.search(r"(?is)<article\\b.*?</article>", t)
        or re.search(r'(?is)<div[^>]+(?:role=["\\']main["\\']|id=["\\']main["\\'])[^>]*>.*?</div>', t)
    )
    if main and len(main.group(0)) > 1500:
        t = main.group(0)
    # Titres → lignes dédiées (aide heuristique multi-éditeurs)
    t = re.sub(r"(?i)<h[1-4]\\b[^>]*>", "\\n", t)
    t = re.sub(r"(?i)</h[1-4]>", "\\n", t)
    t = re.sub(r"(?i)<li\\b[^>]*>", "\\n- ", t)
    t = re.sub(r"(?i)</?(p|div|br|tr|table|ul|ol|section|dt|dd|td|th)\\b[^>]*>", "\\n", t)
    t = re.sub(r"(?s)<[^>]+>", " ", t)
    t = html_lib.unescape(t).replace("\\u00a0", " ")
    lines = (re.sub(r"[ \\t]+", " ", ln).strip() for ln in t.splitlines())
    return "\\n".join(ln for ln in lines if ln)
'''
        text = text[: m.start()] + new_html + text[m.end() :]
        print("  (extractor) html_to_text amélioré")

    # --- 7) User-Agent navigateur ---
    old_ua = '"User-Agent": "Mozilla/5.0 (compatible; CertiUp-PlanExtractor/1.0)"'
    new_ua = (
        '"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 '
        '(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"'
    )
    if old_ua in text:
        text = text.replace(old_ua, new_ua)
        print("  (extractor) User-Agent navigateur")
    elif "Chrome/120" in text:
        print("  (extractor) User-Agent déjà à jour")

    # --- 8) extract_unweighted_sections + branchement extract_from_text ---
    if "def extract_unweighted_sections" not in text:
        fn = r'''
# --- Heuristique sans pourcentage (tous éditeurs) ---------------------------
_RH_SECTION_SKIP = re.compile(
    r"^(?:overview|exam description|study points(?: for the exam)?|"
    r"prerequisites?|audience|what you(?:'ll| will)? learn|course outline|"
    r"about (?:this|the) exam|duration|pricing|schedule|related|"
    r"red hat certified|rhcsa|rhce|exam objectives?|objectives?|"
    r"skills measured|skills required|table of contents|get started|"
    r"share this|subscribe|cookie|privacy|sign in|log in|register|"
    r"find a training|prepare for|resources|faq|next steps)\b",
    re.I,
)
_RH_SECTION_MIN_BULLETS = 2
_RH_SECTION_MAX_BULLETS = 25
_RH_TITLE_MAX_LEN = 120


def extract_unweighted_sections(text: str) -> ExtractedPlan:
    """Groupes d'objectifs sans poids % (RHCSA, LF, certains Cisco/Google…).

    Un module = un titre suivi d'au moins 2 puces. Poids égaux, confiance estimee.
    """
    lines = [ln.strip() for ln in text.splitlines()]
    is_bullet = []
    for ln in lines:
        if ln.startswith(("- ", "• ", "* ", "– ", "— ")):
            is_bullet.append(True)
        elif re.match(r"^[•\-\*]\s+\S", ln):
            is_bullet.append(True)
        else:
            is_bullet.append(bool(re.match(r"^\d{1,2}[.)]\s+\S.{3,}", ln)))

    sections: list[tuple[int, str]] = []
    for i, ln in enumerate(lines):
        if not ln or is_bullet[i] or len(ln) > _RH_TITLE_MAX_LEN:
            continue
        if ln.endswith(":") and len(ln) > 5:
            ln = ln[:-1].strip()
        if "%" in ln or "http" in ln.lower() or ln.count(" ") > 14:
            continue
        if _RH_SECTION_SKIP.search(ln) or _SKIP_TITLE_RE.search(ln) or _NOT_A_DOMAIN.search(ln):
            continue
        if ln.endswith((".", "!", "?")) and len(ln) > 60:
            continue
        bullets = 0
        for j in range(i + 1, min(len(lines), i + 1 + _RH_SECTION_MAX_BULLETS + 5)):
            if is_bullet[j]:
                bullets += 1
            elif lines[j] and not is_bullet[j]:
                break
        if bullets >= _RH_SECTION_MIN_BULLETS:
            titre = _clean_title(ln)
            if len(titre) >= 8:
                sections.append((i, titre))

    uniq, seen = [], set()
    for idx, titre in sections:
        key = re.sub(r"\s+", " ", titre.lower())
        if key in seen:
            continue
        seen.add(key)
        uniq.append((idx, titre))
    sections = uniq

    if not (2 <= len(sections) <= 12):
        raise PlanExtractionError(
            f"Aucun groupe d'objectifs sans pourcentage "
            f"({len(sections)} section(s) candidate(s)).",
            "heuristique_sections_vide",
        )

    modules = []
    n = len(sections)
    poids = round(100.0 / n, 2)
    poids_last = round(100.0 - poids * (n - 1), 2)

    for k, (idx, titre) in enumerate(sections):
        end = sections[k + 1][0] if k + 1 < n else min(len(lines), idx + 40)
        chapters, seen_c = [], set()
        for ln in lines[idx + 1:end]:
            if not ln:
                continue
            if ln.startswith(("- ", "• ", "* ", "– ", "— ")):
                raw = ln[2:].strip()
            elif re.match(r"^[•\-\*]\s+", ln):
                raw = re.sub(r"^[•\-\*]\s+", "", ln).strip()
            else:
                mnum = re.match(r"^\d{1,2}[.)]\s+(.+)$", ln)
                if mnum:
                    raw = mnum.group(1).strip()
                else:
                    continue
            c = raw.strip(" ;.,")
            if 4 <= len(c) <= 220 and c.lower() not in seen_c and len(chapters) < 15:
                seen_c.add(c.lower())
                chapters.append(ExtractedChapter(titre=_clean_title(c)))
        w = poids_last if k == n - 1 else poids
        modules.append(ExtractedModule(
            titre=titre[:200],
            poids=w,
            chapitres=chapters or [ExtractedChapter(titre=titre[:200])],
        ))

    vm = _VERSION_RE.search(text)
    return ExtractedPlan(
        version=vm.group(1).strip() if vm else None,
        modules=modules,
        confiance="estimee",
        methode="heuristique_sections",
        raw_text_sample=text[:500],
    )


'''
        m = re.search(r"\ndef extract_from_text\(", text)
        if not m:
            die("plan_extractor: extract_from_text introuvable")
        text = text[: m.start()] + "\n" + fn + text[m.start() :]
        print("  (extractor) extract_unweighted_sections ajouté")

    # Branchement dans extract_from_text
    if "extract_unweighted_sections(text)" not in text:
        old = '''    try:
        plan = extract_heuristic(text)
        plan.source_url = source_url
        return plan
    except PlanExtractionError as exc:
        heur_exc = exc

    try:
        plan = validate_plan(call_llm_extract(text), source_text=text)
'''
        new = '''    try:
        plan = extract_heuristic(text)
        plan.source_url = source_url
        return plan
    except PlanExtractionError as exc:
        heur_exc = exc

    # 2e passe : sections d'objectifs sans pourcentage (tous éditeurs)
    try:
        plan = extract_unweighted_sections(text)
        plan.source_url = source_url
        return plan
    except PlanExtractionError as exc:
        if heur_exc is None:
            heur_exc = exc
        else:
            heur_exc = PlanExtractionError(
                f"{heur_exc.message} Puis : {exc.message}",
                heur_exc.code,
            )

    try:
        plan = validate_plan(call_llm_extract(text), source_text=text)
'''
        if old not in text:
            die(
                "plan_extractor: bloc extract_from_text non reconnu "
                "(déjà modifié ?). Ouvre le fichier et branche extract_unweighted_sections manuellement."
            )
        text = text.replace(old, new)
        text = text.replace(
            '"""Lecture directe d\'abord (gratuit, déterministe), puis IA si besoin."""',
            '"""Lecture directe (avec % puis sans %), puis IA si besoin."""',
        )
        print("  (extractor) extract_from_text branché")
    else:
        print("  (extractor) extract_from_text déjà branché")

    return text


def main() -> None:
    print("Correctif extraction universelle CertiUp")
    print(f"Racine: {ROOT}\n")

    llm = read(LLM)
    llm = patch_llm(llm)
    write(LLM, llm)

    extractor = read(EXTRACTOR)
    extractor = patch_extractor(extractor)
    write(EXTRACTOR, extractor)

    # Vérif syntaxe
    import ast

    for path in (LLM, EXTRACTOR):
        try:
            ast.parse(path.read_text(encoding="utf-8"))
        except SyntaxError as e:
            die(f"syntaxe invalide après patch dans {path}: {e}")

    print("\nTerminé. Redémarre le backend Django, puis reteste l'extraction.")
    print("Si Groq renvoie encore 403, corrige OPENAI_API_KEY / OPENAI_BASE_URL dans .env")


if __name__ == "__main__":
    main()
