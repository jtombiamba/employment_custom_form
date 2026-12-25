"""Django admin for runtime AI model overrides.

Saving or deleting a row mirrors the change to Redis through the repository so
workers pick it up without a redeploy. The ``value`` field shows the current
env-var default so operators know what they are overriding.
"""

from django import forms
from django.conf import settings
from django.contrib import admin

from apps.aisettings import repositories
from apps.aisettings.models import MODEL_DEFAULT_SETTINGS, RuntimeModelSetting


class RuntimeModelSettingForm(forms.ModelForm):
    class Meta:
        model = RuntimeModelSetting
        fields = ("key", "value", "enabled")

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        key = self.instance.key
        default_attr = MODEL_DEFAULT_SETTINGS.get(key)
        default = getattr(settings, default_attr, "") if default_attr else ""
        self.fields["value"].help_text = (
            f"Défaut d'environnement : {default or '—'} (utilisé si désactivé "
            "ou si cette entrée est supprimée)."
        )


@admin.register(RuntimeModelSetting)
class RuntimeModelSettingAdmin(admin.ModelAdmin):
    list_display = ("key", "value", "enabled", "updated_at")
    list_filter = ("enabled",)
    search_fields = ("key", "value")
    readonly_fields = ("created_at", "updated_at")
    form = RuntimeModelSettingForm

    def save_model(self, request, obj, form, change):
        setting = repositories.save_runtime_model(
            key=obj.key, value=obj.value, enabled=obj.enabled
        )
        obj.pk = setting.pk

    def delete_model(self, request, obj):
        repositories.delete_runtime_model(obj.key)

    def delete_queryset(self, request, queryset):
        for obj in queryset:
            repositories.delete_runtime_model(obj.key)
