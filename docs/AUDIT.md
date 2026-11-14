# Rapport d'audit — projet existant (avant Sprint 2)

Audit réalisé le 14 novembre 2026 sur l'archive `CertfUp-main.zip` fournie.

## 1. Sources disponibles

| Source | Statut |
|---|---|
| Prompt maître Certi-Up (Sprint 1 + Sprint 2) | Fourni et suivi. |
| Rapport PFE Certi-Up | **Non fourni** dans les pièces jointes. Le backlog, les priorités et les points repris ici proviennent du prompt maître, qui cite le rapport. Les règles métier non précisées par le prompt sont documentées comme décisions (voir README, « Décisions et écarts »). |
| Site officiel https://tek-up.de/certif/ | Non accessible directement par l'outil de lecture ; le **même menu « Academia > Certifications »** a été relevé sur la page https://tek-up.de/fr-ltc/ du site officiel, ainsi que les pages fournisseurs. |

## 2. Inventaire technique trouvé

| Élément | Constat |
|---|---|
| Backend | Django 5.2.18, DRF 3.18.3, SimpleJWT 5.5.1, django-filter, drf-spectacular, SQLite. |
| Applications Django | `accounts` (utilisateur e-mail + profil), `catalog` (certifications), `journey` (parcours), `exams` (examens blancs admin). |
| Migrations | Une migration initiale par application (`0001_initial`). |
| Tests | 57 tests pytest (auth, catalogue, parcours, examens blancs admin). |
| Frontend | Angular 22.2 (standalone, signaux), SCSS ; **sans Angular Material**, 8 pages (connexion, inscription, catalogue, détail, parcours, profil, admin certifications, admin examens), barre de navigation horizontale. |
| Base `db.sqlite3` | 5 utilisateurs (dont **2 comptes avec de vraies adresses Gmail**), 20 certifications, 7 éléments de parcours, 3 examens blancs, 15 questions, 60 options. |
| Données du seed | 20 certifications avec **prix (TND), durées et descriptions non sourcés** ; 9 d'entre elles ne figurent pas au catalogue TEK-UP (CompTIA, ISACA CISM, PMI PMP, Postman, GitHub, Google Data Analytics…). |
| `node_modules` / `.venv` | Livrés dans l'archive, compilés pour Windows (esbuild win32) : réinstallés sous Linux, exclus de la livraison. |
| `.env` | Présent dans l'archive avec des secrets de développement : exclu de la livraison (seul `.env.example` est fourni). |

## 3. Fonctionnalités déjà réalisées (Sprint 1)

US01 (JWT avec rotation + liste noire, intercepteur de rafraîchissement), US02 (inscription étudiant, rôle forcé), US03 (profil), US04 (catalogue filtrable — données non officielles), US05 (CRUD sans suppression, activation/désactivation), US07 (CRUD examens blancs avec questions/options, transactionnel). **Absents** : favoris (US06), programmes (modules/chapitres/ressources), fiches détaillées, design system, thèmes, pop-ups.

## 4. Écarts constatés vis-à-vis du prompt

1. Le « parcours » Sprint 1 était utilisé comme une liste d'envies : les **favoris** n'existaient pas.
2. Le catalogue était fictif (prix et durées inventés) : contraire à la règle « ne jamais inventer ».
3. Un seul examen blanc par certification (OneToOne).
4. Pas de couche IA, pas de planning, pas de tentatives, pas de demandes d'examen.
5. Interface sans Angular Material, sans thème sombre, sans dialogues (aucun `alert()` toutefois).

## 5. Décisions prises (et préservation des données)

* **Sauvegarde** : archive d'origine et `db.sqlite3` d'origine conservées hors livraison avant toute modification.
* **Aucune migration supprimée.** Nouvelles migrations : `RenameField prix → valeur_indicative`, `RenameModel JourneyItem → ParcoursCertification`, `RenameField ajoutee_le → created_at`, ajout des champs Sprint 2. La migration a été **rejouée sur une copie de la base d'origine** : 5 utilisateurs, 7 parcours, 3 examens, 15 questions conservés.
* L'import TEK-UP **met à jour** les lignes existantes reconnues (AZ-900, CCNA, PCEP…) en remplaçant les valeurs non sourcées, et **désactive sans supprimer** les 9 certifications hors catalogue (`statut_verification = hors_catalogue`) afin de préserver les parcours qui les référencent.
* Organisation des applications : les applications existantes sont conservées (`accounts` couvre aussi le profil, `catalog` = certifications, `journey` = parcours, `exams` = examens blancs) ; ajout de `favorites`, `recommendations`, `revision_plans`, `exam_requests` et de la couche IA `ai_engine`.
* La base livrée est une **base de démonstration régénérée** (aucune donnée personnelle réelle).
