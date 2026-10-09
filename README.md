# CertiUp — Plateforme de certifications professionnelles

**TEK-UP University** — Sprint 1.

CertiUp aide les étudiants de TEK-UP à découvrir, comparer et suivre les certifications
professionnelles (cloud, cybersécurité, data, IA, développement…), puis à préparer les
examens blancs correspondants.

## Périmètre du Sprint 1

| Fonctionnalité | Description |
|---|---|
| Authentification | Inscription (étudiants), connexion, rafraîchissement, déconnexion, profil, changement de mot de passe (JWT rotate + blacklist). |
| Catalogue | Liste filtrable/recherchable des certifications (étudiants : actives uniquement), fiche détaillée, option « bourse TEK-UP ». |
| Parcours étudiant | Ajout d'une certification au parcours (sans doublon), changement de statut (`en_cours` / `obtenue` / `abandonnee`), retrait. |
| Administration catalogue | CRUD (sans suppression, désactivation à la place), activation/désactivation, visibilité `actif`/`inactif`/`tous`. |
| Administration examens blancs | CRUD des examens blancs (questions + options + bonne réponse, 2 à 6 options). |
| Documentation API | Swagger UI (`/api/docs/`) et schéma OpenAPI (`/api/schema/`). |

## Stack technique

| Couche | Choix | Justification |
|---|---|---|
| Langage | **Python 3.13** | Imposé 3.12+ ; 3.13 retenu pour la compatibilité des wheels (`oracledb`). |
| Framework API | **Django 5.2 LTS** + **DRF 3.18** + **SimpleJWT 5.5** | LTS stable, écosystème DRF mature. |
| Base de données | **Oracle XE 21c** (`gvenzl/oracle-xe:21-slim-faststart`) | Oracle est la base imposée par le projet. |
| ORM/Driver | Django ORM + **python-oracledb** (mode thin) | Aucun client Oracle natif requis. |
| Frontend | **Angular 22** (CLI 22, standalone), SCSS | Imposé par le cahier des charges. |
| Filtres & docs | django-filter, drf-spectacular | Filtrage serveur et documentation auto. |
| Tests | pytest + pytest-django | Suite exécutée sur une vraie base Oracle (57 tests). |

## Architecture

```
certifup/
├── backend/
│   ├── config/          # Réglages Django, URLs racine (/api/v1/…)
│   ├── accounts/        # Auth JWT, profil, utilisateurs
│   ├── catalog/         # Certifications, filtres, seed_demo
│   ├── journey/         # Parcours étudiant
│   ├── exams/           # Examens blancs (admin)
│   └── tests/…          # pytest (conftest.py, pytest.ini)
├── frontend/            # Application Angular (src/app/)
│   ├── services/        # auth, catalog, journey, exam
│   ├── interceptors/    # JWT + rafraîchissement automatique
│   ├── guards/          # authGuard, adminGuard
│   ├── layout/          # Navbar responsive (rôles)
│   └── pages/           # login, register, catalog, détail, parcours, admin
├── docker-compose.yml   # Oracle XE 21c
├── db/init/             # DDL générique + grants Oracle
└── .env / .env.example  # Configuration
```

## Prérequis

- Docker (pour Oracle) et Docker Compose
- Python 3.13+
- Node.js 22+ et npm 11+

## Installation et démarrage

### 1. Base de données Oracle (Docker)

Configurez les variables dans `.env` (copiez `.env.example`) puis :

```bash
docker compose up -d
```

> **Port :** le container expose Oracle sur le port défini par `ORACLE_PORT`
> (par défaut 1521). Sur cette machine, un Oracle natif occupe déjà 1521 ;
> le `.env` local utilise donc **1522**.

Le premier démarrage initialise les utilisateurs (`db/init/01-grants.sql`
accordant `DBA` à l'utilisateur applicatif — simplicité pour un environnement
de développement).

### 2. Backend Django

```bash
cd backend
python -m venv .venv
.venv\Scripts\activate          # Windows — source .venv/bin/activate sur Linux/macOS
pip install -r requirements.txt
copy ..\.env.example ..\.env   # puis éditez .env (base, secrets, comptes seed)
python manage.py migrate
python manage.py runserver 0.0.0.0:8000
```

### 3. Données de démonstration

```bash
python manage.py seed_demo
```

La commande est **idempotente** : exécutée plusieurs fois, elle ne crée aucun
doublon. Elle insère :

- 20 certifications réalistes (19 actives, dont 10 éligibles à la bourse ;
  `LPI-1` désactivée pour illustrer le filtrage administration),
