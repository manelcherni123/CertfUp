# Certi-Up — Sprint 1 + Sprint 2

Plateforme web qui aide les étudiants de **TEK-UP University** à découvrir, choisir, préparer et suivre leurs certifications professionnelles : catalogue officiel TEK-UP, fiches détaillées, favoris, recommandations calculées par un moteur scikit-learn, planning de révision personnalisé, suivi des tâches, examens blancs corrigés côté serveur et demandes de passage d'examen.

![Accueil étudiant](docs/captures/clair-accueil.jpg)

| Clair | Sombre | Mobile |
|---|---|---|
| ![Fiche](docs/captures/clair-certifications_13.jpg) | ![Planning](docs/captures/sombre-planning.jpg) | ![Mobile](docs/captures/mobile-planning.jpg) |

---

## Sommaire

1. [Présentation et périmètre](#1-présentation-et-périmètre)
2. [Architecture](#2-architecture)
3. [Technologies](#3-technologies)
4. [Installation et lancement](#4-installation-et-lancement)
5. [Comptes de démonstration](#5-comptes-de-démonstration)
6. [Catalogue officiel TEK-UP](#6-catalogue-officiel-tek-up)
7. [Sprint 1 — fonctionnalités](#7-sprint-1--fonctionnalités)
8. [Sprint 2 — fonctionnalités](#8-sprint-2--fonctionnalités)
9. [Moteur de recommandation (IA)](#9-moteur-de-recommandation-ia)
10. [Génération et adaptation du planning](#10-génération-et-adaptation-du-planning)
11. [Examens blancs et demandes d'examen](#11-examens-blancs-et-demandes-dexamen)
12. [Interface : design system, thèmes, pop-ups](#12-interface--design-system-thèmes-pop-ups)
13. [Sécurité](#13-sécurité)
14. [API REST](#14-api-rest)
15. [Tests](#15-tests)
16. [Sources officielles](#16-sources-officielles)
17. [Bilan, décisions et limites](#17-bilan-décisions-et-limites)

---

## 1. Présentation et périmètre

| Sprint | User stories | Points |
|---|---|---:|
| Sprint 1 | US01 authentification, US02 inscription, US03 profil, US04 catalogue, US05 administration du catalogue, US06 favoris, US07 examens blancs (admin) | 30 |
| Sprint 2 | US08 recommandation IA, US09 consultation des recommandations, US10 disponibilités, US11 planning, US12 génération/adaptation IA, US13 suivi des tâches, US14 passage et correction d'examen blanc, US15 suivi des demandes, US16 demande de passage | 44 (voir §17) |

Non développé (Sprint 3) : tableau de bord complet (US17), gestion administrative des demandes (US18), déclaration et validation des résultats officiels (US19, US21), recommandation après réussite (US20), notifications avancées (US22), espace d'échange (US23), messages d'encouragement IA (US24).

**Favoris ≠ parcours.** Un favori est une certification mise de côté. Le parcours contient les certifications *commencées* ou *obtenues*. Commencer une certification ne retire jamais le favori.

## 2. Architecture

```
CertfUp-main/
├── backend/                     Django 5.2 + DRF (API REST /api/v1)
│   ├── config/                  réglages, URLs, pagination
│   ├── accounts/                US01-US03 : utilisateur e-mail, JWT, profil
│   ├── catalog/                 US04-US05 : certifications, modules, chapitres, ressources
│   │   ├── data/                tekup_catalog.json + build_tekup_catalog.py (relevé daté)
│   │   └── management/commands/ import_tekup_catalog, seed_demo
│   ├── favorites/               US06
│   ├── journey/                 parcours (ParcoursCertification), « Commencer », accueil
│   ├── recommendations/         US08-US09 : stockage + rafraîchissement des résultats
│   ├── revision_plans/          US10-US13 : disponibilités, plannings, séances, tâches
│   ├── exams/                   US07 + US14 : examens blancs, tentatives, correction
│   ├── exam_requests/           US15-US16 : demandes, références, historique de statut
│   └── ai_engine/               couche IA indépendante des vues Django
│       ├── data_preparation.py  préparation des données (profil, catalogue, thésaurus)
│       ├── recommender.py       TF-IDF + similarité cosinus + pondération
│       └── planner.py           planification déterministe + adaptation
├── frontend/                    Angular 22 + Angular Material 22
│   ├── src/app/core/            modèles, services API, intercepteur JWT, guards, thème, toasts
│   ├── src/app/shared/          design system : visuels, illustrations, cartes, dialogues, pipes
│   ├── src/app/layout/          shell : sidebar gauche + topbar
│   ├── src/app/authentication/  connexion, inscription
│   ├── src/app/student/ profile/ certifications/ favorites/ learning-path/
│   ├── src/app/recommendations/ revision/ mock-exams/ exam-requests/ admin/
│   ├── src/styles/_tokens.scss  tokens clair / sombre
│   └── e2e/certiup.e2e.mjs      test de bout en bout Playwright
└── docs/                        AUDIT.md, captures d'écran
```

Chaque application Django sépare `models`, `serializers`, `views`, `urls`, `services`, `permissions` et `tests`. Les vues ne contiennent aucune logique IA : elles appellent `*/services.py`, qui appellent `ai_engine`.

## 3. Technologies

| Couche | Versions |
|---|---|
| Backend | Python 3.11+ (testé 3.13), Django 5.2.18, DRF 3.18.3, SimpleJWT 5.5.1, django-filter, drf-spectacular, django-cors-headers, django-environ |
| IA | scikit-learn 1.9.1 (TfidfVectorizer, cosine_similarity), NumPy 2.5 |
| Base | SQLite + migrations Django |
| Frontend | Angular 22.2 (standalone, signaux, Reactive Forms, Router, RxJS, intercepteurs, guards), Angular Material/CDK 22.2, SCSS |
| Polices et icônes | Bricolage Grotesque, Instrument Sans, Material Symbols — **hébergées localement** (paquets npm, aucun CDN) |
| Tests | pytest + pytest-django (110 tests), Playwright (24 scénarios E2E) |

`@angular/animations` est déprécié en Angular 22 : les animations sont en CSS (respect de `prefers-reduced-motion`).

## 4. Installation et lancement

Prérequis : Python 3.11+, Node.js 22+, npm 10+.

### Backend

```bash
cd backend
python -m venv .venv
source .venv/bin/activate              # Windows : .venv\Scripts\activate
pip install -r requirements.txt
cp ../.env.example ../.env             # Windows : copy ..\.env.example ..\.env
python manage.py migrate
python manage.py seed_demo             # importe le catalogue TEK-UP + données de démo
python manage.py runserver 127.0.0.1:8000
```

* Une base de démonstration prête à l'emploi (`backend/db.sqlite3`) est livrée : `migrate` puis `runserver` suffisent. Pour repartir de zéro : supprimer le fichier, puis `migrate` et `seed_demo`.
* Import seul du catalogue (idempotent) : `python manage.py import_tekup_catalog`.
* Documentation interactive de l'API : http://127.0.0.1:8000/api/docs/ (schéma : `/api/schema/`).

### Frontend

```bash
cd frontend
npm install
npm start                              # http://localhost:4200
```

L'URL de l'API se règle dans `frontend/src/environments/environment.ts` (par défaut `http://localhost:8000/api/v1`). Le CORS autorise `http://localhost:4200` et `http://127.0.0.1:4200`.

Build de production : `npm run build` (bundle initial 768 Ko, 178 Ko compressé).

## 5. Comptes de démonstration

Comptes fictifs (aucune donnée personnelle réelle). Mots de passe définis dans `.env` (`SEED_*`).

| Rôle | Email | Mot de passe | Contenu de démonstration |
|---|---|---|---|
| Administrateur | `admin@certiup.tn` | `Admin12345!` | gestion du catalogue, des programmes et des examens blancs |
| Étudiante | `etudiant1@certiup.tn` | `Etudiant12345!` | ING2 Data Science ; 3 favoris ; AZ-900 en cours avec planning (2 tâches terminées) ; PCEP obtenue ; une tentative d'examen blanc corrigée ; une demande d'examen soumise |
| Étudiant | `etudiant2@certiup.tn` | `Etudiant12345!` | ING1 Génie logiciel ; 3 favoris ; PCEP en cours avec planning |

Les plannings, recommandations, scores et références de la démonstration sont produits par les **vrais services** (le seed appelle le planificateur, le moteur de recommandation, la correction et la création de demande).

## 6. Catalogue officiel TEK-UP

**Source** : https://tek-up.de/certif/ — menu « Academia > Certifications » du site officiel (relevé sur https://tek-up.de/fr-ltc/), plus les pages fournisseurs, consultés le **14 novembre 2026**.

| Indicateur | Valeur |
|---|---:|
| Certifications importées | **115** |
| … issues du menu « Technical by field » | 98 |
| … issues des pages fournisseurs (IIB Council C\|BP, Huawei HCNA/HCNP/HCIE-Carrier, 13 Microsoft ITS) | 17 |
| Fournisseurs | 28 (dont les 17 fournisseurs TEK-UP) |
| Domaines | 12 (Cloud, IA et Data, Cybersécurité, Réseaux, Développement, DevOps, Bases de données, Gestion de projet, Administration système, Gouvernance des SI, Stockage, Télécommunications) |
| Fiches détaillées vérifiées | **8** : AZ-900, AI-900, DP-900, AWS CCP (CLF-C02), PCEP-30-03, PCAP-31-04, CCNA 200-301, PSM I |
| Programme officiel | 35 modules (domaines d'examen avec pondération), 129 chapitres (objectifs officiels) |
| Ressources | 130 (liens officiels, guides d'examen) |

Règles appliquées :

* **Rien n'est inventé.** Un champ absent de la source vaut `null` et s'affiche « Non renseigné ». Les fiches non détaillées portent le statut « Référencée TEK-UP — fiche à compléter ».
* **Provenance par champ** (`Certification.provenance`) : `officiel`, `admin` (modifié par l'administration) ou `estimation`. Les modifications de l'administrateur ne sont jamais écrasées par un nouvel import.
* **Finances** : TEK-UP ne publie ni prix ni inclusion dans les frais (la page des frais indique 6 980 TND/an sans mention des examens) : « Incluse dans les frais TEK-UP » reste « Non renseigné ». La **valeur indicative** est le tarif public de l'éditeur (AWS CCP : 100 USD ; PSM I : 200 USD), distincte du **montant payé par l'étudiant** (jamais renseigné faute de source).
* Les libellés d'origine TEK-UP sont conservés (`libelle_tekup`, ex. « HACIA Cloud Computing »). Les doublons de lien signalés par TEK-UP sont annotés (HCIA R&S / HCIA Datacom…).
* **Statut éditeur** : AI-900 est marquée « Retirée par l'éditeur » (Microsoft indique un retrait le 30 juin 2026) ; elle reste consultable mais n'est plus recommandée ni « commençable ».
* L'import est **idempotent** (`import_tekup_catalog` réexécutable sans doublon) et ne fait **aucun scraping** au chargement : `catalog/data/tekup_catalog.json` fige le relevé (script de maintenance : `build_tekup_catalog.py`).

## 7. Sprint 1 — fonctionnalités

| US | Réalisation |
|---|---|
| US01 | Page de connexion (validation, afficher/masquer, chargement, erreurs en ligne et pop-up si serveur injoignable ou trop de tentatives), JWT, redirection par rôle, routes protégées, déconnexion confirmée. |
| US02 | Inscription : prénom, nom, email, mot de passe + confirmation, validation en temps réel, indicateur de robustesse, email unique, hachage Django, rôle étudiant forcé, pop-up de bienvenue. |
| US03 | Profil : avatar (8 styles), identité, rôle, niveau, filière, centres d'intérêt, objectifs, compétences ; consultation, édition, annulation confirmée, validation serveur ; changement de mot de passe. |
| US04 | Catalogue : recherche (nom, code, fournisseur, sous-domaine), filtres domaine / sous-domaine / fournisseur / niveau / statut de fiche / frais TEK-UP / examen blanc / programme, tri, pagination, compteur, squelettes, états vides. Fiche détaillée : bannière, badges, onglets Description / Programme / Prérequis / Compétences / Examen / Ressources, accordéons, carte récapitulative, finances, sources et date de vérification. |
| US05 | Administration : liste filtrable, ajout, modification (4 onglets), activation/désactivation confirmée (jamais de suppression), éditeur de programme (modules, chapitres, ressources, réordonnancement). |
| US06 | Favoris : cœur animé synchronisé (catalogue, fiche, favoris, recommandations), compteur dans la sidebar, toasts, état vide illustré, contrainte d'unicité, confidentialité. |
| US07 | Examens blancs : Reactive Forms + FormArray (questions → options), 2 à 6 options, une ou plusieurs bonnes réponses, positions (monter/descendre/dupliquer), publication, enregistrement transactionnel ; les modifications ultérieures préservent les corrections déjà rendues. |

## 8. Sprint 2 — fonctionnalités

| US | Réalisation |
|---|---|
| US08 | Moteur de recommandation (§9) ; recalcul automatique quand le profil, les favoris, le parcours ou le catalogue changent (signature des entrées), recalcul manuel. |
| US09 | Page « Mes recommandations » : score réel, rang, raisons, mots du profil retrouvés, compétences correspondantes, filtre par domaine, détail du calcul, « Voir les détails », « Commencer cette certification ». Profil incomplet : champs manquants listés ; aucun résultat : état vide, aucun résultat inventé. |
| US10 | Pop-up « Commencer » : 7 cartes jour + durée par jour, durée de séance, date de début, volume estimé si la fiche n'en publie pas, date objectif ; validation (≥ 1 jour, pas de doublon, multiples de 15 min). Modification ultérieure avec adaptation optionnelle du planning. |
| US11 | « Mon planning » : sélecteur de certification, dates de début et fin estimée, jours, progression, vue semaine (navigation) et chronologie, séances et tâches, vue verticale sur mobile, avertissements, historique des versions, états vides (sans planning, sans disponibilités, erreur de génération). |
| US12 | Génération et adaptation (§10), confirmation avant remplacement, conservation des tâches terminées, gestion des erreurs avec possibilité de réessayer. |
| US13 | Case à cocher animée, statuts À faire / En cours / Terminée / En retard (calculé), date de réalisation, progression mise à jour, pop-up de détail. |
| US14 | Examens accessibles pour les certifications du parcours ; pop-up de consignes ; chronomètre ; navigation entre questions ; réponses enregistrées à chaque changement ; soumission confirmée ; correction serveur ; historique des tentatives. |
| US15 | « Mes demandes d'examen » : référence, statut réel, frise d'avancement, dates, historique ; filtre par statut. |
| US16 | Pop-up en 3 étapes : choix de la certification (en cours, sans demande ouverte), récapitulatif de la fiche, date souhaitée et informations ; confirmation ; référence `DEM-AAAA-NNNNN` ; statut initial « Soumise ». |

## 9. Moteur de recommandation (IA)

Approche **basée sur le contenu**, explicable et testable (aucun modèle supervisé : pas de données étiquetées).

1. **Préparation** (`ai_engine/data_preparation.py`) : document normalisé par certification (intitulé, fournisseur, domaine, sous-domaine, description, objectifs, compétences, débouchés, programme) et par étudiant (centres d'intérêt, filière, objectifs, compétences). Un petit thésaurus explicite relie le vocabulaire français du profil aux intitulés officiels (souvent anglais).
2. **Vectorisation** : `TfidfVectorizer` (unigrammes + bigrammes, `sublinear_tf`, mots vides FR/EN).
3. **Score** = somme pondérée de 7 composantes dans [0, 1] :

| Composante | Poids | Calcul |
|---|---:|---|
| Similarité avec le profil | 0,30 | cosinus profil/fiche, normalisé par le meilleur candidat |
| Centres d'intérêt | 0,20 | 1 si domaine choisi, affinité entre domaines sinon |
| Objectifs de carrière | 0,15 | cosinus objectifs/fiche, normalisé |
| Compatibilité de niveau | 0,10 | table niveau d'étude × niveau (niveau officiel ou estimé d'après l'intitulé, signalé comme estimé) |
| Filière | 0,10 | affinité filière × domaine |
| Favoris | 0,10 | 1 si favori, sinon similarité maximale avec les favoris |
| Historique | 0,05 | similarité maximale avec le parcours |

4. **Exclusions** : certification déjà dans le parcours, inactive ou retirée ; doublons de lien officiel. Seuil 0,30 ; 12 résultats au plus.
5. **Explications** : raisons générées depuis les composantes ; les mots affichés sont uniquement des mots écrits par l'étudiant et présents dans le texte de la fiche (jamais le thésaurus interne).

## 10. Génération et adaptation du planning

`ai_engine/planner.py` — algorithme **déterministe** (scikit-learn n'apporterait pas de valeur réelle ici, faute d'historique d'apprentissage).

1. **Volume** : durées du programme si elles existent, sinon volume de la fiche, sinon estimation saisie par l'étudiant (signalée comme telle). Sans programme ou sans volume : **aucun planning fictif**, message explicite et champ à compléter.
2. **Répartition** : entre modules selon la pondération officielle de l'examen (milieu de fourchette), dans un module au prorata des objectifs officiels ; 10 % du temps de chaque module réservé à une révision ; l'examen blanc publié est ajouté en fin de planning avec sa durée réelle.
3. **Ordonnancement** : jours disponibles uniquement, séances de la durée souhaitée (plusieurs par jour si besoin), sans dépasser la disponibilité ; découpage en « parties » si nécessaire.
4. **Vérification** : total planifié = travail restant ; aucune séance hors disponibilité.
5. **Adaptation / régénération** : les minutes déjà terminées sont déduites unité par unité ; le reste est replanifié à partir d'aujourd'hui ; l'ancienne version est **archivée** (tâches terminées conservées, liens `reportee_de` pour la traçabilité) ; confirmation exigée.
6. Date objectif facultative : avertissement chiffré si la fin estimée la dépasse.

## 11. Examens blancs et demandes d'examen

* Les bonnes réponses ne sont **jamais** envoyées avant la soumission (sérialiseur étudiant sans `est_correcte` ni explication).
* Le score est **recalculé côté serveur** à partir des réponses enregistrées et des bonnes réponses de la base ; toute valeur de score envoyée par le client est ignorée. Une question à réponses multiples est juste si l'ensemble sélectionné est exactement l'ensemble correct.
* Le temps est contrôlé par le serveur (date limite + 30 s de tolérance) ; à expiration, les réponses enregistrées sont corrigées automatiquement.
* La correction est figée (instantané) : une modification ultérieure de l'examen par l'administrateur ne la change pas.
* Les 4 examens blancs de démonstration (AZ-900, AWS CCP, PCEP, DP-900 ; 40 questions) sont **rédigés par l'équipe Certi-Up** à partir des domaines officiels : ce ne sont pas des questions officielles des éditeurs, et c'est indiqué dans les consignes.
* Demandes : une seule demande ouverte par certification ; statut modifiable uniquement par l'administration (Sprint 3, US18) — l'admin Django les affiche en lecture seule. Aucun statut n'est simulé.

## 12. Interface : design system, thèmes, pop-ups

* **Tokens** centralisés (`src/styles/_tokens.scss`) : couleurs, typographie (échelle 1,2), espacements (grille 4 px), rayons hiérarchisés, ombres, couleurs de domaine. Les tokens système d'Angular Material sont reliés à ces variables : tous les composants Material suivent les deux thèmes.
* **Thèmes** : clair (bleu royal, bleu profond, blanc, gris bleuté, turquoise, violet) et sombre conçu séparément (navy, bleu nuit, bleu foncé, turquoise lumineux ; jamais de noir pur). Bouton soleil/lune animé avec infobulle. Choix persistant (actualisation, navigation, déconnexion, reconnexion) ; thème système au premier lancement, appliqué avant le rendu.
* **Visuels** : logo original ; 14 illustrations SVG originales adaptées aux thèmes ; chaque certification reçoit une tuile générée (motif propre au domaine, couleur du domaine, monogramme texte du fournisseur, variations dérivées du code) — **aucun logo officiel reproduit**.
* **Pop-ups** (MatDialog personnalisé, jamais `alert/confirm/prompt`) : erreurs de connexion, bienvenue, déconnexion, mot de passe, commencer une certification, disponibilités, régénération/adaptation, détail de tâche, consignes d'examen, soumission d'examen, demande d'examen, ajout/modification de certification, module/chapitre/ressource, opérations administratives. Plein écran par le bas sur mobile.
* **Toasts** succès / erreur / avertissement / information.
* **Accessibilité** : lien d'évitement, focus visible, libellés explicites, rôles ARIA (radio, checkbox, timer), navigation clavier, `prefers-reduced-motion`.

Captures : `docs/captures/` (clair, sombre, mobile, administration) et `frontend/e2e/screenshots/`.

## 13. Sécurité

* JWT : access 30 min, refresh 7 j avec rotation et liste noire. **Stockage** : `localStorage` (clés `certiup_access`, `certiup_refresh`, `certiup_user`) pour survivre à l'actualisation ; l'intercepteur ajoute le jeton, rafraîchit une seule fois sur 401 (requêtes concurrentes mises en file) et renvoie vers la connexion si le rafraîchissement échoue ; la déconnexion révoque le refresh côté serveur. Limite connue : `localStorage` est exposé en cas de XSS (Angular échappe le contenu ; un cookie HttpOnly serait préférable en production).
* Permissions vérifiées **côté serveur** pour chaque route (rôles `student` / `admin`) ; les guards Angular ne servent qu'à la navigation. Chaque ressource personnelle est filtrée par `student = request.user` (404 sinon).
* Mots de passe hachés (validateurs Django), throttle sur la connexion (10/min), CORS limité, secrets dans `.env` (non livré).

## 14. API REST

Toutes les routes sont sous `/api/v1/` et documentées dans Swagger (`/api/docs/`).

| Domaine | Routes |
|---|---|
| Authentification | `POST auth/register/`, `POST auth/login/`, `POST auth/refresh/`, `POST auth/logout/`, `GET/PATCH auth/me/`, `POST auth/change-password/` |
| Certifications | `GET/POST certifications/`, `GET/PUT/PATCH certifications/{id}/`, `POST certifications/{id}/activer/`, `…/desactiver/`, `GET certifications/{id}/programme/`, `GET certifications/options/` |
| Programme (admin) | `admin/modules/` (+ `reordonner/`), `admin/chapitres/` (+ `reordonner/`), `admin/ressources/` — CRUD |
| Examens blancs (admin) | `admin/examens-blancs/` CRUD, `…/{id}/publier/`, `…/{id}/depublier/` |
| Favoris | `GET/POST me/favoris/`, `GET/DELETE me/favoris/{certification_id}/` |
| Parcours | `GET/POST me/parcours/`, `POST me/parcours/commencer/`, `GET/PATCH/DELETE me/parcours/{id}/`, `GET me/accueil/` |
| Recommandations | `GET me/recommandations/` (calcul ou recalcul si les entrées ont changé), `POST me/recommandations/` (recalcul forcé) |
| Disponibilités | `GET/PUT me/parcours/{id}/disponibilites/` |
| Planning | `GET me/parcours/{id}/planning/`, `POST …/planning/generer/`, `POST …/planning/adapter/` (`confirmer: true` requis s'il existe déjà un planning), `GET me/plannings/` |
| Tâches | `GET me/taches/` (filtres `parcours`, `date`, `du`, `au`, `statut`), `GET/PATCH me/taches/{id}/`, `GET me/taches/historique/` |
| Examens (étudiant) | `GET me/examens-blancs/`, `GET me/examens-blancs/{id}/`, `POST me/examens-blancs/{id}/tentatives/`, `GET me/tentatives/`, `GET me/tentatives/{id}/`, `PUT me/tentatives/{id}/reponses/`, `POST me/tentatives/{id}/soumettre/` |
| Demandes | `GET/POST me/demandes-examen/`, `GET me/demandes-examen/{id}/`, `GET me/demandes-examen/eligibilite/` |

## 15. Tests

```bash
cd backend && python -m pytest                 # 110 tests
cd frontend && node e2e/certiup.e2e.mjs        # 24 scénarios (serveurs démarrés, base seedée)
```

Le test E2E nécessite Playwright (`npm i -D playwright && npx playwright install chromium` si absent). Il écrit `e2e/e2e-report.json` et des captures dans `e2e/screenshots/`.

| Fichier | Tests | Couverture |
|---|---:|---|
| `accounts/tests.py` | 19 | US01, US02, US03 |
| `catalog/tests.py` | 17 | US04, US05 (filtres, permissions, activation) |
| `catalog/test_programme_import.py` | 10 | import TEK-UP idempotent, « Non renseigné », provenance, modules/chapitres/ressources, réordonnancement |
| `favorites/tests.py` | 5 | US06 (doublons, confidentialité, favori conservé au démarrage) |
| `exams/tests.py` | 14 | US07 |
| `journey/tests.py` | 12 | parcours (dont certification retirée non commençable) |
| `recommendations/tests.py` | 9 | US08-US09 (intérêts, objectifs, favoris, exclusions, profil incomplet, recalcul) |
| `revision_plans/tests.py` | 10 | US10-US13 (validation, cohérence des disponibilités, absence de planning fictif, retard, adaptation et historique, confidentialité) |
| `exams/test_attempts.py` | 9 | US14 (accès, réponses cachées, enregistrement, score serveur, temps limite, confidentialité, instantané) |
| `exam_requests/tests.py` | 5 | US15-US16 |

Scénarios E2E (24/24 réussis, 0 erreur console) : thème système, bascule et persistance (actualisation, déconnexion/reconnexion) ; inscription, email unique ; profil ; déconnexion confirmée, route admin protégée ; catalogue (recherche, filtres) et fiche (onglets, accordéons, sources) ; favoris ; recommandations et détail du score ; « Commencer » avec disponibilités et planning généré ; tâches cochées ; détail de tâche ; adaptation et historique ; modification des disponibilités ; examen blanc complet ; demande d'examen ; drawer mobile sans débordement ; création, programme et désactivation d'une certification ; éditeur d'examen (FormArray, validation, réordonnancement).

## 16. Sources officielles

* Catalogue TEK-UP : https://tek-up.de/certif/ (menu relevé sur https://tek-up.de/fr-ltc/), pages fournisseurs (https://tek-up.de/huawei/, https://tek-up.de/iib-council/, https://tek-up.de/microsoft-its/, https://tek-up.de/linux-professional-institute-2/, https://tek-up.de/ec-council-tunisia/, https://tek-up.de/cisco/, https://tek-up.de/tekonsult/), frais : https://tek-up.de/tuition-fees/
* AZ-900 : https://learn.microsoft.com/en-us/certifications/resources/study-guides/az-900
* AI-900 : https://learn.microsoft.com/en-us/certifications/resources/study-guides/ai-900
* DP-900 : https://learn.microsoft.com/en-us/credentials/certifications/resources/study-guides/dp-900
* AWS CCP : https://aws.amazon.com/certification/certified-cloud-practitioner/ et https://docs.aws.amazon.com/aws-certification/latest/cloud-practitioner-02/cloud-practitioner-02.html
* PCEP : https://pythoninstitute.org/pcep — PCAP : https://pythoninstitute.org/pcap-exam-syllabus
* CCNA : https://learningcontent.cisco.com/documents/marketing/exam-topics/200-301_CCNA_v2.0_Exam_Topics_PDF.pdf
* PSM I : https://www.scrum.org/assessments/professional-scrum-master-i-certification

Toutes consultées le 14 novembre 2026 ; chaque fiche conserve ses URL et sa date.

## 17. Bilan, décisions et limites

### Écart de points du Sprint 2
Le rapport annonce **46 points** pour le Sprint 2 ; la somme des estimations individuelles (8 + 3 + 3 + 3 + 8 + 3 + 8 + 3 + 5) vaut **44 points**. Les estimations individuelles sont conservées telles quelles.

### Décisions documentées
* **Rapport PFE** : non fourni avec les pièces jointes ; le prompt maître a servi de référence. Règles déduites (à valider avec le rapport) : examens blancs accessibles pour une certification « en cours » ou « obtenue » ; demande d'examen possible pour une certification « en cours » sans autre demande ouverte ; pas de pièces justificatives (non prévues par le prompt).
* **Inscription** : niveau et filière deviennent facultatifs à l'inscription (le formulaire US02 ne demande que 5 champs) et se complètent dans le profil.
* **Examens blancs** : plusieurs par certification (titre unique par certification) au lieu d'un seul ; `ReponseEtudiant` utilise `options_selectionnees` (plusieurs options) pour gérer les questions à réponses multiples.
* **Parcours** : statut « Abandonnée » conservé du Sprint 1 ; la déclaration « Obtenue » par l'interface relève du Sprint 3 (US19), l'API historique `PATCH me/parcours/{id}/` reste disponible.
* **Planificateur** : déterministe (choix justifié §10).

### Limites restantes
* Seules **8 fiches sur 115** sont détaillées (programme et examen) : les autres pages éditeurs n'ont pas pu être toutes vérifiées ; elles sont signalées « fiche à compléter » et l'administrateur peut les compléter.
* Pour les fiches sans programme, le planning ne peut pas être généré (comportement voulu) ; aucune durée de préparation officielle n'étant publiée, le volume repose sur l'estimation de l'étudiant.
* Les noms des examens Microsoft non détaillés (DP-100, AZ-104…) sont affichés sous la forme « Examen Microsoft XX-000 » faute de vérification de l'intitulé officiel. Certaines entrées TEK-UP correspondent à des examens retirés par leurs éditeurs (70-74x, DA-100, MTA) : seul AI-900 est marqué « retirée », les autres retraits n'ayant pas été vérifiés à la source.
* La police d'icônes Material Symbols (5 Mo) est chargée une fois puis mise en cache.
* SQLite convient au développement, pas à un usage concurrent en production ; remplacer `DJANGO_SECRET_KEY`, passer `DJANGO_DEBUG=False`, restreindre `ALLOWED_HOSTS`/CORS.
* Pas de tests unitaires Angular (la couverture UI est assurée par le test E2E Playwright).

## Modules du planning : extraction depuis le guide officiel

Les modules (et leurs poids) du planning viennent du **guide d'examen officiel dont l'administrateur fournit le lien**.

1. Admin → *Certifications* → **Modifier** → champ **« Guide d'examen officiel (lien) »** (page HTML ou PDF de l'éditeur ;
   n'importe quel site public, les adresses internes sont refusées).
2. Admin → *Certifications* → **Programme** → bouton **« Extraire depuis le guide officiel »**.
   Les modules sont créés avec leur poids et leurs chapitres, marqués « Officiel ». En cas d'échec, rien n'est modifié et
   la raison est affichée. Un programme saisi à la main n'est remplacé qu'après confirmation.
3. À la génération d'un planning, si la certification n'a qu'un plan générique/estimé, l'extraction est tentée
   automatiquement (au plus toutes les 6 h par certification).

Deux méthodes, la seconde sans clé API :

* **IA** (si `OPENAI_API_KEY` est définie) : extraction structurée, contrôlée par le code (titres retrouvés dans la page,
  somme des poids ≈ 100 %).
* **Lecture directe de la page** : repère les titres de domaine suivis d'un pourcentage
  (« Describe cloud concepts (25–30%) », « Domain 1: … 24% », tableaux « 1.0 … 20% »).

Variables optionnelles dans le `.env` **à la racine du dépôt** (voir `.env.example`) :
`OPENAI_API_KEY`, `OPENAI_BASE_URL`, `OPENAI_MODEL`, `OPENAI_TIMEOUT`. La lecture des PDF utilise `pypdf`
(`pip install -r backend/requirements.txt`).

```bash
cd backend
python manage.py refresh_exam_plans --code AZ-900 --force            # même extraction, en ligne de commande
python manage.py refresh_exam_plans --code AZ-900 --force --remplacer  # remplace aussi un programme saisi à la main
python manage.py seed_exam_questions                                  # complète les examens blancs de démonstration
```

> Si vous aviez déjà appliqué les anciens correctifs `certfup_*.patch`, supprimez votre base locale
> (`backend/db.sqlite3`) puis relancez `python manage.py migrate` : la migration en doublon
> `catalog/0004_plan_extraction_fields` et la fusion `0005_merge_*` ont été retirées.
