"""Agrégations plateforme du tableau de bord administrateur (US19).

Toutes les valeurs proviennent de requêtes SQL agrégées sur les modèles réels.
Aucune statistique n'est simulée ; les limites du schéma sont documentées dans
la réponse afin que l'interface les affiche honnêtement.
"""

from django.db.models import Avg, Count, Max, Min, Q
from django.utils import timezone

from accounts.models import User
from catalog.models import Certification
from exam_requests.models import STATUTS_DEMANDE, STATUTS_OUVERTS, DemandeExamen
from exams.models import TentativeExamen
from journey.models import STATUTS as STATUTS_PARCOURS, ParcoursCertification
from notifications.models import Notification


def _pct(part, total):
    return round(part / total * 100, 1) if total else 0.0


def _round(value, digits=1):
    return round(float(value), digits) if value is not None else None


def _students_rows():
    return list(
        User.objects.filter(role="student")
        .order_by("first_name", "last_name", "id")
        .values("id", "email", "first_name", "last_name", "date_joined",
                "niveau_etude", "filiere", "is_active")
    )


def _parcours_by_student():
    rows = (
        ParcoursCertification.objects.values("student_id")
        .annotate(
            total=Count("id"),
            obtenues=Count("id", filter=Q(statut="obtenue")),
            en_cours=Count("id", filter=Q(statut="en_cours")),
            abandonnees=Count("id", filter=Q(statut="abandonnee")),
        )
    )
    return {r["student_id"]: r for r in rows}


def _exam_by_student():
    rows = (
        TentativeExamen.objects.exclude(statut="en_cours")
        .values("student_id")
        .annotate(
            completes=Count("id"),
            reussies=Count("id", filter=Q(statut="reussi")),
            moyenne=Avg("pourcentage"),
            meilleur=Max("pourcentage"),
        )
    )
    return {r["student_id"]: r for r in rows}


def _certification_stats():
    by_cert = {
        r["certification_id"]: r
        for r in ParcoursCertification.objects.values("certification_id").annotate(
            total=Count("id"),
            obtenues=Count("id", filter=Q(statut="obtenue")),
            en_cours=Count("id", filter=Q(statut="en_cours")),
            abandonnees=Count("id", filter=Q(statut="abandonnee")),
        )
    }
    items = []
    for cert in Certification.objects.order_by("nom", "id"):
        agg = by_cert.get(cert.id, {})
        total = agg.get("total", 0)
        obtenues = agg.get("obtenues", 0)
        items.append({
            "id": cert.id,
            "code": cert.code,
            "nom": cert.nom,
            "fournisseur": cert.fournisseur,
            "est_active": cert.est_active,
            "total_etudiants": total,
            "obtenues": obtenues,
            "en_cours": agg.get("en_cours", 0),
            "abandonnees": agg.get("abandonnees", 0),
            "taux_reussite": _pct(obtenues, total),
        })
    total_parcours = sum(i["total_etudiants"] for i in items)
    distribution = []
    for code, label in STATUTS_PARCOURS:
        count = sum(i[{"obtenue": "obtenues", "en_cours": "en_cours", "abandonnee": "abandonnees"}[code]] for i in items)
        distribution.append({
            "statut": code, "label": label, "count": count,
            "pourcentage": _pct(count, total_parcours),
        })
    popular = sorted(items, key=lambda i: (-i["total_etudiants"], i["nom"]))
    return {
        "total": len(items),
        "actives": sum(1 for i in items if i["est_active"]),
        "inactives": sum(1 for i in items if not i["est_active"]),
        "status_distribution": distribution,
        "par_certification": items,
        "plus_populaires": popular[:5],
        "moins_populaires": popular[-5:][::-1],
        "obtenues_vs_en_cours": [
            i for i in sorted(popular, key=lambda x: (-x["total_etudiants"], x["nom"]))[:8]
            if i["total_etudiants"] > 0
        ],
        "definition_taux_reussite": "Certifications obtenues / étudiants inscrits dans le parcours",
    }


