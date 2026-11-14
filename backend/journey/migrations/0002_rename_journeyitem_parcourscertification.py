from django.db import migrations


class Migration(migrations.Migration):
    """Sprint 2 : l'élément de parcours devient ParcoursCertification.
    RenameModel / RenameField conservent les lignes existantes."""

    dependencies = [
        ("journey", "0001_initial"),
        ("catalog", "0002_rename_prix_valeur_indicative"),
    ]

    operations = [
        migrations.RenameModel("JourneyItem", "ParcoursCertification"),
        migrations.RenameField("parcourscertification", "ajoutee_le", "created_at"),
    ]
