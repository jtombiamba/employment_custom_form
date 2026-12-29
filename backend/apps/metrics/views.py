"""Django view exposing Prometheus metrics for the web process."""

from django.conf import settings
from django.http import Http404, HttpResponse
from django.views.decorators.http import require_GET
from prometheus_client import CONTENT_TYPE_LATEST, REGISTRY, generate_latest

from apps.metrics.collectors import BusinessMetricsCollector

_registered = False


def _ensure_collector_registered() -> None:
    """Register the DB-derived collector once, on the first scrape.

    Registration triggers a ``collect()`` (and therefore DB queries), so it is
    deferred until a real request rather than running at import/URL-load time.
    """
    global _registered
    if not _registered:
        REGISTRY.register(BusinessMetricsCollector())
        _registered = True


@require_GET
def metrics_view(request) -> HttpResponse:
    """Expose the default registry (event metrics + DB-derived collector)."""
    if not getattr(settings, "METRICS_ENABLED", True):
        raise Http404
    _ensure_collector_registered()
    return HttpResponse(generate_latest(REGISTRY), content_type=CONTENT_TYPE_LATEST)
