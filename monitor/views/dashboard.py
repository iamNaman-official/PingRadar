from django.contrib.auth.decorators import login_required
from django.db.models import Count, Prefetch, Q
from django.shortcuts import render

from monitor.models import StatusCheck, Website


@login_required
def dashboard(request):
    """Dashboard view for logged-in users."""
    base_websites = Website.objects.filter(owner=request.user)

    site_stats = base_websites.aggregate(
        total_sites=Count("id"),
        active_sites=Count("id", filter=Q(is_paused=False)),
        paused_sites=Count("id", filter=Q(is_paused=True)),
    )

    total_sites = site_stats["total_sites"]
    active_sites = site_stats["active_sites"]
    paused_sites = site_stats["paused_sites"]

    websites = (
        base_websites.annotate(
            total_checks=Count("checks"),
            up_checks=Count(
                "checks",
                filter=Q(checks__is_up=True),
            ),
        )
        .prefetch_related(
            Prefetch(
                "checks",
                queryset=StatusCheck.objects.order_by("-timestamp")[:1],
                to_attr="latest_checks",
            )
        )
    )

    down_sites = 0

    for site in websites:
        latest = site.latest_checks[0] if site.latest_checks else None

        if not site.is_paused and latest and not latest.is_up:
            down_sites += 1

    context = {
        "websites": websites,
        "total_sites": total_sites,
        "active_sites": active_sites,
        "paused_sites": paused_sites,
        "down_sites": down_sites,
    }
    return render(request, "monitor/dashboard.html", context)
