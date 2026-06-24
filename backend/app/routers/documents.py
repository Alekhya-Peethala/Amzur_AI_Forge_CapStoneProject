"""Document upload and OCR routes."""

import json
import logging
from fastapi import APIRouter, HTTPException, Depends, UploadFile, File, Form
from app.services.supabase_client import get_supabase
from app.services.ocr_engine import ocr_engine
from app.services.validation_agent import validation_agent
from app.services.suggestion_agent import suggestion_agent
from app.services.status_history import record_status_change
from app.services.cycle_manager import cycle_manager
from app.utils.auth import get_current_user, require_patient, require_approver

logger = logging.getLogger("safecare.documents")
router = APIRouter()

STORAGE_FOLDER = {
    "prescription": "prescriptions",
    "invoice": "invoices",
    "infusion_form": "infusion-forms",
}

DOC_TYPE_ORDER = ["prescription", "invoice", "infusion_form"]

ALLOWED_EXTENSIONS = {".jpg", ".jpeg", ".png", ".gif", ".bmp", ".tiff", ".tif", ".webp"}
MAX_FILE_SIZE = 10 * 1024 * 1024  # 10MB


@router.post("/upload")
async def upload_document(
    request_id: str = Form(...),
    doc_type: str = Form(...),
    file: UploadFile = File(...),
    user: dict = Depends(require_patient),
):
    logger.info(f"Upload: {file.filename} ({doc_type}) for {request_id} by {user.get('email')}")
    supabase = get_supabase()
    req = supabase.table("requests").select("*").eq("request_id", request_id).single().execute()
    if not req.data:
        logger.warning(f"Request not found: {request_id}")
        raise HTTPException(status_code=404, detail="Request not found")

    status = req.data["status"]

    # Validate file type
    import os
    ext = os.path.splitext(file.filename or "")[1].lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(status_code=400, detail=f"File type '{ext}' not allowed. Accepted: {', '.join(sorted(ALLOWED_EXTENSIONS))}")

    # Validate file size
    content = await file.read()
    if len(content) > MAX_FILE_SIZE:
        raise HTTPException(status_code=400, detail=f"File too large. Maximum size is {MAX_FILE_SIZE // (1024*1024)}MB")

    # Prevent duplicate document types
    existing_docs = supabase.table("documents").select("doc_type", "id", "validation_status").eq("request_uuid", req.data["id"]).execute()
    existing_types = [d["doc_type"] for d in (existing_docs.data or [])]
    old_doc = None
    if doc_type in existing_types:
        existing_doc = next((d for d in (existing_docs.data or []) if d["doc_type"] == doc_type), None)
        if existing_doc and existing_doc.get("validation_status") == "invalid":
            old_doc = existing_doc
        elif status in ("POST_INFUSION_REJECTED", "PRESCRIPTION_REJECTED"):
            old_doc = existing_doc
        elif status == "PENDING_POST_INFUSION_DOCS" and existing_doc:
            approvals = supabase.table("approvals").select("action").eq("document_uuid", existing_doc["id"]).eq("action", "rejected").execute()
            if approvals.data:
                old_doc = existing_doc
        else:
            raise HTTPException(status_code=400, detail=f"{doc_type.replace('_', ' ').title()} already uploaded for this request")

    # Validate document order
    if doc_type == "invoice" and status not in ("PRESCRIPTION_APPROVED", "DRUG_DELIVERED", "PENDING_POST_INFUSION_DOCS", "POST_INFUSION_REJECTED"):
        raise HTTPException(status_code=400, detail="Invoice can only be uploaded after prescription is approved")
    if doc_type == "infusion_form" and status not in ("PRESCRIPTION_APPROVED", "DRUG_DELIVERED", "PENDING_POST_INFUSION_DOCS", "POST_INFUSION_REJECTED"):
        raise HTTPException(status_code=400, detail="Infusion form can only be uploaded after prescription is approved")

    folder = STORAGE_FOLDER.get(doc_type, "misc")
    bucket = "Uploads"

    file_path = f"{folder}/{req.data['id']}/{file.filename}"
    try:
        if old_doc:
            try:
                supabase.storage.from_(bucket).remove([file_path])
            except Exception:
                pass
        supabase.storage.from_(bucket).upload(file_path, content)
        signed = supabase.storage.from_(bucket).create_signed_url(file_path, 3600)
        file_url = signed.get("signedURL", "")
        logger.info(f"File uploaded to {bucket}/{file_path}")
    except Exception as e:
        logger.error(f"Storage upload failed: {e}")
        raise HTTPException(status_code=500, detail=f"File upload failed: {e}")

    logger.info(f"Running OCR on {doc_type}...")
    ocr_result = await ocr_engine.extract(content, doc_type)
    logger.info(f"OCR done: engine={ocr_result['ocr_engine']} confidence={ocr_result['ocr_confidence']}")

    valid, errors, warnings = validation_agent.validate(doc_type, ocr_result["extracted_json"])
    logger.info(f"Validation: valid={valid} errors={len(errors)} warnings={len(warnings)}")

    # Block upload on critical validation errors (missing required fields)
    if not valid:
        # Clean up uploaded file since no DB record will be created
        try:
            supabase.storage.from_(bucket).remove([file_path])
            logger.info(f"Cleaned up orphaned file: {file_path}")
        except Exception:
            pass
        raise HTTPException(status_code=422, detail=f"Document validation failed: {'; '.join(errors)}")

    doc_data = {
        "request_uuid": req.data["id"],
        "doc_type": doc_type,
        "file_url": file_url,
        "file_name": file.filename,
        "ocr_text": ocr_result["ocr_text"],
        "extracted_json": json.dumps(ocr_result["extracted_json"]),
        "ocr_confidence": ocr_result["ocr_confidence"],
        "ocr_engine": ocr_result["ocr_engine"],
        "ocr_attempts": json.dumps(ocr_result.get("ocr_attempts", [])),
        "validation_status": "valid" if valid else "invalid",
        "validation_errors": json.dumps(errors),
        "validation_warnings": json.dumps(warnings),
        "uploaded_by": user["id"],
    }

    if old_doc:
        doc = supabase.table("documents").update(doc_data).eq("id", old_doc["id"]).execute()
        logger.info(f"Updated rejected {doc_type} doc {old_doc['id']} with new upload")
    else:
        doc = supabase.table("documents").insert(doc_data).execute()

    # Auto-transition request status based on document uploads
    new_status = None
    if doc_type == "prescription" and status == "PRESCRIPTION_REJECTED":
        new_status = "PRESCRIPTION_PENDING"
    elif doc_type == "invoice" and status == "PRESCRIPTION_APPROVED":
        new_status = "DRUG_DELIVERED"
    elif doc_type == "infusion_form" and status in ("PRESCRIPTION_APPROVED", "DRUG_DELIVERED"):
        new_status = "PENDING_POST_INFUSION_DOCS"
    elif doc_type in ("invoice", "infusion_form") and status in ("POST_INFUSION_VERIFIED", "POST_INFUSION_REJECTED"):
        new_status = "PENDING_POST_INFUSION_DOCS"

    if new_status:
        # Validate the transition is allowed
        valid_transition, transition_msg = cycle_manager.can_transition(status, new_status)
        if not valid_transition:
            logger.warning(f"Invalid status transition blocked: {transition_msg}")
            raise HTTPException(status_code=400, detail=transition_msg)
        supabase.table("requests").update({"status": new_status}).eq("id", req.data["id"]).execute()
        record_status_change(req.data["id"], status, new_status, user["id"], user.get("email"), f"Auto: {doc_type} uploaded")
        logger.info(f"Status auto-transitioned: {status} -> {new_status}")

    # Generate smart suggestions based on all uploaded documents
    all_docs = supabase.table("documents").select("*").eq("request_uuid", req.data["id"]).execute()
    suggestions = suggestion_agent.generate_suggestions(req.data, all_docs.data or [])

    # Store suggestions on the latest document
    if suggestions:
        supabase.table("documents").update({"smart_suggestions": json.dumps(suggestions)}).eq("id", doc.data[0]["id"]).execute()
        logger.info(f"Stored {len(suggestions)} smart suggestions for {doc.data[0]['id']}")

    logger.info(f"Document saved: {doc.data[0]['id']}")
    return {
        "document_id": doc.data[0]["id"],
        "file_url": file_url,
        "ocr_result": ocr_result,
        "validation": {"valid": valid, "errors": errors, "warnings": warnings},
        "suggestions": suggestions,
        "status_transition": new_status,
    }


