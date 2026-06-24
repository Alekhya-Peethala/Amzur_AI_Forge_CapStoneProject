# CHECKPOINTS.md — Gate Criteria

## Phase 1: Project Setup
**Duration**: Day 1-2
**Gate Status**: ⬜ Pending

### Gate Criteria
- [ ] FastAPI server starts without errors on port 8000
- [ ] Next.js dev server starts without errors on port 3000
- [ ] Supabase connection successful (can query users table)
- [ ] All 5 database tables created (users, requests, documents, approvals, cycle_status)
- [ ] Supabase Storage buckets created (prescriptions/, invoices/, infusion-forms/)
- [ ] Supabase Auth configured (email/password + Google OAuth)
- [ ] .env files configured with all required keys
- [ ] N8N webhook endpoints accessible (can send test ping)

### Verification Command
```bash
# Test backend
curl http://localhost:8000/health

# Test Supabase connection
curl http://localhost:8000/api/test-supabase

# Test N8N webhook
curl -X POST https://your-n8n.com/webhook/test -H "x-api-key: n8n-secret-abc123"
```

### Cannot Proceed To Phase 2 Until:
- All 8 criteria above are checked ✅
- No critical errors in backend startup logs
- Supabase dashboard shows all tables and buckets

---

## Phase 2: OCR Pipeline — Prescription
**Duration**: Day 3-4
**Gate Status**: ⬜ Pending

### Gate Criteria
- [ ] PaddleOCR installed and importable
- [ ] EasyOCR installed and importable
- [ ] Tesseract installed and accessible via pytesseract
- [ ] Gemini API key configured
- [ ] OCR engine hierarchy class implemented
- [ ] Prescription extraction returns valid JSON
- [ ] OCR confidence scoring works (0.0-1.0)
- [ ] Gemini fallback triggers when confidence < 0.7

### Verification Command
```bash
# Test prescription OCR
curl -X POST http://localhost:8000/api/test-ocr/prescription \
  -F "file=@sample_prescription.jpg"

# Expected output:
# {
#   "ocr_text": "...",
#   "extracted_json": {
#     "patient_name": "P. Vijaya Lakshmi",
#     "drug_name": "Pembrolizumab",
#     "dosage": "200mg",
#     "doctor_name": "Dr. K. VENKATESH",
#     "prescription_date": "28/01/2026"
#   },
#   "ocr_confidence": 0.87,
#   "ocr_engine": "paddleocr"
# }
```

### Cannot Proceed To Phase 3 Until:
- Prescription extraction accuracy ≥ 80% on sample image
- All OCR engines importable without errors
- Gemini fallback works (test with degraded image)

---

## Phase 3: OCR Pipeline — Invoice + Infusion
**Duration**: Day 5-6
**Gate Status**: ⬜ Pending

### Gate Criteria
- [ ] Invoice extraction returns valid JSON with all fields
- [ ] Invoice line items parsed correctly
- [ ] Invoice GST calculated correctly
- [ ] Infusion form extraction returns valid JSON
- [ ] /api/documents/upload endpoint works
- [ ] /api/documents/{id}/ocr endpoint returns extracted data
- [ ] Documents stored in correct Supabase Storage bucket
- [ ] OCR confidence scoring works for all 3 document types

### Verification Command
```bash
# Test invoice OCR
curl -X POST http://localhost:8000/api/test-ocr/invoice \
  -F "file=@sample_invoice.jpg"

# Test infusion form OCR
curl -X POST http://localhost:8000/api/test-ocr/infusion \
  -F "file=@sample_infusion.jpg"

# Test document upload
curl -X POST http://localhost:8000/api/documents/upload \
  -H "Authorization: Bearer {token}" \
  -F "request_id=REQ-2026-000001" \
  -F "doc_type=invoice" \
  -F "file=@sample_invoice.jpg"
```

### Cannot Proceed To Phase 5 Until:
- Invoice extraction accuracy ≥ 90% on sample image
- All 3 document types extractable
- Document upload and retrieval working

---

## Phase 4: Regression Testing (Week 1)
**Duration**: Day 7
**Gate Status**: ⬜ Pending

### Gate Criteria
- [ ] Prescription OCR still works (no regression)
- [ ] Invoice OCR still works (no regression)
- [ ] Infusion form OCR still works (no regression)
- [ ] All API endpoints responding correctly
- [ ] Supabase connection stable
- [ ] No new errors in logs
- [ ] All bugs from Phase 2-3 fixed

### Cannot Proceed To Week 2 Until:
- All Phase 2-3 features verified working
- No critical bugs outstanding
- Code committed to version control

---

## Phase 5: Request Management + Approval Workflow
**Duration**: Day 8-9
**Gate Status**: ⬜ Pending

