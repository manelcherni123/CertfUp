"""
À placer dans backend/ et lancer :
  python debug_extract.py 8

Affiche le traceback complet de l'extraction pour la certification id=8.
"""
import os
import sys
import traceback

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")

# Charger .env si présent
try:
    from pathlib import Path
    env = Path(__file__).resolve().parent.parent / ".env"
    if not env.exists():
        env = Path(__file__).resolve().parent / ".env"
    if env.exists():
        for line in env.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            k, v = line.split("=", 1)
            os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))
except Exception as e:
    print("warn .env:", e)

import django
django.setup()

from catalog.models import Certification
from catalog.plan_extractor import (
    candidate_urls,
    ensure_plan_for_certification,
    fetch_guide_text,
    extract_from_text,
    discover_syllabus_urls,
    normalize_url,
)

cid = int(sys.argv[1]) if len(sys.argv) > 1 else 8
cert = Certification.objects.get(pk=cid)
print("=== Certification ===")
print("id:", cert.pk, "code:", getattr(cert, "code", None), "nom:", cert.nom)
print("guide_officiel_url:", getattr(cert, "guide_officiel_url", None))
print("source_url:", cert.source_url)
print("provider_url:", cert.provider_url)
print("candidate_urls:", candidate_urls(cert))
print("OPENAI_API_KEY set:", bool(os.environ.get("OPENAI_API_KEY")))
print("OPENAI_BASE_URL:", os.environ.get("OPENAI_BASE_URL"))
print("OPENAI_MODEL:", os.environ.get("OPENAI_MODEL"))

urls = candidate_urls(cert)
if not urls:
    print("ERREUR: aucun lien guide — renseigne guide_officiel_url")
    sys.exit(1)

for url in urls:
    print("\n=== Fetch", url, "===")
    try:
        text = fetch_guide_text(url)
        print("texte len:", len(text))
        print("extrait:", text[:400].replace("\n", " | "))
        plan = extract_from_text(text, source_url=url)
        print("OK plan:", len(plan.modules), "modules, methode=", plan.methode)
        for m in plan.modules:
            print(f"  - {m.poids}% {m.titre}")
    except Exception:
        traceback.print_exc()

print("\n=== ensure_plan_for_certification ===")
try:
    report = ensure_plan_for_certification(
        cert, force=True, allow_fallback=False, remplacer=False
    )
    print("report:", report)
except Exception:
    traceback.print_exc()
