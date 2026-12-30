import pytest

from apps.quests import repositories, selectors
from apps.quests.models import Challenge, Quest, QuestVersion


@pytest.fixture
def version(user):
    quest = Quest.objects.create(owner=user, title="Audio status")
    return QuestVersion.objects.create(quest=quest)


def make_challenge(version, **kwargs):
    defaults = {
        "order_index": 0,
        "input_type": "number_pad",
        "display_text": "1 + 1 = ?",
        "expected_answer": "2",
    }
    defaults.update(kwargs)
    return Challenge.objects.create(quest_version=version, **defaults)


@pytest.mark.django_db
class TestAudioStatus:
    def test_defaults_to_pending(self, version):
        assert make_challenge(version).audio_status == "pending"

    def test_update_challenge_audio_sets_fields(self, version):
        challenge = make_challenge(version)
        updated = repositories.update_challenge_audio(
            challenge.id,
            audio_url="tts/x.mp3",
            hint_audio_url="tts/x-hint.mp3",
            audio_status="ready",
        )
        assert updated == 1
        challenge.refresh_from_db()
        assert challenge.audio_url == "tts/x.mp3"
        assert challenge.hint_audio_url == "tts/x-hint.mp3"
        assert challenge.audio_status == "ready"

    def test_update_challenge_audio_ignores_none(self, version):
        challenge = make_challenge(version, audio_url="existing.mp3")
        updated = repositories.update_challenge_audio(
            challenge.id, audio_status="failed"
        )
        assert updated == 1
        challenge.refresh_from_db()
        assert challenge.audio_url == "existing.mp3"
        assert challenge.audio_status == "failed"

    def test_version_has_pending_audio(self, version):
        make_challenge(version, audio_status="ready")
        make_challenge(version, audio_status="pending")
        assert selectors.version_has_pending_audio(version.id) is True

    def test_version_has_no_pending_audio(self, version):
        make_challenge(version, audio_status="ready")
        assert selectors.version_has_pending_audio(version.id) is False

    def test_get_audio_status_counts(self, version):
        make_challenge(version, audio_status="ready")
        make_challenge(version, audio_status="ready")
        make_challenge(version, audio_status="failed")
        make_challenge(version, audio_status="pending")
        assert selectors.get_audio_status_counts(version.id) == {
            "pending": 1,
            "ready": 2,
            "skipped": 0,
            "failed": 1,
            "total": 4,
        }

    def test_get_quest_version_for_notify(self, version, user):
        fetched = selectors.get_quest_version_for_notify(version.id)
        assert fetched.id == version.id
        assert fetched.quest.owner.email == user.email
