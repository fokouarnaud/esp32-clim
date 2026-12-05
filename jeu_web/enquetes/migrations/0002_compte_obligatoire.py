"""G19 : jouer exige un compte. Les manches et examens de visiteurs (sans compte) sont supprimés,
puis le compte devient obligatoire et le champ « visiteur » disparaît."""
import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models


def supprimer_parties_de_visiteurs(apps, schema_editor):
    apps.get_model("enquetes", "Manche").objects.filter(utilisateur__isnull=True).delete()
    apps.get_model("enquetes", "Examen").objects.filter(utilisateur__isnull=True).delete()


class Migration(migrations.Migration):
    dependencies = [
        ("enquetes", "0001_initial"),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.RunPython(supprimer_parties_de_visiteurs, migrations.RunPython.noop),
        migrations.RemoveField(model_name="manche", name="visiteur"),
        migrations.RemoveField(model_name="examen", name="visiteur"),
        migrations.AlterField(
            model_name="manche", name="utilisateur",
            field=models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, to=settings.AUTH_USER_MODEL),
        ),
        migrations.AlterField(
            model_name="examen", name="utilisateur",
            field=models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, to=settings.AUTH_USER_MODEL),
        ),
    ]
