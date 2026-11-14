# Generated for planning phase — official guide extraction metadata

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
                help_text="URL du guide d'examen officiel de l'éditeur (extraction automatique).",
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
                help_text="Poids numérique du domaine (somme ≈ 100). Rempli par extraction officielle.",
                max_digits=5,
                null=True,
            ),
        ),
        migrations.AddField(
            model_name="moduleformation",
            name="niveau_confiance",
            field=models.CharField(
                choices=[
                    ("officielle", "Basée sur le guide officiel de l'éditeur"),
                    ("estimee", "Estimée à partir des compétences / fallback"),
                ],
                default="estimee",
                max_length=20,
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
