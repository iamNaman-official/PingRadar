from __future__ import annotations

from typing import TYPE_CHECKING

from django.contrib.auth.models import User
from django.db import models

if TYPE_CHECKING:
    from .status_check import StatusCheck
# Create your models here.

class Website(models.Model):
    """Model representing a website to be monitored."""
    owner = models.ForeignKey(User, on_delete=models.CASCADE, related_name='websites')
    name = models.CharField(max_length=100)
    url = models.URLField(max_length=200)
    created_at = models.DateTimeField(auto_now_add=True)
    is_paused = models.BooleanField(default=False)
    timer = models.PositiveBigIntegerField(default=60, help_text="Time interval in seconds between checks.")

    def __str__(self) -> str:
        return self.name

    def uptime_percentage(self) -> float | None:
        """Calculates the uptime percentage based on the status checks."""
        total_checks = self.checks.count()
        if total_checks == 0:
            return None
        up_checks = self.checks.filter(is_up=True).count()
        return round(((up_checks / total_checks) * 100), 2)

    def latest_check(self) -> StatusCheck | None:
        """Returns the latest status check for the website."""
        return self.checks.first()

    def response_time_history(self, limit: int = 20) -> dict[str, list]:
        """Returns response time history for charts."""
        checks = list(self.checks.all()[:limit])
        checks.reverse()

        return {
            "labels": [
                check.timestamp.strftime("%H:%M:%S")
                for check in checks
            ],
            "response_times": [
                check.response_time_ms
                for check in checks
            ],
        }

    class Meta:
        ordering = ['-created_at']
        constraints = [
            models.UniqueConstraint(fields=['owner', 'url'], name='unique_website_per_user')
        ]