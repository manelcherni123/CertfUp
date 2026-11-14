from django.db import migrations


class Migration(migrations.Migration):
    """Sprint 2 : le prix devient une « valeur indicative » (jamais un montant
    demandé à l'étudiant). RenameField conserve les données existantes."""

    dependencies = [("catalog", "0001_initial")]

    operations = [
        migrations.RenameField("certification", "prix", "valeur_indicative"),
    ]
