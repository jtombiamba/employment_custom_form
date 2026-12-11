from django.db import migrations


def backfill_quest_versions(apps, schema_editor):
    Quest = apps.get_model("quests", "Quest")
    QuestVersion = apps.get_model("quests", "QuestVersion")
    Challenge = apps.get_model("quests", "Challenge")
    Playthrough = apps.get_model("quests", "Playthrough")

    for quest in Quest.objects.all():
        version = QuestVersion.objects.create(
            quest=quest,
            version_number=1,
            status="published" if quest.status == "published" else "draft",
            published_at=quest.published_at,
            share_pin=quest.share_pin if quest.status == "published" else None,
        )
        Challenge.objects.filter(quest=quest).update(quest_version=version)
        Playthrough.objects.filter(quest=quest).update(quest_version=version)


def reverse_backfill(apps, schema_editor):
    QuestVersion = apps.get_model("quests", "QuestVersion")
    QuestVersion.objects.all().delete()


class Migration(migrations.Migration):
    dependencies = [
        ("quests", "0004_questversion"),
    ]

    operations = [
        migrations.RunPython(backfill_quest_versions, reverse_backfill),
    ]
