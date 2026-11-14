# Activation IA générative — installation manuelle (sans git apply)

Le patch git a échoué car les fichiers étaient déjà modifiés.
Suis ces étapes **dans l’ordre**.

## 1. Copier les nouveaux fichiers

Depuis le dossier `llm_files` (téléchargé), copie vers ton repo :

```
llm_files/backend/ai_engine/llm.py
  →  CertfUp/backend/ai_engine/llm.py

llm_files/backend/ai_engine/planning_assistant.py
  →  CertfUp/backend/ai_engine/planning_assistant.py

llm_files/backend/catalog/plan_extractor.py
  →  CertfUp/backend/catalog/plan_extractor.py

llm_files/backend/catalog/management/__init__.py
  →  CertfUp/backend/catalog/management/__init__.py
     (crée le dossier management s’il n’existe pas)

llm_files/backend/catalog/management/commands/__init__.py
  →  CertfUp/backend/catalog/management/commands/__init__.py

llm_files/backend/catalog/management/commands/refresh_exam_plans.py
  →  CertfUp/backend/catalog/management/commands/refresh_exam_plans.py
```

Sous PowerShell (depuis la racine du repo) :

```powershell
# Adapte $src si besoin
$src = ".\llm_files\backend"
$dst = ".\backend"

New-Item -ItemType Directory -Force -Path "$dst\ai_engine" | Out-Null
New-Item -ItemType Directory -Force -Path "$dst\catalog\management\commands" | Out-Null

Copy-Item "$src\ai_engine\llm.py" "$dst\ai_engine\llm.py" -Force
Copy-Item "$src\ai_engine\planning_assistant.py" "$dst\ai_engine\planning_assistant.py" -Force
Copy-Item "$src\catalog\plan_extractor.py" "$dst\catalog\plan_extractor.py" -Force
Copy-Item "$src\catalog\management\__init__.py" "$dst\catalog\management\__init__.py" -Force
Copy-Item "$src\catalog\management\commands\__init__.py" "$dst\catalog\management\commands\__init__.py" -Force
Copy-Item "$src\catalog\management\commands\refresh_exam_plans.py" "$dst\catalog\management\commands\refresh_exam_plans.py" -Force
```

## 2. Configurer la clé API

Dans le fichier `.env` à la **racine** du repo, ajoute :

```
OPENAI_API_KEY=sk-ton-cle
OPENAI_BASE_URL=https://api.openai.com/v1
OPENAI_MODEL=gpt-4o-mini
OPENAI_TIMEOUT=60
```

Redémarre ensuite le serveur Django pour recharger le `.env`.

## 3. Brancher l’extraction + message IA dans services.py

Ouvre `backend/revision_plans/services.py` et fais **3 modifications**.

### 3.a — Au début de `generer_planning`, juste après le contrôle des disponibilités

Cherche :

```python
    cert = parcours.certification
    modules = programme_inputs(cert)
```

Remplace par :

```python
    cert = parcours.certification
    try:
        from catalog.plan_extractor import ensure_plan_for_certification
        if not cert.modules.exists():
            ensure_plan_for_certification(cert)
    except Exception as exc:
        import logging
        logging.getLogger(__name__).warning("ensure_plan: %s", exc)
    modules = programme_inputs(cert)
```

### 3.b — Juste avant `return plan` à la fin de `generer_planning`

Ajoute :

```python
    try:
        from ai_engine.planning_assistant import generate_planning_message
        msg = generate_planning_message(
            plan, motif=motif, warnings=warnings,
            nb_taches=order,
            provenance=(plan.parametres or {}).get("provenance"),
        )
        plan.parametres = {**(plan.parametres or {}), "message_ia": msg}
        plan.save(update_fields=["parametres", "updated_at"])
    except Exception as exc:
        import logging
        logging.getLogger(__name__).info("message_ia skip: %s", exc)
```

### 3.c — (Optionnel) volume par défaut si absente

Dans `volume_for`, si tu n’as encore aucun fallback, tu peux ajouter en fin de fonction :

```python
    from catalog.plan_extractor import default_heures_preparation
    return default_heures_preparation(cert) * 60, "estimation_niveau"
```

## 4. Vérifier

```powershell
cd backend
.\.venv\Scripts\activate
python manage.py shell
```

```python
from ai_engine.llm import is_configured
print("LLM OK ?", is_configured())  # True si clé présente

from catalog.plan_extractor import extract_from_text
texte = """
Exam guide example
Domain 1: Cloud Concepts 24%
- Value of the cloud
- Global infrastructure
Domain 2: Security and Compliance 30%
- Shared responsibility model
- IAM
Domain 3: Cloud Technology 34%
- Compute
- Storage
Domain 4: Billing and Support 12%
- Pricing models
"""
plan = extract_from_text(texte)
print(plan.confiance, [(m.titre, m.poids) for m in plan.modules])
```

Puis :

```powershell
python manage.py refresh_exam_plans --code AZ-900 --force
python manage.py runserver 127.0.0.1:8000
```

Génère un planning depuis l’UI : dans `parametres` du planning tu dois voir `message_ia`.
