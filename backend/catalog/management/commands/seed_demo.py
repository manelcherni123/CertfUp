"""Données de démonstration Certi-Up (idempotent).

    python manage.py seed_demo

1. Importe le catalogue officiel TEK-UP (commande import_tekup_catalog) :
   aucune certification n'est inventée ici.
2. Crée un administrateur et deux étudiants fictifs (aucune donnée personnelle
   réelle). Mots de passe lus dans l'environnement (.env).
3. Crée des examens blancs de démonstration (contenu rédigé par l'équipe
   Certi-Up, clairement signalé comme tel).
4. Ajoute favoris et parcours, puis génère plannings, recommandations,
   tentatives et demandes via les VRAIS services (aucun résultat simulé).
"""

import os
from datetime import timedelta

from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from accounts.models import User
from catalog.models import Certification
from catalog.services import import_tekup_catalog
from exam_requests.models import DemandeExamen
from exam_requests.services import creer_demande
from exams.data.demo_mock_exams import CONSIGNES, DEMO_EXAMS
from exams.models import MockExam, TentativeExamen
from exams.serializers import MockExamWriteSerializer
from exams.services import grade, save_answers, start_attempt
from favorites.models import Favori
from journey.models import ParcoursCertification
from recommendations.services import compute_recommendations
from revision_plans.services import (
    active_planning,
    changer_statut_tache,
    enregistrer_disponibilites,
    generer_planning,
)

STUDENTS = [
    {
        "email": "etudiant1@certiup.tn",
        "first_name": "Emma",
        "last_name": "Ben Salah",
        "niveau_etude": "ing2",
        "filiere": "data_science",
        "centres_interet": "ia_data,cloud,bases_de_donnees",
        "objectifs_carriere": "Devenir data engineer sur le cloud : concevoir des pipelines de "
                              "données, des entrepôts analytiques et des tableaux de bord.",
        "competences": "Python\nSQL\npandas\nPower BI",
        "avatar_style": 2,
        "favoris": ["DP-900", "AZ-900", "DP-203"],
        "parcours": [
            {"ref": "AZ-900", "statut": "en_cours", "volume": 20, "seance": 60,
             "dispos": {0: 60, 2: 60, 5: 120}, "taches_terminees": 2},
            {"ref": "PCEP", "statut": "obtenue"},
        ],
        "tentative": {"ref": "AZ-900", "correctes": 7},
        "demande": {"ref": "AZ-900", "jours": 45,
                    "infos": "Je souhaite passer l'examen en français si possible."},
    },
    {
        "email": "etudiant2@certiup.tn",
        "first_name": "Yassine",
        "last_name": "Trabelsi",
        "niveau_etude": "ing1",
        "filiere": "genie_logiciel",
        "centres_interet": "developpement,devops,securite",
        "objectifs_carriere": "Devenir ingénieur DevOps : automatiser le déploiement "
                              "d'applications conteneurisées et sécurisées.",
        "competences": "Java\nGit\nLinux\nDocker",
        "avatar_style": 5,
        "favoris": ["PCAP", "TERRAFORM-ASSOC", "CKA"],
        "parcours": [
            {"ref": "PCEP", "statut": "en_cours", "volume": 30, "seance": 90,
             "dispos": {1: 90, 3: 90, 6: 180}, "taches_terminees": 0},
        ],
    },
]


