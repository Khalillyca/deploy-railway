import json
import logging

from django.http import HttpResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods

from .models import EmailThread

log = logging.getLogger(__name__)


@csrf_exempt
@require_http_methods(["GET", "POST"])
def email_tracker(request):
    """
    Two callers hit this endpoint:

    1. Microsoft Graph — GET with ?validationToken=xyz
       → echo it back as plain text (one-time subscription handshake)

    2. webhook_server.py (Flask, runs locally) — POST with JSON body:
       {
           "thread_id":   "AAMk...",
           "subject":     "Re: Invoice #1234",
           "msg_count":   3,
           "status":      "Pending Reply",
           "summary":     "...",
           "department":  "Finance",
           "priority":    "High",
           "last_activity": "2026-05-05T10:30:00Z",
           "participants": ["a@x.com", "b@y.com"]
       }
       → upsert into EmailThread table, return 200 ok
    """

    # ── Case 1: Microsoft Graph validation handshake ──────────────── #
    token = request.GET.get("validationToken")
    if token:
        log.info("[VALIDATION] Returning validation token to Microsoft Graph.")
        return HttpResponse(token, content_type="text/plain", status=200)

    # ── Case 2: POST from webhook_server.py ───────────────────────── #
    if request.method == "POST":
        try:
            body = request.body.decode("utf-8")
            data = json.loads(body)
        except (json.JSONDecodeError, UnicodeDecodeError) as e:
            log.warning("[EMAIL_TRACKER] Invalid JSON body: %s", e)
            return HttpResponse("bad request", status=400)

        thread_id = data.get("thread_id", "").strip()
        if not thread_id:
            log.warning("[EMAIL_TRACKER] Missing thread_id in payload.")
            return HttpResponse("missing thread_id", status=400)

        participants = data.get("participants", [])
        if isinstance(participants, list):
            participants_str = ",".join(participants)
        else:
            participants_str = str(participants)

        # Upsert — update if exists, create if new
        obj, created = EmailThread.objects.update_or_create(
            thread_id=thread_id,
            defaults={
                "subject":       data.get("subject", ""),
                "msg_count":     int(data.get("msg_count", 0)),
                "status":        data.get("status", "Open"),
                "summary":       data.get("summary", ""),
                "department":    data.get("department", ""),
                "priority":      data.get("priority", "Medium"),
                "last_activity": data.get("last_activity", ""),
                "participants":  participants_str,
            },
        )

        action = "created" if created else "updated"
        log.info(
            "[EMAIL_TRACKER] Thread %s — %s | status=%s | priority=%s | msgs=%s",
            thread_id[:30], action,
            data.get("status"), data.get("priority"), data.get("msg_count"),
        )
        return HttpResponse("ok", status=200)

    # ── GET with no validationToken (health probe) ────────────────── #
    return HttpResponse("ok", status=200)
