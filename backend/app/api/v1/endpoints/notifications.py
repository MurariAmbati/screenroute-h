# made by murari ambati
"""
Notification API endpoints.
"""

from fastapi import APIRouter

router = APIRouter(prefix="/notifications", tags=["notifications"])


@router.get("/{user_id}/unread")
async def get_unread_notifications(user_id: str):
    """Get unread notifications for a user."""
    from backend.app.services.notifications import NotificationService

    svc = NotificationService()
    unread = await svc.get_unread(user_id)
    return {"notifications": [n.model_dump() for n in unread], "count": len(unread)}


@router.post("/{notification_id}/read")
async def mark_notification_read(notification_id: str, user_id: str):
    """Mark a notification as read."""
    from backend.app.services.notifications import NotificationService

    svc = NotificationService()
    success = await svc.mark_read(notification_id, user_id)
    return {"success": success}


@router.post("/screening-reminders")
async def schedule_screening_reminders(
    patient_id: str,
    next_screening_date: str,
    interval_months: int = 12,
):
    """Schedule screening reminder notifications."""
    from datetime import datetime

    from backend.app.services.notifications import NotificationService

    svc = NotificationService()
    date = datetime.fromisoformat(next_screening_date)
    reminders = await svc.schedule_screening_reminders(patient_id, date, interval_months)
    return {"scheduled": len(reminders)}
