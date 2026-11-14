"""Permissions du catalogue.

Lecture : tout utilisateur authentifié (les étudiants ne voient que les
certifications actives, filtrage appliqué dans les vues).
Écriture : rôle administrateur uniquement (contrôle côté serveur).
"""

from accounts.permissions import IsAdminRole  # noqa: F401  (réexport)
