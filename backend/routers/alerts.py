"""
FairSight — Alerts Router
GET /api/alerts → priority-ordered fairness issues
"""
from fastapi import APIRouter

from services.data_service import get_dataset
from services.alert_service import generate_alerts
from models.schemas import AlertsResponse

router = APIRouter(prefix="/api", tags=["Alerts"])


@router.get("/alerts", response_model=AlertsResponse)
async def get_alerts():
    """
    Surface critical fairness issues in priority order.
    
    Flags both direct discrimination (disparate impact, equal opportunity
    violations) and proxy variables (features that appear neutral but
    encode protected characteristics).
    """
    df = get_dataset()
    alerts = generate_alerts(df)

    critical_count = sum(1 for a in alerts if a["severity"] == "critical")
    warning_count = sum(1 for a in alerts if a["severity"] == "warning")
    info_count = sum(1 for a in alerts if a["severity"] == "info")

    return AlertsResponse(
        total_alerts=len(alerts),
        critical_count=critical_count,
        warning_count=warning_count,
        info_count=info_count,
        alerts=alerts,
    )
