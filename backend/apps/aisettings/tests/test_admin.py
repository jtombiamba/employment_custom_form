import pytest
from django.contrib.admin.sites import AdminSite

from apps.aisettings.admin import RuntimeModelSettingAdmin
from apps.aisettings.models import RuntimeModelSetting


class _Store:
    def __init__(self):
        self.data = {}

    def set(self, name, value):
        self.data[name] = value

    def delete(self, name):
        self.data.pop(name, None)


@pytest.fixture
def store(monkeypatch):
    store = _Store()
    monkeypatch.setattr("apps.aisettings.repositories.get_runtime_store", lambda: store)
    return store


@pytest.fixture
def admin():
    return RuntimeModelSettingAdmin(RuntimeModelSetting, AdminSite())


@pytest.mark.django_db
def test_save_model_persists_and_mirrors(admin, store):
    obj = RuntimeModelSetting(key="text:qwen", value="qwen-flash")
    admin.save_model(request=None, obj=obj, form=None, change=False)

    assert obj.pk is not None
    assert store.data == {"text:qwen": "qwen-flash"}
    assert RuntimeModelSetting.objects.get(key="text:qwen").value == "qwen-flash"


@pytest.mark.django_db
def test_delete_model_removes_row_and_redis(admin, store):
    obj = RuntimeModelSetting.objects.create(key="text:qwen", value="qwen-flash")
    store.data["text:qwen"] = "qwen-flash"

    admin.delete_model(request=None, obj=obj)

    assert RuntimeModelSetting.objects.count() == 0
    assert store.data == {}