- 3 utilisateurs (`admin@certiup.tn`, `etudiant1@certiup.tn`,
  `etudiant2@certiup.tn` — mots de passe issus de l'environnement, voir `.env`),
- 3 examens blancs (Azure AZ-900, AWS Cloud Practitioner, PCEP) de 5 questions chacun,
- 7 éléments de parcours pour les étudiants de démonstration.

### 4. Frontend Angular

```bash
cd frontend
npm install
npm start                       # http://localhost:4200
```

L'application appelle directement l'API en `http://localhost:8000/api/v1`
(`frontend/src/environments/environment.ts`). Le CORS autorise l'origine
`http://localhost:4200`.

## Comptes de démonstration

| Rôle | Email | Mot de passe |
|---|---|---|
| Administrateur | `admin@certiup.tn` | `Admin12345!` (défini dans `.env`) |
| Étudiant 1 | `etudiant1@certiup.tn` | `Etudiant12345!` (défini dans `.env`) |
| Étudiant 2 | `etudiant2@certiup.tn` | `Etudiant12345!` (défini dans `.env`) |

## API

Toutes les routes sont sous `/api/v1/` et documentées dans Swagger
(`http://localhost:8000/api/docs/`).

| Méthode & chemin | Description | Accès |
|---|---|---|
| `POST auth/register/` | Inscription étudiant | public |
| `POST auth/login/` | Connexion (jetons access/refresh) | public |
| `POST auth/refresh/` | Rafraîchir l'access token | public |
| `POST auth/logout/` | Révoquer le refresh token | authentifié |
| `GET/PATCH auth/me/` | Profil connecté / mise à jour | authentifié |
| `POST auth/change-password/` | Changer de mot de passe | authentifié |
| `GET/POST certifications/` | Lister / créer une certification | liste : étudiant+ ; création : admin |
| `GET/PUT/PATCH certifications/<id>/` | Détail / modification | lecture : étudiant+ ; écriture : admin |
| `POST certifications/<id>/activer\|desactiver/` | (Dés)activation | admin |
| `GET certifications/options/` | Domaines, niveaux, fournisseurs | authentifié |
| `GET/POST me/parcours/` | Parcours de l'étudiant / ajout | étudiant |
| `PATCH/DELETE me/parcours/<id>/` | Statut / retrait | étudiant (ses propres éléments) |
| `GET/POST/PUT/PATCH/DELETE admin/examens-blancs/` | CRUD des examens blancs | admin |

Paramètres de filtre du catalogue : `domaine`, `niveau`, `fournisseur`,
`incluse_bourse`, `search` (nom/code/fournisseur), `statut` (`actif`/`inactif`,
réservé à l'administration — les étudiants ne voient que les certifications actives),
`ordering` (`nom`, `prix`, `duree_preparation_heures`).

## Tests

```bash
cd backend
.venv\Scripts\python.exe -m pytest
```

La suite (57 tests) s'exécute contre une base Oracle dédiée aux tests
(`test_certiup`, créée automatiquement) et couvre : authentification, catalogue,
parcours, examens blancs et protections d'accès.

## Décisions techniques et notes

- **Oracle sans SQLite :** Oracle est utilisé partout, y compris pour les tests.
  `oracledb` (mode thin) fournit un DSN Easy-Connect (`HOST:PORT/SERVICE`) ;
  `HOST`/`PORT` de Django restent vides dans le réglage `DATABASES`.
- **NCLOB :** les champs `TextField` sont stockés en NCLOB. Conséquence : aucune
  jointure/filtrage/`GROUP BY` sur ces colonnes (cf. annotation `nb_questions`
  des examens, réalisée par `Subquery` corrélée).
- **JWT :** accès 30 min / refresh 7 j, rotation + blacklist, messages d'erreur
  en français ; l'intercepteur Angular rafraîchit automatiquement le jeton sur
  401 (file d'attente pour éviter les requêtes concurrentes).
- **Sécurité :** mots de passe hachés, restrictions d'accès par rôle côté API
  (jamais seulement côté frontend), throttle sur la connexion (10/min),
  `SECRET_KEY` de développement suffisamment longue mais à remplacer en
  production, aucune suppression physique des certifications (désactivation).
- **Cohérence des statuts :** `en_cours`, `obtenue`, `abandonnee` validés côté
  API ; un étudiant ne peut manipuler que ses propres éléments de parcours.
- **Seed uniquement :** les données fictives vivent exclusivement dans
  `seed_demo`, jamais dans les migrations.

## Limites connues (Sprint 1)

- La simulation d'examen blanc (déroulé, score) est prévue au Sprint 2 ; le
  Sprint 1 administre uniquement le contenu (questions/options).
- `frontend` : le script `npm test` est présent mais aucun test unitaire
  Angular n'est encore rédigé.
- En production : remplacer `DJANGO_SECRET_KEY`, activer `DJANGO_DEBUG=False`,
  restreindre `ALLOWED_HOSTS`/CORS et retirer le privilège `DBA` de l'utilisateur
  applicatif.