@router.get("/{document_id}/ocr")
async def get_ocr_result(document_id: str, user: dict = Depends(get_current_user)):
    logger.debug(f"Get OCR: {document_id}")
    supabase = get_supabase()
    doc = supabase.table("documents").select("*").eq("id", document_id).single().execute()
    if not doc.data:
        logger.warning(f"Document not found: {document_id}")
        raise HTTPException(status_code=404, detail="Document not found")

    # Generate fresh signed URL for the image
    file_url = doc.data.get("file_url", "")
    if file_url and "Uploads/" in file_url:
        try:
            bucket = "Uploads"
            path_part = file_url.split("Uploads/", 1)[-1].split("?")[0]
            signed = supabase.storage.from_(bucket).create_signed_url(path_part, 3600)
            file_url = signed.get("signedURL", file_url)
        except Exception as e:
            logger.warning(f"Could not refresh signed URL: {e}")

    return {
        "document_id": doc.data["id"],
        "ocr_text": doc.data["ocr_text"],
        "extracted_json": json.loads(doc.data["extracted_json"]) if doc.data["extracted_json"] else {},
        "ocr_confidence": doc.data["ocr_confidence"],
        "ocr_engine": doc.data["ocr_engine"],
        "ocr_attempts": json.loads(doc.data["ocr_attempts"]) if doc.data.get("ocr_attempts") else [],
        "validation_status": doc.data.get("validation_status", "unknown"),
        "validation_errors": json.loads(doc.data["validation_errors"]) if doc.data.get("validation_errors") else [],
        "validation_warnings": json.loads(doc.data["validation_warnings"]) if doc.data.get("validation_warnings") else [],
        "smart_suggestions": json.loads(doc.data["smart_suggestions"]) if doc.data.get("smart_suggestions") else [],
        "file_url": file_url,
        "file_name": doc.data.get("file_name", ""),
    }


@router.put("/{document_id}")
async def update_document(document_id: str, body: dict, user: dict = Depends(require_approver)):
    """Update document extracted_json (approver edits)."""
    supabase = get_supabase()
    doc = supabase.table("documents").select("*").eq("id", document_id).single().execute()
    if not doc.data:
        raise HTTPException(status_code=404, detail="Document not found")

    extracted_json = body.get("extracted_json")
    update_data = {}
    if extracted_json is not None:
        update_data["extracted_json"] = json.dumps(extracted_json)

    if update_data:
        supabase.table("documents").update(update_data).eq("id", document_id).execute()
        logger.info(f"Document {document_id} updated by {user.get('email')}")

    return {"status": "updated", "document_id": document_id}
