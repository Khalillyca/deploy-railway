from django.db import models


class EmailThread(models.Model):
    """
    One row per tracked email thread.
    Upserted by views.email_tracker every time webhook_server.py
    processes a new/updated message.
    """

    thread_id     = models.CharField(max_length=512, unique=True, db_index=True)
    subject       = models.TextField(blank=True, default="")
    msg_count     = models.IntegerField(default=0)
    status        = models.CharField(max_length=64, default="Open")
    summary       = models.TextField(blank=True, default="")
    department    = models.CharField(max_length=128, blank=True, default="")
    priority      = models.CharField(max_length=32, default="Medium")
    last_activity = models.CharField(max_length=64, blank=True, default="")
    participants  = models.TextField(blank=True, default="")   # comma-separated emails
    updated_at    = models.DateTimeField(auto_now=True)
    created_at    = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-updated_at"]

    def __str__(self):
        return f"[{self.status}] {self.subject[:60]} ({self.thread_id[:20]}...)"

    def participants_list(self):
        """Return participants as a Python list."""
        return [p.strip() for p in self.participants.split(",") if p.strip()]
