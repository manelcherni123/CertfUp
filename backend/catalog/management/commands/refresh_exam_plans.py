"""python manage.py refresh_exam_plans [--code CODE] [--force] [--only-missing]"""
from django.core.management.base import BaseCommand
from catalog.models import Certification
from catalog.plan_extractor import ensure_plan_for_certification


class Command(BaseCommand):
    help = "Extrait / rafraîchit modules et poids (IA + guide officiel ou fallback)."

    def add_arguments(self, parser):
        parser.add_argument("--code", type=str)
        parser.add_argument("--force", action="store_true")
        parser.add_argument("--only-missing", action="store_true")
        parser.add_argument("--remplacer", action="store_true",
                            help="Remplace aussi un programme saisi par l'admin / importé.")

    def handle(self, *args, **options):
        qs = Certification.objects.filter(est_active=True).order_by("code")
        if options["code"]:
            qs = qs.filter(code__iexact=options["code"])
        ok = fail = skip = 0
        for cert in qs.iterator():
            if options["only_missing"] and cert.modules.filter(
                niveau_confiance="officielle"
            ).exists():
                skip += 1
                continue
            try:
                report = ensure_plan_for_certification(
                    cert, force=options["force"], remplacer=options["remplacer"])
                self.stdout.write(self.style.SUCCESS(
                    f"{cert.code}: {report.get('status')} confiance={report.get('confiance')} "
                    f"modules={report.get('nb_modules')} errors={report.get('errors')}"
                ))
                ok += 1
            except Exception as exc:
                self.stderr.write(self.style.ERROR(f"{cert.code}: {exc}"))
                fail += 1
        self.stdout.write(f"Terminé — ok={ok} fail={fail} skip={skip}")