def _exam_stats(student_ids, exam_by_student):
    done = TentativeExamen.objects.exclude(statut="en_cours")
    agg = done.aggregate(
        total=Count("id"),
        reussies=Count("id", filter=Q(statut="reussi")),
        non_reussies=Count("id", filter=Q(statut="non_reussi")),
    )
    scores = [float(v) for v in done.exclude(pourcentage__isnull=True).values_list("pourcentage", flat=True)]
    passed_ids = set(done.filter(statut="reussi").values_list("student_id", flat=True))
    failed_ids = set(done.filter(statut="non_reussi").values_list("student_id", flat=True))
    notes = sorted(set(done.values_list("note_reussite", flat=True)))
    completed_student_ids = set(exam_by_student.keys())

    return {
        "tentatives_terminees": agg["total"],
        "tentatives_en_cours": TentativeExamen.objects.filter(statut="en_cours").count(),
        "tentatives_reussies": agg["reussies"],
        "tentatives_non_reussies": agg["non_reussies"],
        "taux_reussite_tentatives": _pct(agg["reussies"], agg["total"]),
        "taux_echec_tentatives": _pct(agg["non_reussies"], agg["total"]),
        "etudiants_ayant_reussi_au_moins_un_examen": len(passed_ids),
        "etudiants_n_ayant_jamais_reussi": len(student_ids - passed_ids),
        "etudiants_ayant_echoue_au_moins_un_examen": len(failed_ids),
        "etudiants_ayant_echoue_sans_jamais_reussir": len(failed_ids - passed_ids),
        "etudiants_avec_examen_termine": len(completed_student_ids),
        "etudiants_sans_examen_termine": len(student_ids - completed_student_ids),
        "moyenne_pourcentage": round(sum(scores) / len(scores), 1) if scores else None,
        "meilleur_pourcentage": round(max(scores), 1) if scores else None,
        "plus_bas_pourcentage": round(min(scores), 1) if scores else None,
        "notes_reussite_configurees": notes,
        "base_evaluation": (
            "Le statut reussi / non_reussi est calcule par le moteur d'examen "
            "en comparant le pourcentage obtenu a la note de reussite configuree "
            "sur chaque tentative (exams/services.py)."
        ),
    }


def _students_stats(rows, parcours_by_student, exam_by_student, pending_exam_students):
    table = []
    for u in rows:
        p = parcours_by_student.get(u["id"], {})
        e = exam_by_student.get(u["id"], {})
        total = p.get("total", 0)
        obtenues = p.get("obtenues", 0)
        table.append({
            "id": u["id"],
            "nom": u["first_name"] or u["email"],
            "prenom": u["last_name"],
            "full_name": f"{u['first_name']} {u['last_name']}".strip() or u["email"],
            "email": u["email"],
            "niveau_etude": u["niveau_etude"],
            "filiere": u["filiere"],
            "actif": u["is_active"],
            "date_inscription": u["date_joined"].isoformat(),
            "total_certifications": total,
            "certifications_obtenues": obtenues,
            "certifications_en_cours": p.get("en_cours", 0),
            "certifications_abandonnees": p.get("abandonnees", 0),
            "progression_pourcentage": _pct(obtenues, total),
            "examens_termines": e.get("completes", 0),
            "examens_reussis": e.get("reussies", 0),
            "moyenne_examens": _round(e.get("moyenne")),
            "meilleur_examen": _round(e.get("meilleur")),
            "demande_examen_en_attente": u["id"] in pending_exam_students,
        })
    with_parcours = [r for r in table if r["total_certifications"] > 0]
    best = sorted(with_parcours, key=lambda r: (-r["progression_pourcentage"],
                                                -r["certifications_obtenues"], r["full_name"]))[:5]
    return {
        "total_inscrits": len(table),
        "actifs": sum(1 for r in table if r["actif"]),
        "avec_certification_obtenue": sum(1 for r in table if r["certifications_obtenues"] > 0),
        "sans_certification_obtenue": sum(1 for r in table if r["certifications_obtenues"] == 0),
        "en_cours_de_certification": sum(1 for r in table if r["certifications_en_cours"] > 0),
        "avec_examen_termine": sum(1 for r in table if r["examens_termines"] > 0),
        "avec_demande_certification_en_attente": sum(1 for r in table if r["certifications_en_cours"] > 0),
        "avec_demande_examen_en_attente": len(pending_exam_students),
        "meilleures_progressions": best,
        "performance_table": table,
    }


