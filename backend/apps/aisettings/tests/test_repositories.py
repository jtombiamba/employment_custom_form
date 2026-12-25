import pytest

from apps.aisettings import repositories
from apps.aisettings.models import RuntimeModelSetting
from apps.aisettings.selectors import get_runtime_model


@pytest.mark.django_db
class TestRepositories:
    def test_save_creates_row_and_mirrors(self, kv):
        setting = repositories.save_runtime_model(
            key="text:qwen", value="qwen-flash", store=kv
        )
        assert setting.pk is not None
        assert kv.data["text:qwen"] == "qwen-flash"
        assert RuntimeModelSetting.objects.count() == 1

    def test_save_disabled_does_not_mirror(self, kv):
        repositories.save_runtime_model(
            key="text:qwen", value="qwen-flash", enabled=False, store=kv
        )
        assert "text:qwen" not in kv.data
        assert get_runtime_model("text:qwen").enabled is False

    def test_save_updates_existing_row(self, kv):
        repositories.save_runtime_model(key="text:qwen", value="a", store=kv)
        repositories.save_runtime_model(key="text:qwen", value="b", store=kv)
        assert RuntimeModelSetting.objects.count() == 1
        assert get_runtime_model("text:qwen").value == "b"
        assert kv.data["text:qwen"] == "b"

    def test_delete_removes_row_and_redis(self, kv):
        repositories.save_runtime_model(key="text:qwen", value="a", store=kv)
        repositories.delete_runtime_model("text:qwen", store=kv)
        assert RuntimeModelSetting.objects.count() == 0
        assert "text:qwen" not in kv.data

    def test_sync_pushes_enabled_rows_only(self, kv):
        repositories.save_runtime_model(key="text:qwen", value="a", store=kv)
        repositories.save_runtime_model(
            key="tts:qwen", value="b", enabled=False, store=kv
        )
        kv.data.clear()
        repositories.sync_runtime_models_to_redis(store=kv)
        assert kv.data == {"text:qwen": "a"}
