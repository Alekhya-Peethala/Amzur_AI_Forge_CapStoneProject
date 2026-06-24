"""Request management routes."""

import logging
from fastapi import APIRouter, HTTPException, Depends
from app.models.schemas import RequestCreate, RequestResponse
from app.services.supabase_client import get_supabase
from app.services.status_history import get_status_history
from app.utils.auth import get_current_user, require_patient
from app.utils.id_generator import generate_request_id

logger = logging.getLogger("safecare.requests")
router = APIRouter()


@router.post("/", response_model=RequestResponse)
async def create_request(data: RequestCreate, user: dict = Depends(require_patient)):
    logger.info(f"Create request: {data.drug_name} cycle={data.cycle_number} by {user.get('email')}")
    supabase = get_supabase()

    # Check max 35 cycles and duplicates for this drug+patient
    all_cycles = supabase.table("requests").select("*").eq("patient_id", user["id"]).eq("drug_name", data.drug_name).execute()
    max_cycle = max((r["cycle_number"] for r in (all_cycles.data or [])), default=0)

    if data.cycle_number > 35:
        raise HTTPException(status_code=400, detail=f"Maximum 35 cycles allowed per drug")
    if data.cycle_number <= max_cycle:
        raise HTTPException(status_code=400, detail=f"Cycle {data.cycle_number} already exists for {data.drug_name}. Next available cycle is {max_cycle + 1}")
    if max_cycle > 0 and data.cycle_number > max_cycle + 1:
        raise HTTPException(status_code=400, detail=f"Cycle number must be sequential. Next available cycle for {data.drug_name} is {max_cycle + 1}")

    request_id = generate_request_id()
    result = supabase.table("requests").insert({
        "request_id": request_id,
        "patient_id": user["id"],
        "drug_name": data.drug_name,
        "cycle_number": data.cycle_number,
        "infusion_date": str(data.infusion_date),
        "status": "PRESCRIPTION_PENDING",
    }).execute()
    logger.info(f"Created request: {request_id}")
    return RequestResponse(
        request_id=request_id, drug_name=data.drug_name,
        cycle_number=data.cycle_number, infusion_date=data.infusion_date,
        status="PRESCRIPTION_PENDING", created_at=result.data[0]["created_at"],
    )


@router.get("/", response_model=list)
async def list_requests(user: dict = Depends(get_current_user)):
    logger.debug(f"List requests for {user.get('email')} (role={user.get('role')})")
    supabase = get_supabase()
    if user["role"] == "patient":
        result = supabase.table("requests").select("*").eq("patient_id", user["id"]).order("created_at", desc=True).execute()
    else:
        result = supabase.table("requests").select("*").order("created_at", desc=True).execute()
    logger.debug(f"Found {len(result.data or [])} requests")
    return result.data or []


@router.get("/{request_id}")
async def get_request(request_id: str, user: dict = Depends(get_current_user)):
    logger.debug(f"Get request: {request_id}")
    supabase = get_supabase()
    req = supabase.table("requests").select("*").eq("request_id", request_id).single().execute()
    if not req.data:
        logger.warning(f"Request not found: {request_id}")
        raise HTTPException(status_code=404, detail="Request not found")

    # Authorization: patients can only view their own requests
    if user["role"] == "patient" and req.data["patient_id"] != user["id"]:
        raise HTTPException(status_code=403, detail="Access denied")

    docs = supabase.table("documents").select("*").eq("request_uuid", req.data["id"]).execute()
    # Refresh signed URLs for documents
    for doc in docs.data or []:
        file_url = doc.get("file_url", "")
        if file_url and "Uploads/" in file_url:
            try:
                bucket = "Uploads"
                path_part = file_url.split("Uploads/", 1)[-1].split("?")[0]
                signed = supabase.storage.from_(bucket).create_signed_url(path_part, 3600)
                doc["file_url"] = signed.get("signedURL", file_url)
            except Exception:
                pass
    approvals = supabase.table("approvals").select("*").eq("request_uuid", req.data["id"]).execute()
    history = get_status_history(req.data["id"])
    logger.debug(f"Request {request_id}: {len(docs.data or [])} docs, {len(approvals.data or [])} approvals, {len(history)} history")
    return {**req.data, "documents": docs.data or [], "approvals": approvals.data or [], "status_history": history}
