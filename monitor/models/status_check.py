from django.db import models


class StatusCheck(models.Model):
    """Model representing a status check for a website."""

    website = models.ForeignKey(
        "Website", on_delete=models.CASCADE, related_name="checks"
    )
    timestamp = models.DateTimeField(auto_now_add=True, db_index=True)
    is_up = models.BooleanField()
    response_time_ms = models.IntegerField(null=True, blank=True)
    status_code = models.IntegerField(null=True, blank=True)

    class Meta:
        ordering = ["-timestamp"]
        indexes = [
            models.Index(fields=["website", "-timestamp"]),
        ]
        constraints = [
            models.CheckConstraint(
                condition=models.Q(response_time_ms__gte=0)
                | models.Q(response_time_ms__isnull=True),
                name="response_time_non_negative",
            ),
            models.CheckConstraint(
                condition=models.Q(status_code__gte=100, status_code__lte=599)
                | models.Q(status_code__isnull=True),
                name="status_code_valid_range",
            ),
        ]

    def __str__(self) -> str:
        """Returns a string representation of the status check."""
        return f"{self.website.name} - {'UP' if self.is_up else 'DOWN'} at {self.timestamp}"
