from django.db import migrations


def convert_audio_urls_to_keys(apps, schema_editor):
    Challenge = apps.get_model("quests", "Challenge")

    for challenge in Challenge.objects.exclude(audio_url=""):
        challenge.audio_url = f"tts/{challenge.quest_version_id}/{challenge.id}.mp3"
        challenge.save(update_fields=["audio_url"])

    for challenge in Challenge.objects.exclude(hint_audio_url=""):
        challenge.hint_audio_url = (
            f"tts/{challenge.quest_version_id}/{challenge.id}-hint.mp3"
        )
        challenge.save(update_fields=["hint_audio_url"])


class Migration(migrations.Migration):
    dependencies = [
        ("quests", "0008_challenge_show_letter_boxes_and_more"),
    ]

    operations = [
        migrations.RunPython(convert_audio_urls_to_keys, migrations.RunPython.noop),
    ]
