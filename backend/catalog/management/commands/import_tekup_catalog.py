"""Importe le catalogue officiel TEK-UP (idempotent).

    python manage.py import_tekup_catalog [--fichier chemin.json] [--garder-hors-catalogue]

Le fichier de données (catalog/data/tekup_catalog.json) fige le relevé du site
https://tek-up.de/certif/ avec ses dates de consultation : aucun scraping n'est
exécuté au chargement du catalogue.
"""

from django.core.management.base import BaseCommand

from catalog.services import import_tekup_catalog, load_catalog_file


class Command(BaseCommand):
    help = "Importe/actualise les certifications officielles TEK-UP (idempotent)."

    def add_arguments(self, parser):
        parser.add_argument("--fichier", default=None)
        parser.add_argument(
            "--garder-hors-catalogue", action="store_true",
            help="Ne pas désactiver les certifications absentes du catalogue TEK-UP.",
        )

    def handle(self, *args, **options):
        data = load_catalog_file(options["fichier"])
        report = import_tekup_catalog(data, deactivate_missing=not options["garder_hors_catalogue"])
        meta = data["meta"]
        self.stdout.write(self.style.SUCCESS(
            f"Catalogue TEK-UP importé (source {meta['source_catalogue']}, "
            f"consulté le {meta['date_consultation']})."
        ))
        for key, value in report.items():
            self.stdout.write(f"  {key}: {value}")