### Gate Criteria
- [ ] POST /api/requests creates new request with REQ-YYYY-NNNNNN ID
- [ ] GET /api/requests returns patient's requests
- [ ] GET /api/requests/{id} returns full request with documents
- [ ] POST /api/approvals/prescription works (approve/reject)
- [ ] Status transitions work correctly (PENDING → APPROVED → etc.)
- [ ] Cycle prerequisite checks work (subsequent cycles need previous docs)
- [ ] POST /api/approvals/document works for invoice/infusion verification
- [ ] POST /api/approvals/close-cycle works

### Verification Command
```bash
# Create request
curl -X POST http://localhost:8000/api/requests \
  -H "Authorization: Bearer {patient_token}" \
  -H "Content-Type: application/json" \
  -d '{"drug_name":"KEYTRUDA","cycle_number":1,"infusion_date":"2026-02-01"}'

# Approve prescription
curl -X POST http://localhost:8000/api/approvals/prescription \
  -H "Authorization: Bearer {approver_token}" \
  -H "Content-Type: application/json" \
  -d '{"request_id":"REQ-2026-000001","action":"approved"}'

# Verify cycle cannot be closed without invoice + infusion form
curl -X POST http://localhost:8000/api/approvals/close-cycle \
  -H "Authorization: Bearer {approver_token}" \
  -H "Content-Type: application/json" \
  -d '{"request_id":"REQ-2026-000001"}'
# Expected: Error - "Invoice and infusion form must be verified first"
```

### Cannot Proceed To Phase 6 Until:
- Full request lifecycle works
- Cycle prerequisite enforcement works
- No status transition bugs

---

## Phase 6: N8N Email Integration
**Duration**: Day 10-11
**Gate Status**: ⬜ Pending

### Gate Criteria
- [ ] NotificationAgent class implemented
- [ ] prescription.approved triggers email
- [ ] prescription.rejected triggers email
- [ ] documents.pending triggers email
- [ ] postinfusion.approved triggers email
- [ ] postinfusion.rejected triggers email
- [ ] cycle.closed triggers email
- [ ] All webhook calls include x-api-key header
- [ ] Emails received in inbox (not spam)

### Verification Command
```bash
# Test prescription approval email
curl -X POST http://localhost:8000/api/approvals/prescription \
  -H "Authorization: Bearer {approver_token}" \
  -H "Content-Type: application/json" \
  -d '{"request_id":"REQ-2026-000001","action":"approved"}'

# Check N8N execution logs for successful email send
# Check patient inbox for approval email
```

### Cannot Proceed To Phase 7 Until:
- All 6 email types received successfully
- No N8N webhook errors
- Email content matches expected format

---

## Phase 7: Patient Dashboard
**Duration**: Day 12
**Gate Status**: ⬜ Pending

### Gate Criteria
- [ ] Patient dashboard loads without errors
- [ ] Cards show correct counts (Total, Pending, Approved, Completed)
- [ ] Active requests table displays data
- [ ] Closed cycles table displays data
- [ ] "New Request" form works
- [ ] Document upload UI works
- [ ] Dashboard refreshes after actions

### Cannot Proceed To Phase 8 Until:
- Dashboard displays correct data from Supabase
- Upload flow works end-to-end
- No UI errors

---

## Phase 8: Approver Dashboard
**Duration**: Day 13
**Gate Status**: ⬜ Pending

### Gate Criteria
- [ ] Approver dashboard loads without errors
- [ ] Cards show correct counts
- [ ] Prescription review UI shows image + JSON side-by-side
- [ ] Approve/Reject buttons work
- [ ] Post-infusion review UI works
- [ ] Dashboard refreshes after actions

### Cannot Proceed To Phase 9 Until:
- Approver can review and approve documents
- Side-by-side view works correctly
- No UI errors

---

## Phase 9: End-to-End Integration
**Duration**: Day 14
**Gate Status**: ⬜ Pending

### Gate Criteria
- [ ] Patient login → create request → upload prescription
- [ ] Approver login → review prescription → approve
- [ ] Email notification received by patient
- [ ] Patient uploads invoice + infusion form
- [ ] Approver verifies documents
- [ ] Approver closes cycle
- [ ] Cycle completion email received
- [ ] Dashboard shows correct final state

### Cannot Proceed To Phase 10 Until:
- Complete flow works without manual intervention
- All emails received
- All status transitions correct

---

## Phase 10: Demo Preparation
**Duration**: Day 15
**Gate Status**: ⬜ Pending

### Gate Criteria
- [ ] Demo script prepared (step-by-step walkthrough)
- [ ] Code walkthrough notes prepared
- [ ] Architecture diagram (Mermaid) created
- [ ] Tech stack rationale documented
- [ ] Demo tested with fresh data end-to-end
- [ ] Code cleaned up (no debug logs, no commented code)
- [ ] Final regression test passed
- [ ] All documentation files complete

### Final Demo Checklist
- [ ] Application walkthrough (5 min)
- [ ] Code walkthrough (5 min)
- [ ] Tools & techniques explanation (3 min)
- [ ] Architecture diagram review (2 min)
- [ ] Q&A ready
