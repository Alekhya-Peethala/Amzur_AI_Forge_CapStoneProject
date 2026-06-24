"""Status History — tracks all status changes for audit trail."""

import logging
from app.services.supabase_client import get_supabase

logger = logging.getLogger("safecare.audit")


def record_status_change(request_uuid: str, from_status: str, to_status: str, changed_by: str = None, changed_by_email: str = None, notes: str = None):
    """Record a status change in the audit trail."""
    supabase = get_supabase()
    try:
        supabase.table("status_history").insert({
            "request_uuid": request_uuid,
            "from_status": from_status,
            "to_status": to_status,
            "changed_by": changed_by,
            "changed_by_email": changed_by_email,
            "notes": notes,
        }).execute()
        logger.info(f"Status history recorded: {from_status} -> {to_status} for {request_uuid}")
    except Exception as e:
        logger.error(f"Failed to record status history: {e}")


def get_status_history(request_uuid: str) -> list:
    """Get full status history for a request."""
    supabase = get_supabase()
    try:
        result = supabase.table("status_history").select("*").eq("request_uuid", request_uuid).order("created_at", desc=False).execute()
        return result.data or []
    except Exception as e:
        logger.error(f"Failed to get status history: {e}")
        return []
