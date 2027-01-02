from __future__ import annotations

from typing import TYPE_CHECKING

from django.contrib.auth.models import User
from django.db import models

if TYPE_CHECKING:
    from .status_check import StatusCheck
# Create your models here.


class Website(models.Model):
    """Model representing a website to be monitored."""

    owner = models.ForeignKey(User, on_delete=models.CASCADE, related_name="websites")
    name = models.CharField(max_length=100)
    url = models.URLField(max_length=200)
    created_at = models.DateTimeField(auto_now_add=True)
    is_paused = models.BooleanField(default=False)
    timer = models.PositiveBigIntegerField(
        default=60, help_text="Time interval in seconds between checks."
    )

    def __str__(self) -> str:
        return self.name

    def uptime_percentage(self) -> float | None:
        """Calculate uptime using database annotations."""

        if self.total_checks == 0:
            return None

        return round(
            (self.up_checks / self.total_checks) * 100,
            2,
        )

    def latest_check(self) -> StatusCheck | None:
        """Returns the latest status check for the website."""
        return self.checks.first()

    class Meta:
        ordering = ["-created_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["owner", "url"], name="unique_website_per_user"
            ),
            models.CheckConstraint(
                condition=models.Q(timer__gte=5, timer__lte=10800),
                name="timer_range_constraint",
            ),
        ]
