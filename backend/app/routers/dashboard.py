"""Dashboard routes."""

import logging
from typing import Optional
from fastapi import APIRouter, Depends, Query
from app.services.supabase_client import get_supabase
from app.utils.auth import get_current_user, require_approver

logger = logging.getLogger("safecare.dashboard")
router = APIRouter()


@router.get("/patient")
async def patient_dashboard(
    user: dict = Depends(get_current_user),
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
):
    logger.debug(f"Patient dashboard: {user.get('email')}")
    supabase = get_supabase()
    result = supabase.table("requests").select("*").eq("patient_id", user["id"]).order("created_at", desc=True).range(offset, offset + limit - 1).execute()
    requests = result.data or []

    # Batch fetch all documents for these requests (avoids N+1)
    request_ids = [r["id"] for r in requests]
    all_docs = []
    if request_ids:
        docs_result = supabase.table("documents").select("id, request_uuid, doc_type, validation_status").in_("request_uuid", request_ids).execute()
        all_docs = docs_result.data or []

    # Group docs by request_uuid
    docs_by_request = {}
    doc_ids = []
    for d in all_docs:
        req_uuid = d["request_uuid"]
        if req_uuid not in docs_by_request:
            docs_by_request[req_uuid] = []
        docs_by_request[req_uuid].append(d)
        doc_ids.append(d["id"])

    # Batch fetch all approvals for these documents (avoids N+1)
    approvals_by_doc = {}
    if doc_ids:
        approvals_result = supabase.table("approvals").select("document_uuid, action").in_("document_uuid", doc_ids).eq("action", "rejected").execute()
        for a in (approvals_result.data or []):
            doc_uuid = a["document_uuid"]
            if doc_uuid not in approvals_by_doc:
                approvals_by_doc[doc_uuid] = True

    # Build doc_status for each request
    for req in requests:
        docs = docs_by_request.get(req["id"], [])
        req["documents_count"] = len(docs)
        req["uploaded_types"] = [d["doc_type"] for d in docs]
        doc_st = {}
        for d in docs:
            status_val = d.get("validation_status", "unknown")
            if status_val == "valid" and approvals_by_doc.get(d["id"]):
                status_val = "rejected"
            doc_st[d["doc_type"]] = status_val
        req["doc_status"] = doc_st

    total = len(requests)
    pending = sum(1 for r in requests if "PENDING" in r["status"])
    approved = sum(1 for r in requests if r["status"] == "PRESCRIPTION_APPROVED")
    completed = sum(1 for r in requests if r["status"] == "CYCLE_CLOSED")
    logger.debug(f"Dashboard: total={total} pending={pending} approved={approved} completed={completed}")

    return {
        "cards": {"total_requests": total, "pending": pending, "approved": approved, "completed_cycles": completed},
        "active_requests": [r for r in requests if r["status"] != "CYCLE_CLOSED"],
        "closed_cycles": [r for r in requests if r["status"] == "CYCLE_CLOSED"],
    }


@router.get("/approver")
async def approver_dashboard(
    user: dict = Depends(require_approver),
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
):
    logger.debug(f"Approver dashboard: {user.get('email')}")
    supabase = get_supabase()
    result = supabase.table("requests").select("*").order("created_at", desc=True).range(offset, offset + limit - 1).execute()
    requests = result.data or []

    # Batch fetch all documents (avoids N+1)
    request_ids = [r["id"] for r in requests]
    all_docs = []
    if request_ids:
        docs_result = supabase.table("documents").select("id, request_uuid, doc_type, validation_status").in_("request_uuid", request_ids).execute()
        all_docs = docs_result.data or []

    # Group docs by request_uuid
    docs_by_request = {}
    doc_ids = []
    for d in all_docs:
        req_uuid = d["request_uuid"]
        if req_uuid not in docs_by_request:
            docs_by_request[req_uuid] = []
        docs_by_request[req_uuid].append(d)
        doc_ids.append(d["id"])

    # Batch fetch all approvals (avoids N+1)
    approvals_by_doc = {}
    if doc_ids:
        approvals_result = supabase.table("approvals").select("document_uuid, action").in_("document_uuid", doc_ids).eq("action", "rejected").execute()
        for a in (approvals_result.data or []):
            approvals_by_doc[a["document_uuid"]] = True

    # Build doc_status for each request
    for req in requests:
        docs = docs_by_request.get(req["id"], [])
        req["documents_count"] = len(docs)
        req["uploaded_types"] = [d["doc_type"] for d in docs]
        doc_st = {}
        for d in docs:
            status_val = d.get("validation_status", "unknown")
            if status_val == "valid" and approvals_by_doc.get(d["id"]):
                status_val = "rejected"
            doc_st[d["doc_type"]] = status_val
        req["doc_status"] = doc_st

    rx_queue = [r for r in requests if r["status"] == "PRESCRIPTION_PENDING"]
    doc_queue = [r for r in requests if r["status"] in ("PRESCRIPTION_APPROVED", "PRESCRIPTION_REJECTED", "DRUG_DELIVERED", "PENDING_POST_INFUSION_DOCS")]
    closures = [r for r in requests if r["status"] in ("POST_INFUSION_VERIFIED", "POST_INFUSION_REJECTED")]
    completed = [r for r in requests if r["status"] == "CYCLE_CLOSED"]
    logger.debug(f"Dashboard: rx={len(rx_queue)} doc={len(doc_queue)} closures={len(closures)} done={len(completed)}")

    return {
        "cards": {
            "pending_prescriptions": len(rx_queue),
            "pending_documents": len(doc_queue),
            "pending_closures": len(closures),
            "completed_closures": len(completed),
        },
        "prescription_queue": rx_queue,
        "post_infusion_queue": doc_queue + closures,
        "completed_cycles": completed,
    }
