import django.db.models.deletion
from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("quests", "0005_backfill_quest_versions"),
    ]

    operations = [
        migrations.RemoveField(
            model_name="quest",
            name="share_pin",
        ),
        migrations.RemoveField(
            model_name="challenge",
            name="quest",
        ),
        migrations.AlterField(
            model_name="challenge",
            name="quest_version",
            field=models.ForeignKey(
                db_column="quest_version_id",
                on_delete=django.db.models.deletion.CASCADE,
                related_name="challenges",
                to="quests.questversion",
            ),
        ),
    ]
