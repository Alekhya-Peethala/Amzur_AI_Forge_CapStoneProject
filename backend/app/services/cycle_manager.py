"""Cycle Manager — enforces cycle prerequisites and status transitions."""

import logging
from typing import Tuple
from app.services.supabase_client import get_supabase

logger = logging.getLogger(__name__)

VALID_TRANSITIONS = {
    "PRESCRIPTION_PENDING": ["PRESCRIPTION_APPROVED", "PRESCRIPTION_REJECTED"],
    "PRESCRIPTION_REJECTED": ["PRESCRIPTION_PENDING"],
    "PRESCRIPTION_APPROVED": ["DRUG_DELIVERED"],
    "DRUG_DELIVERED": ["PENDING_POST_INFUSION_DOCS"],
    "PENDING_POST_INFUSION_DOCS": ["POST_INFUSION_VERIFIED", "POST_INFUSION_REJECTED"],
    "POST_INFUSION_REJECTED": ["PENDING_POST_INFUSION_DOCS"],
    "POST_INFUSION_VERIFIED": ["CYCLE_CLOSED", "PENDING_POST_INFUSION_DOCS"],
    "CYCLE_CLOSED": [],
}


class CycleManager:
    def can_transition(self, current_status: str, new_status: str) -> Tuple[bool, str]:
        allowed = VALID_TRANSITIONS.get(current_status, [])
        if new_status in allowed:
            return True, "Valid transition"
        return False, f"Cannot transition from {current_status} to {new_status}"

    async def can_close_cycle(self, request_id: str) -> Tuple[bool, str]:
        supabase = get_supabase()
        req = supabase.table("requests").select("*").eq("request_id", request_id).single().execute()
        if not req.data:
            return False, "Request not found"

        request = req.data
        cycle_number = request["cycle_number"]

        docs = supabase.table("documents").select("*").eq("request_uuid", request["id"]).execute()
        has_verified_invoice = False
        has_verified_infusion = False

        for doc in docs.data or []:
            if doc["doc_type"] == "invoice":
                approvals = supabase.table("approvals").select("*").eq("document_uuid", doc["id"]).eq("action", "verified").execute()
                if approvals.data:
                    has_verified_invoice = True
            elif doc["doc_type"] == "infusion_form":
                approvals = supabase.table("approvals").select("*").eq("document_uuid", doc["id"]).eq("action", "verified").execute()
                if approvals.data:
                    has_verified_infusion = True

        uploaded_types = [d["doc_type"] for d in (docs.data or [])]
        if "invoice" not in uploaded_types:
            return False, "Invoice not uploaded yet"
        if "infusion_form" not in uploaded_types:
            return False, "Infusion form not uploaded yet"

        if not has_verified_invoice:
            return False, "Invoice not yet verified"
        if not has_verified_infusion:
            return False, "Infusion form not yet verified"

        if cycle_number > 1:
            prev_req = supabase.table("requests").select("id").eq("patient_id", request["patient_id"]).eq("drug_name", request["drug_name"]).eq("cycle_number", cycle_number - 1).execute()
            if prev_req.data:
                prev_cycle = supabase.table("cycle_status").select("cycle_closed").eq("request_uuid", prev_req.data[0]["id"]).eq("cycle_number", cycle_number - 1).execute()
                if not prev_cycle.data or not prev_cycle.data[0]["cycle_closed"]:
                    return False, f"Previous cycle ({cycle_number - 1}) not yet closed"

        return True, "Cycle can be closed"

    async def close_cycle(self, request_id: str, closed_by: str) -> bool:
        supabase = get_supabase()
        req = supabase.table("requests").select("*").eq("request_id", request_id).single().execute()
        if not req.data:
            return False

        request = req.data
        supabase.table("cycle_status").upsert({
            "request_uuid": request["id"],
            "cycle_number": request["cycle_number"],
            "invoice_verified": True,
            "infusion_form_verified": True,
            "cycle_closed": True,
            "closed_by": closed_by,
        }).execute()

        supabase.table("requests").update({"status": "CYCLE_CLOSED"}).eq("id", request["id"]).execute()
        return True


cycle_manager = CycleManager()
