"""Request ID generator — REQ-YYYY-NNNNNN format."""

from datetime import datetime
from app.services.supabase_client import get_supabase


def generate_request_id() -> str:
    """Generate unique request ID like REQ-2026-000001."""
    year = datetime.now().year
    supabase = get_supabase()

    # Get count of requests this year
    result = (
        supabase.table("requests")
        .select("request_id", count="exact")
        .like("request_id", f"REQ-{year}-%")
        .execute()
    )

    count = (result.count or 0) + 1
    return f"REQ-{year}-{count:06d}"
