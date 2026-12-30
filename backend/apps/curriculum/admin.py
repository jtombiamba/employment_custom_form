from django.contrib import admin

from apps.curriculum.models import CurriculumChunk, CurriculumDocument


@admin.register(CurriculumDocument)
class CurriculumDocumentAdmin(admin.ModelAdmin):
    list_display = ("title", "cycle", "discipline", "status", "updated_at")
    list_filter = ("cycle", "discipline", "status")
    search_fields = ("title", "source_url")


@admin.register(CurriculumChunk)
class CurriculumChunkAdmin(admin.ModelAdmin):
    list_display = ("document", "index", "cycle", "discipline")
    list_filter = ("cycle", "discipline")
