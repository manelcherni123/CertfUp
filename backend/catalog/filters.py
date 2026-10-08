import django_filters

from .models import Certification


class CertificationFilter(django_filters.FilterSet):
    domaine = django_filters.CharFilter(field_name="domaine", lookup_expr="exact")
    niveau = django_filters.CharFilter(field_name="niveau", lookup_expr="exact")
    fournisseur = django_filters.CharFilter(
        field_name="fournisseur", lookup_expr="iexact"
    )
    incluse_bourse = django_filters.BooleanFilter(field_name="incluse_bourse")

    class Meta:
        model = Certification
        fields = ["domaine", "niveau", "fournisseur", "incluse_bourse"]
