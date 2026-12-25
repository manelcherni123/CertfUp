from rest_framework import serializers

from .models import PlanningRevision, SeanceRevision, TacheRevision

STATUT_LABELS = {"a_faire": "À faire", "en_cours": "En cours", "terminee": "Terminée",
                 "en_retard": "En retard"}


class TacheSerializer(serializers.ModelSerializer):
    statut_affiche = serializers.CharField(read_only=True)
    statut_label = serializers.SerializerMethodField()
    type_label = serializers.CharField(source="get_type_tache_display", read_only=True)
    module_titre = serializers.SerializerMethodField()
    chapitre_titre = serializers.SerializerMethodField()
    certification = serializers.SerializerMethodField()
    seance_id = serializers.IntegerField(read_only=True)
    parcours_id = serializers.SerializerMethodField()
    examen_id = serializers.SerializerMethodField()

    class Meta:
        model = TacheRevision
        fields = [
            "id", "titre", "description", "type_tache", "type_label", "statut",
            "statut_affiche", "statut_label", "date_prevue", "duree_estimee",
            "date_realisation", "ordre", "module", "module_titre", "chapitre",
            "chapitre_titre", "certification", "seance_id", "parcours_id", "examen_id",
            "reportee_de",
        ]

    def get_statut_label(self, obj):
        return STATUT_LABELS[obj.statut_affiche]

    def get_module_titre(self, obj):
        return obj.module.titre if obj.module_id and obj.module else None

    def get_chapitre_titre(self, obj):
        return obj.chapitre.titre if obj.chapitre_id and obj.chapitre else None

    def get_certification(self, obj):
        return {"id": obj.certification_id, "code": obj.certification.code,
                "nom": obj.certification.nom, "fournisseur": obj.certification.fournisseur,
                "domaine": obj.certification.domaine}

    def get_parcours_id(self, obj):
        return obj.seance.planning.parcours_certification_id

    def get_examen_id(self, obj):
        if obj.unite_cle.startswith("examen:"):
            return int(obj.unite_cle.split(":", 1)[1])
        return None


class TacheStatutSerializer(serializers.Serializer):
    statut = serializers.ChoiceField(choices=["a_faire", "en_cours", "terminee"])


class SeanceSerializer(serializers.ModelSerializer):
    taches = TacheSerializer(many=True, read_only=True)
    jour_semaine = serializers.SerializerMethodField()
    minutes_terminees = serializers.SerializerMethodField()

    class Meta:
        model = SeanceRevision
        fields = ["id", "date", "jour_semaine", "titre", "description", "duree_estimee",
                  "ordre", "minutes_terminees", "taches"]

    def get_jour_semaine(self, obj):
        return obj.date.weekday()

    def get_minutes_terminees(self, obj):
        return sum(t.duree_estimee for t in obj.taches.all() if t.statut == "terminee")


class PlanningSerializer(serializers.ModelSerializer):
    seances = SeanceSerializer(many=True, read_only=True)
    source_volume_label = serializers.CharField(source="get_source_volume_display", read_only=True)
    certification = serializers.SerializerMethodField()
    statistiques = serializers.SerializerMethodField()

    class Meta:
        model = PlanningRevision
        fields = [
            "id", "version", "statut", "motif", "date_generation", "date_debut",
            "date_fin_estimee", "volume_total_minutes", "source_volume", "source_volume_label",
            "parametres", "avertissements", "certification", "statistiques", "seances",
            "parcours_certification",
        ]

    def get_certification(self, obj):
        cert = obj.parcours_certification.certification
        return {"id": cert.id, "code": cert.code, "nom": cert.nom,
                "fournisseur": cert.fournisseur, "domaine": cert.domaine,
                "code_examen": cert.code_examen}

    def get_statistiques(self, obj):
        tasks = [t for s in obj.seances.all() for t in s.taches.all()]
        counts = {"a_faire": 0, "en_cours": 0, "terminee": 0, "en_retard": 0}
        for task in tasks:
            counts[task.statut_affiche] += 1
        return {"taches": len(tasks), "seances": len(obj.seances.all()), **counts,
                "minutes_planifiees": sum(t.duree_estimee for t in tasks)}
