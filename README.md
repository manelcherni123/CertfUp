# CertiUp — TEK-UP University

Plateforme de gestion des certifications professionnelles pour les étudiants de TEK-UP.
Sprint 1 : authentification, catalogue, parcours étudiant, administration du catalogue et des examens blancs.

> README complet (prérequis, installation, décisions, structure) disponible en fin de Sprint 1.

## Decisions

- **Python 3.13** retenu (installé sur la machine) plutôt que 3.14 pour maximiser la compatibilité des wheels
  (notamment `oracledb`). Le cahier des charges impose Python 3.12+.
- **Django 5.2 LTS** retenu (LTS explicitement autorisé, écosystème DRF/simplejwt stable).
