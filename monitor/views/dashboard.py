from django.contrib.auth.decorators import login_required
from django.db.models import Prefetch
from django.shortcuts import render

from monitor.models import StatusCheck, Website


@login_required
def dashboard(request):
    """Dashboard view for logged-in users."""
    websites = Website.objects.filter(owner=request.user)
    total_sites = websites.count()
    active_sites = websites.filter(is_paused=False).count()
    paused_sites = websites.filter(is_paused=True).count()

    down_sites = 0

    active_websites = websites.filter(is_paused=False).prefetch_related(
        Prefetch(
            'checks',
            queryset=StatusCheck.objects.order_by('-timestamp')[:1],
            to_attr='latest_checks',
        ),
    )

    for site in active_websites:
        if site.latest_checks and not site.latest_checks[0].is_up:
            down_sites += 1

    context = {
        "websites": websites,
        "total_sites": total_sites,
        "active_sites": active_sites,
        "paused_sites": paused_sites,
        "down_sites": down_sites,
    }
    return render(request, "monitor/dashboard.html", context)
