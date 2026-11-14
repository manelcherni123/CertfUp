import django_filters

from .models import Certification


class CertificationFilter(django_filters.FilterSet):
    domaine = django_filters.CharFilter(field_name="domaine", lookup_expr="exact")
    sous_domaine = django_filters.CharFilter(field_name="sous_domaine", lookup_expr="iexact")
    niveau = django_filters.CharFilter(field_name="niveau", lookup_expr="exact")
    fournisseur = django_filters.CharFilter(field_name="fournisseur", lookup_expr="iexact")
    incluse_bourse = django_filters.BooleanFilter(field_name="incluse_bourse")
    incluse_frais_tekup = django_filters.BooleanFilter(field_name="incluse_frais_tekup")
    statut_verification = django_filters.CharFilter(field_name="statut_verification")
    a_examen_blanc = django_filters.BooleanFilter(method="filter_a_examen_blanc")
    a_programme = django_filters.BooleanFilter(method="filter_a_programme")

    class Meta:
        model = Certification
        fields = [
            "domaine", "sous_domaine", "niveau", "fournisseur", "incluse_bourse",
            "incluse_frais_tekup", "statut_verification",
        ]

    def filter_a_examen_blanc(self, queryset, name, value):
        return queryset.filter(nb_examens_blancs__gt=0) if value else queryset.exclude(
            nb_examens_blancs__gt=0
        )

    def filter_a_programme(self, queryset, name, value):
        return queryset.filter(nb_modules__gt=0) if value else queryset.filter(nb_modules=0)
