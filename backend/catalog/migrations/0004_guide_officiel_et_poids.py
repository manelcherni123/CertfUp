from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("catalog", "0003_sprint2_catalogue_detaille"),
    ]

    operations = [
        migrations.AddField(
            model_name="certification",
            name="guide_officiel_url",
            field=models.URLField(
                blank=True,
                help_text="Lien du guide d'examen officiel (domaine éditeur). L'admin colle seulement l'URL.",
                max_length=500,
                null=True,
            ),
        ),
        migrations.AddField(
            model_name="moduleformation",
            name="poids_pourcent",
            field=models.DecimalField(
                blank=True,
                decimal_places=2,
                help_text="Poids numérique (0–100) extrait du guide, utilisé pour le calcul des durées.",
                max_digits=5,
                null=True,
            ),
        ),
        migrations.AddField(
            model_name="moduleformation",
            name="niveau_confiance",
            field=models.CharField(
                blank=True,
                help_text="officielle | estimee — provenance du plan de modules.",
                max_length=20,
                null=True,
            ),
        ),
        migrations.AddField(
            model_name="moduleformation",
            name="version_guide",
            field=models.CharField(blank=True, max_length=80, null=True),
        ),
        migrations.AddField(
            model_name="moduleformation",
            name="date_recuperation",
            field=models.DateTimeField(blank=True, null=True),
        ),
    ]
