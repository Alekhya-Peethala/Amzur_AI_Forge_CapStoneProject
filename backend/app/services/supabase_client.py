"""Supabase client wrapper."""

from supabase import create_client, Client
from app.config import settings


def _get_api_url() -> str:
    """Convert PostgreSQL connection string to Supabase API URL if needed."""
    url = settings.SUPABASE_URL
    if url.startswith("postgresql://"):
        # Extract project reference from: postgresql://...@db.REF.supabase.co:...
        import re
        match = re.search(r"@db\.([^.]+)\.supabase\.co", url)
        if match:
            project_ref = match.group(1)
            return f"https://{project_ref}.supabase.co"
    return url


def get_supabase() -> Client:
    """Get Supabase client with service role key (for backend operations)."""
    api_url = _get_api_url()
    return create_client(api_url, settings.SUPABASE_SERVICE_ROLE_KEY)


def get_supabase_anon() -> Client:
    """Get Supabase client with anon key (for user operations)."""
    api_url = _get_api_url()
    return create_client(api_url, settings.SUPABASE_ANON_KEY)
