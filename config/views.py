"""Служебные представления проекта (не относятся к приложению todo)."""

from django.db import connection
from django.db.utils import DatabaseError
from django.http import JsonResponse
from django.views.decorators.http import require_safe


@require_safe
def health_check(request):
    """Проверка живости сервиса для healthcheck (Docker, балансировщик и т.п.).

    ``GET /health`` → 200 ``{"status": "ok", "database": "ok"}``;
    если база недоступна — 503 ``{"status": "error", "database": "unavailable"}``.
    """
    try:
        connection.ensure_connection()
    except DatabaseError:
        return JsonResponse(
            {"status": "error", "database": "unavailable"}, status=503
        )
    return JsonResponse({"status": "ok", "database": "ok"})