class Command(BaseCommand):
    help = "Remplit la base avec des données de démonstration (catalogue TEK-UP réel)."

    def handle(self, *args, **options):
        report = import_tekup_catalog()
        self.stdout.write(self.style.SUCCESS(
            f"Catalogue TEK-UP : {report['total_catalogue']} certifications "
            f"({report['fiches_detaillees']} fiches détaillées)."))
        with transaction.atomic():
            admin = self._admin()
            exams = self._exams()
        self.stdout.write(f"Examens blancs : {exams}")
        for spec in STUDENTS:
            self._student(spec)
        self.stdout.write(self.style.SUCCESS("Données de démonstration prêtes."))
        self.stdout.write(f"  Administrateur : {admin.email}")
        for spec in STUDENTS:
            self.stdout.write(f"  Étudiant : {spec['email']}")

    # ------------------------------------------------------------------
    def _admin(self):
        email = os.environ.get("SEED_ADMIN_EMAIL", "admin@certiup.tn")
        admin, created = User.objects.get_or_create(
            email=email,
            defaults={"first_name": "Sami", "last_name": "Administrateur", "role": "admin",
                      "is_staff": True, "is_superuser": True},
        )
        if created:
            admin.set_password(os.environ.get("SEED_ADMIN_PASSWORD", "Admin12345!"))
            admin.save()
        return admin

    def _exams(self):
        created = 0
        for ref, spec in DEMO_EXAMS.items():
            cert = Certification.objects.filter(code=ref).first()
            if cert is None or MockExam.objects.filter(certification=cert,
                                                       titre=spec["titre"]).exists():
                continue
            payload = {**spec, "certification_id": cert.id, "consignes": CONSIGNES,
                       "est_publie": True}
            serializer = MockExamWriteSerializer(data=payload)
            serializer.is_valid(raise_exception=True)
            serializer.save()
            created += 1
        return f"{created} créé(s), {MockExam.objects.count()} au total"

    def _student(self, spec):
        password = os.environ.get("SEED_STUDENT_PASSWORD", "Etudiant12345!")
        fields = {k: spec[k] for k in ("first_name", "last_name", "niveau_etude", "filiere",
                                        "centres_interet", "objectifs_carriere", "competences",
                                        "avatar_style")}
        user, created = User.objects.get_or_create(email=spec["email"],
                                                   defaults={**fields, "role": "student"})
        if created:
            user.set_password(password)
            user.save()
        else:
            # Complete legacy demo accounts without overwriting what was edited.
            for key, value in fields.items():
                if not getattr(user, key):
                    setattr(user, key, value)
            user.save()

        for ref in spec["favoris"]:
            cert = Certification.objects.filter(code=ref, est_active=True).first()
            if cert:
                Favori.objects.get_or_create(student=user, certification=cert)

        today = timezone.localdate()
        for item in spec["parcours"]:
            cert = Certification.objects.get(code=item["ref"])
            parcours, made = ParcoursCertification.objects.get_or_create(
                student=user, certification=cert,
                defaults={"statut": item["statut"], "date_debut": today}
            )
            if item["statut"] == "obtenue":
                if parcours.statut != "obtenue":
                    parcours.statut = "obtenue"
                parcours.date_debut = parcours.date_debut if not made else today - timedelta(days=120)
                parcours.date_obtention = parcours.date_obtention or today - timedelta(days=30)
                parcours.save()
                continue
            if parcours.statut != "en_cours":
                parcours.statut = "en_cours"
            parcours.volume_horaire_estime = parcours.volume_horaire_estime or item["volume"]
            parcours.duree_seance_minutes = parcours.duree_seance_minutes or item["seance"]
            parcours.save()
            if not parcours.disponibilites.exists():
                enregistrer_disponibilites(parcours, [
                    {"jour_semaine": d, "duree_disponible_minutes": m}
                    for d, m in item["dispos"].items()
                ])
            if active_planning(parcours) is None:
                plan = generer_planning(parcours, confirmer=True)
                tasks = [t for s in plan.seances.order_by("date", "ordre")
                         for t in s.taches.order_by("ordre")]
                for task in tasks[: item["taches_terminees"]]:
                    changer_statut_tache(task, "terminee")

        tentative = spec.get("tentative")
        if tentative and not TentativeExamen.objects.filter(student=user).exists():
            exam = MockExam.objects.filter(certification__code=tentative["ref"]).first()
            if exam:
                attempt, _ = start_attempt(user, exam)
                answers = []
                for index, question in enumerate(exam.questions.prefetch_related("options")):
                    options = list(question.options.all())
                    good = [o.id for o in options if o.est_correcte]
                    bad = [o.id for o in options if not o.est_correcte][:1]
                    answers.append({"question_id": question.id,
                                    "option_ids": good if index < tentative["correctes"] else bad})
                save_answers(attempt, answers)
                grade(attempt)

        demande = spec.get("demande")
        if demande and not DemandeExamen.objects.filter(student=user).exists():
            cert = Certification.objects.get(code=demande["ref"])
            creer_demande(user, cert.id, today + timedelta(days=demande["jours"]), demande["infos"])

        compute_recommendations(user)
