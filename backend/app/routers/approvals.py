"""Approval routes."""

import logging
from fastapi import APIRouter, HTTPException, Depends
from app.models.schemas import ApprovalAction
from app.services.supabase_client import get_supabase
from app.services.cycle_manager import cycle_manager
from app.services.notification_agent import notification_agent
from app.services.status_history import record_status_change
from app.utils.auth import get_current_user, require_approver

logger = logging.getLogger("safecare.approvals")
router = APIRouter()


@router.post("/prescription")
async def approve_prescription(data: ApprovalAction, user: dict = Depends(require_approver)):
    logger.info(f"Prescription {data.action}: {data.request_id} by {user.get('email')}")
    supabase = get_supabase()
    req = supabase.table("requests").select("*").eq("request_id", data.request_id).single().execute()
    if not req.data:
        logger.warning(f"Request not found: {data.request_id}")
        raise HTTPException(status_code=404, detail="Request not found")

    new_status = "PRESCRIPTION_APPROVED" if data.action == "approved" else "PRESCRIPTION_REJECTED"
    valid, msg = cycle_manager.can_transition(req.data["status"], new_status)
    if not valid:
        logger.warning(f"Invalid transition: {msg}")
        raise HTTPException(status_code=400, detail=msg)

    supabase.table("requests").update({"status": new_status}).eq("id", req.data["id"]).execute()
    supabase.table("approvals").insert({
        "request_uuid": req.data["id"],
        "approver_id": user["id"],
        "action": data.action,
        "notes": data.notes,
    }).execute()
    record_status_change(req.data["id"], req.data["status"], new_status, user["id"], user.get("email"), data.notes)
    logger.info(f"Status updated to {new_status}")

    patient = supabase.table("users").select("*").eq("id", req.data["patient_id"]).single().execute()
    event = "prescription.approved" if data.action == "approved" else "prescription.rejected"
    sent = await notification_agent.send(event, {
        "patient_email": patient.data["email"],
        "patient_name": patient.data.get("full_name", ""),
        "request_id": data.request_id,
        "drug_name": req.data["drug_name"],
        "cycle_number": req.data["cycle_number"],
    })
    logger.info(f"Notification sent={sent}: {event}")

    # After approval, also notify patient to upload post-infusion documents
    if data.action == "approved":
        pending_sent = await notification_agent.send("documents.pending", {
            "patient_email": patient.data["email"],
            "patient_name": patient.data.get("full_name", ""),
            "request_id": data.request_id,
            "drug_name": req.data["drug_name"],
            "cycle_number": req.data["cycle_number"],
            "infusion_date": str(req.data.get("infusion_date", "")),
        })
        logger.info(f"documents.pending notification sent={pending_sent}")

    return {"status": new_status, "notification_sent": sent}


@router.post("/document")
async def verify_document(data: ApprovalAction, user: dict = Depends(require_approver)):
    logger.info(f"Document {data.action}: {data.request_id} by {user.get('email')}")
    supabase = get_supabase()
    req = supabase.table("requests").select("*").eq("request_id", data.request_id).single().execute()
    if not req.data:
        raise HTTPException(status_code=404, detail="Request not found")

    docs = supabase.table("documents").select("*").eq("request_uuid", req.data["id"]).execute()
    uploaded_types = [d["doc_type"] for d in (docs.data or [])]

    # Require both invoice AND infusion form before verification
    if data.action == "verified":
        missing = []
        if "invoice" not in uploaded_types:
            missing.append("invoice")
        if "infusion_form" not in uploaded_types:
            missing.append("infusion_form")
        if missing:
            raise HTTPException(status_code=400, detail=f"Cannot verify yet. Missing: {', '.join(missing)}")

    for doc in docs.data or []:
        if doc["doc_type"] in ("invoice", "infusion_form"):
            supabase.table("approvals").insert({
                "request_uuid": req.data["id"],
                "document_uuid": doc["id"],
                "approver_id": user["id"],
                "action": "verified" if data.action == "verified" else "rejected",
                "notes": data.notes,
            }).execute()

    new_status = "POST_INFUSION_VERIFIED" if data.action == "verified" else "POST_INFUSION_REJECTED"
    supabase.table("requests").update({"status": new_status}).eq("id", req.data["id"]).execute()
    record_status_change(req.data["id"], req.data["status"], new_status, user["id"], user.get("email"), data.notes)
    logger.info(f"Status updated to {new_status}")

    patient = supabase.table("users").select("*").eq("id", req.data["patient_id"]).single().execute()
    event = "postinfusion.approved" if data.action == "verified" else "postinfusion.rejected"
    sent = await notification_agent.send(event, {
        "patient_email": patient.data["email"],
        "patient_name": patient.data.get("full_name", ""),
        "request_id": data.request_id,
        "drug_name": req.data["drug_name"],
        "cycle_number": req.data["cycle_number"],
    })
    logger.info(f"Notification sent={sent}: {event}")
    return {"status": new_status, "notification_sent": sent}


@router.post("/close-cycle")
async def close_cycle(data: ApprovalAction, user: dict = Depends(require_approver)):
    logger.info(f"Close cycle: {data.request_id} by {user.get('email')}")
    supabase = get_supabase()
    req = supabase.table("requests").select("*").eq("request_id", data.request_id).single().execute()
    if not req.data:
        raise HTTPException(status_code=404, detail="Request not found")

    can_close, msg = await cycle_manager.can_close_cycle(data.request_id)
    if not can_close:
        logger.warning(f"Cannot close cycle: {msg}")
        raise HTTPException(status_code=400, detail=msg)

    await cycle_manager.close_cycle(data.request_id, user["id"])
    record_status_change(req.data["id"], req.data["status"], "CYCLE_CLOSED", user["id"], user.get("email"), data.notes)
    logger.info("Cycle closed successfully")

    patient = supabase.table("users").select("*").eq("id", req.data["patient_id"]).single().execute()
    sent = await notification_agent.send("cycle.closed", {
        "patient_email": patient.data["email"],
        "patient_name": patient.data.get("full_name", ""),
        "request_id": data.request_id,
        "drug_name": req.data["drug_name"],
        "cycle_number": req.data["cycle_number"],
    })
    logger.info(f"Notification sent={sent}: cycle.closed")
    return {"status": "CYCLE_CLOSED", "notification_sent": sent}