def _requests_stats():
    parcours_agg = ParcoursCertification.objects.aggregate(
        total=Count("id"),
        **{code: Count("id", filter=Q(statut=code)) for code, _label in STATUTS_PARCOURS},
    )
    demande_agg = DemandeExamen.objects.aggregate(
        total=Count("id"),
        en_attente=Count("id", filter=Q(statut__in=STATUTS_OUVERTS)),
        **{f"statut_{code}": Count("id", filter=Q(statut=code)) for code, _label in STATUTS_DEMANDE},
    )
    parcours_distribution = [
        {"statut": code, "label": label, "count": parcours_agg[code],
         "pourcentage": _pct(parcours_agg[code], parcours_agg["total"])}
        for code, label in STATUTS_PARCOURS
    ]
    demande_distribution = [
        {"statut": code, "label": label, "count": demande_agg[f"statut_{code}"],
         "pourcentage": _pct(demande_agg[f"statut_{code}"], demande_agg["total"])}
        for code, label in STATUTS_DEMANDE
    ]
    return {
        "certifications": {
            "total": parcours_agg["total"],
            "en_attente": parcours_agg["en_cours"],
            "acceptee": parcours_agg["obtenue"],
            "refusee": parcours_agg["abandonnee"],
            "distribution": parcours_distribution,
        },
        "examens": {
            "total": demande_agg["total"],
            "en_attente": demande_agg["en_attente"],
            "acceptee": demande_agg["statut_acceptee"],
            "refusee": demande_agg["statut_refusee"],
            "distribution": demande_distribution,
        },
    }


def calculer_statistiques_admin():
    rows = _students_rows()
    student_ids = {r["id"] for r in rows}
    parcours_by_student = _parcours_by_student()
    exam_by_student = _exam_by_student()
    pending_exam_students = set(
        DemandeExamen.objects.filter(statut__in=STATUTS_OUVERTS).values_list("student_id", flat=True)
    )
    certs = _certification_stats()
    exams = _exam_stats(student_ids, exam_by_student)
    students = _students_stats(rows, parcours_by_student, exam_by_student, pending_exam_students)
    requests = _requests_stats()

    cert_agg = DemandeExamen.objects.aggregate(total=Count("id"))
    general = {
        "total_students": len(rows),
        "active_students": students["actifs"],
        "total_certifications": certs["total"],
        "active_certifications": certs["actives"],
        "inactive_certifications": certs["inactives"],
        "total_certification_requests": requests["certifications"]["total"],
        "total_exam_requests": cert_agg["total"],
        "completed_mock_exams": exams["tentatives_terminees"],
        "unread_admin_notifications": Notification.objects.filter(
            audience="admin", lue=False
        ).count(),
    }
    return {
        "generated_at": timezone.now().isoformat(),
        "general": general,
        "certifications": certs,
        "examens": exams,
        "etudiants": students,
        "demandes": requests,
        "limitations": [
            "« Étudiants actifs » correspond au champ is_active du compte (compte activé), "
            "le projet ne conserve pas de date de dernière connexion exploitable.",
            "Le projet ne possède pas de modèle distinct de demande de certification : "
            "les « demandes de certification » sont les parcours (ParcoursCertification), "
            "dont le statut en_cours correspond aux demandes en attente, obtenue aux "
            "certifications validées et abandonnee aux parcours abandonnés.",
            "Le taux de réussite par certification est calculé comme obtenues / étudiants "
            "inscrits ; il n'est affiché que lorsqu'au moins un étudiant est inscrit.",
        ],
    }
