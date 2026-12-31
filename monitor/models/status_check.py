from django.db import models


class StatusCheck(models.Model):
    """Model representing a status check for a website."""
    website = models.ForeignKey("Website", on_delete=models.CASCADE, related_name='checks')
    timestamp = models.DateTimeField(auto_now_add=True, db_index=True)
    is_up = models.BooleanField()
    response_time_ms = models.IntegerField(null=True, blank=True)
    status_code = models.IntegerField(null=True, blank=True)

    class Meta:
        ordering = ['-timestamp']
        indexes = [
            models.Index(fields=['website', '-timestamp']),
        ]

    def __str__(self) -> str:
        """Returns a string representation of the status check."""
        return f"{self.website.name} - {'UP' if self.is_up else 'DOWN'} at {self.timestamp}"