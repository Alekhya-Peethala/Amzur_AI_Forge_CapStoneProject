# MVP_PREVIEW.md

## What This Looks Like After 2 Weeks

### User Flow Preview

#### Patient Perspective
```
1. Login (Email/Google) → Supabase Auth
2. Dashboard loads → Shows cards: Total Requests, Pending, Approved, Completed Cycles
3. Click "New Request" → Enter cycle number, infusion date
4. Upload prescription → System stores in Supabase Storage/prescriptions/
5. Wait for approval → Status: PRESCRIPTION_PENDING
6. Receive email → "Prescription approved. Drug will be delivered on your requested infusion date."
7. After infusion → Upload invoice + infusion form
8. Receive email → "Cycle successfully completed and closed."
9. Dashboard updates → Request moves to "Completed Cycles"
```

#### Approver Perspective
```
1. Login → Supabase Auth (must have Approver role)
2. Dashboard loads → Cards: Pending Prescriptions, Pending Docs, Pending Closures, Completed
3. Prescription Queue → Click a request
4. Left panel: Original document image/PDF
5. Right panel: Extracted JSON (patient_name, drug_name, dosage, etc.)
6. Click "Approve" → Status: PRESCRIPTION_APPROVED → N8N email triggered
7. OR Click "Reject" → Status: PRESCRIPTION_REJECTED → N8N email to re-upload
8. Post-Infusion Queue → Verify invoice + infusion form
9. Close cycle → Status: CYCLE_CLOSED → N8N completion email
```

### Dashboard Preview

#### Patient Dashboard
```
┌─────────────────────────────────────────────────────────────┐
│ SafeCare Patient Dashboard                          [Logout]│
├─────────────────────────────────────────────────────────────┤
│ ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌──────────┐       │
│ │ Total: 3 │ │Pending: 1│ │Approved:1│ │Completed:1│       │
│ └──────────┘ └──────────┘ └──────────┘ └──────────┘       │
├─────────────────────────────────────────────────────────────┤
│ Active Requests                                            │
│ ┌─────────┬──────────┬─────────┬──────────┬────────────┐  │
│ │ Req ID  │ Drug     │ Cycle   │ Status   │ Action     │  │
│ ├─────────┼──────────┼─────────┼──────────┼────────────┤  │
│ │ REQ-... │ KEYTRUDA │ Cycle 2 │ PENDING  │ [Upload]   │  │
│ └─────────┴──────────┴─────────┴──────────┴────────────┘  │
│                                                           │
│ [+ New Request]                                           │
└─────────────────────────────────────────────────────────────┘
```

#### Approver Dashboard
```
┌─────────────────────────────────────────────────────────────┐
│ SafeCare Approver Dashboard                        [Logout] │
├─────────────────────────────────────────────────────────────┤
│ ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌──────────┐       │
│ │ Rx Queue │ │Doc Queue │ │ Closures │ │Completed │       │
│ │    2     │ │    3     │ │    1     │ │    5     │       │
│ └──────────┘ └──────────┘ └──────────┘ └──────────┘       │
├─────────────────────────────────────────────────────────────┤
│ Prescription Review                                         │
│ ┌─────────────────────┬─────────────────────┐              │
│ │                     │ Extracted Data      │              │
│ │  [Document Image]   │ {                   │              │
│ │                     │   patient_name: ""  │              │
│ │                     │   drug_name: ""     │              │
│ │                     │   dosage: ""        │              │
│ │                     │   doctor: ""        │              │
│ │                     │ }                   │              │
│ │                     │ [Approve] [Reject]  │              │
│ └─────────────────────┴─────────────────────┘              │
└─────────────────────────────────────────────────────────────┘
```

### OCR Extraction Preview

#### Prescription Input → Output
```
INPUT: Handwritten prescription image (Omega Hospitals)
┌─────────────────────────────────────┐
│ Rx                                  │
│ Name: P. Vijaya Lakshmi             │
│ Age: 66/F  Date: 28/1/26            │
│ Diagnosis: Metastatic TNBC          │
│ Rx: Inj. Pembrolizumab 200mg @ 3 weeks │
│ Dr. K. VENKATESH                    │
└─────────────────────────────────────┘

OUTPUT: Extracted JSON
{
  "patient_name": "P. Vijaya Lakshmi",
  "drug_name": "Pembrolizumab",
  "dosage": "200mg",
  "doctor_name": "Dr. K. VENKATESH",
  "prescription_date": "28/01/2026",
  "diagnosis": "Metastatic TNBC",
  "frequency": "@ 3 weeks",
  "ocr_confidence": 0.87
}
```

#### Invoice Input → Output
```
INPUT: Tax Invoice from Absolute Distribution Solutions
┌─────────────────────────────────────┐
│ TAX INVOICE (CASH/CREDIT MEMO)      │
│ Invoice No: OM26-VZS01-2347         │
│ Date: 31-Jan-26                     │
│ Product: Keytruda 100mg/4ml Inj     │
│ Amount: Rs. 500/-                   │
└─────────────────────────────────────┘

OUTPUT: Extracted JSON
{
  "invoice_number": "OM26-VZS01-2347",
  "invoice_date": "31/01/2026",
  "vendor_name": "Absolute Distribution Solutions Private Ltd.",
  "buyer_name": "Mrs. Peethala Vijayalakshmi",
  "items": [
    {
      "description": "Keytruda 100mg/4ml Inj (PAP-Free Goods)",
      "qty": 1,
      "hsn_code": "30021500",
      "batch_no": "Z012947",
      "mfd_date": "3-May-25",
      "exp_date": "2-May-27",
      "mrp": 0.00,
      "rate": 0.00,
      "amount": 0.00
    }
  ],
  "total_amount": 500.00,
  "gst_rate": 2.50,
  "ocr_confidence": 0.92
}
```

### Tech Stack Summary
```
Frontend:  React/Next.js (App Router)
Backend:   Python FastAPI
Database:  Supabase (PostgreSQL)
Storage:   Supabase Storage
Auth:      Supabase Auth (Email + Google OAuth)
OCR:       PaddleOCR → EasyOCR → Tesseract → Gemini
N8N:       Webhook-triggered email notifications
Hosting:   Local development (demo-ready)
```

### Current Phase Status
- **Phase 1 (Setup)**: ⬜ Not started
- **Phase 2 (OCR Pipeline)**: ⬜ Not started
- **Phase 3 (Workflow)**: ⬜ Not started
- **Phase 4 (Dashboards)**: ⬜ Not started
- **Phase 5 (Integration)**: ⬜ Not started
- **Phase 6 (Demo Prep)**: ⬜ Not started
