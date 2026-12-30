import pytest

from apps.aisettings import selectors
from apps.aisettings.models import RuntimeModelSetting


@pytest.mark.django_db
def test_selectors():
    RuntimeModelSetting.objects.create(key="text:qwen", value="a")
    RuntimeModelSetting.objects.create(key="tts:qwen", value="b", enabled=False)

    assert len(selectors.list_runtime_models()) == 2
    assert selectors.get_runtime_model("text:qwen").value == "a"
    assert selectors.get_runtime_model("missing") is None
    assert [s.key for s in selectors.list_enabled_runtime_models()] == ["text:qwen"]
