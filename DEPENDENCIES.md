# DEPENDENCIES.md — Phase/Feature Dependency Graph

## Dependency Flow

```
Phase 1: Setup
    │
    ├──▶ Supabase Project
    │       ├──▶ Database Schema (5 tables)
    │       ├──▶ Storage Buckets (prescriptions/, invoices/, infusion-forms/)
    │       └──▶ Auth Configuration (Email + Google OAuth)
    │
    ├──▶ FastAPI Backend
    │       └──▶ .env Configuration
    │
    ├──▶ Next.js Frontend
    │       └──▶ Supabase Client Setup
    │
    └──▶ N8N Webhooks
            └──▶ 6 Email Flow Definitions

Phase 2: OCR Pipeline
    │
    ├──▶ OCR Engine Hierarchy (PaddleOCR → EasyOCR → Tesseract → Gemini)
    │       │
    │       ├──▶ Prescription Extraction
    │       │       └──▶ Test with sample handwritten Rx
    │       │
    │       ├──▶ Invoice Extraction (PRIORITY)
    │       │       └──▶ Test with sample invoice
    │       │
    │       └──▶ Infusion Form Extraction
    │               └──▶ Test with sample form
    │
    ├──▶ OCR Confidence Scoring
    │
    └──▶ /api/documents/upload + /api/documents/{id}/ocr endpoints

Phase 3: Request Management
    │
    ├──▶ Depends on: Phase 1 (Supabase schema)
    │
    ├──▶ REQ-YYYY-NNNNNN ID Generation
    │
    ├──▶ /api/requests (POST, GET, GET/{id})
    │
    └──▶ Request Status State Machine
            │
            └──▶ Status Transitions:
                    PRESCRIPTION_PENDING
                        ↓ (approve)
                    PRESCRIPTION_APPROVED
                        ↓ (deliver drug)
                    DRUG_DELIVERED
                        ↓ (upload docs)
                    PENDING_POST_INFUSION_DOCS
                        ↓ (verify docs)
                    POST_INFUSION_VERIFIED
                        ↓ (close cycle)
                    CYCLE_CLOSED

Phase 4: Approval Workflow
    │
    ├──▶ Depends on: Phase 2 (OCR), Phase 3 (Requests)
    │
    ├──▶ /api/approvals/prescription
    │       └──▶ Triggers: prescription.approved or prescription.rejected
    │
    ├──▶ /api/approvals/document
    │       └──▶ Triggers: postinfusion.approved or postinfusion.rejected
    │
    ├──▶ /api/approvals/close-cycle
    │       └──▶ Triggers: cycle.closed
    │
    └──▶ Cycle Prerequisite Checks
            ├──▶ First cycle: Only prescription required
            └──▶ Subsequent cycles: Previous invoice + infusion form verified

Phase 5: N8N Integration
    │
    ├──▶ Depends on: Phase 4 (Approval triggers)
    │
    ├──▶ NotificationAgent Class
    │       │
    │       ├──▶ prescription.approved → Email
    │       ├──▶ prescription.rejected → Email
    │       ├──▶ documents.pending → Email
    │       ├──▶ postinfusion.approved → Email
    │       ├──▶ postinfusion.rejected → Email
    │       └──▶ cycle.closed → Email
    │
    └──▶ API Key Authentication (x-api-key header)

Phase 6: Dashboards
    │
    ├──▶ Depends on: Phase 3 (Requests), Phase 4 (Approvals)
    │
    ├──▶ Patient Dashboard
    │       ├──▶ /api/dashboard/patient
    │       ├──▶ Cards (Total, Pending, Approved, Completed)
    │       ├──▶ Active Requests Table
    │       ├──▶ Closed Cycles Table
    │       ├──▶ New Request Form
    │       └──▶ Document Upload UI
    │
    └──▶ Approver Dashboard
            ├──▶ /api/dashboard/approver
            ├──▶ Cards (Rx Queue, Doc Queue, Closures, Completed)
            ├──▶ Prescription Review UI (Image + JSON side-by-side)
            ├──▶ Post-Infusion Review UI
            └──▶ Approve/Reject Buttons
```

## Minimum Dependencies for MVP

```
┌─────────────────────────────────────────────────────────────┐
│ CRITICAL PATH (must exist in order):                        │
│                                                             │
│ 1. Supabase Setup                                           │
│    └──▶ Database Schema + Auth + Storage                    │
│                                                             │
│ 2. OCR Pipeline                                             │
│    └──▶ PaddleOCR/EasyOCR/Tesseract/Gemini                 │
│                                                             │
│ 3. API Endpoints                                            │
│    └──▶ /api/requests, /api/documents, /api/approvals      │
│                                                             │
│ 4. N8N Webhooks                                             │
│    └──▶ 6 email notification flows                         │
│                                                             │
│ 5. Dashboards                                               │
│    └──▶ Patient + Approver UIs                             │
│                                                             │
│ 6. End-to-End Integration                                   │
│    └──▶ Full workflow test                                 │
└─────────────────────────────────────────────────────────────┘
```

## Parallel Work Opportunities

| Can Run In Parallel | Requires Sequential |
|---------------------|---------------------|
| Supabase schema + N8N webhook setup | OCR engines must be installed before extraction |
| Frontend scaffolding + Backend API development | Request creation before approval workflow |
| Patient dashboard + Approver dashboard | OCR extraction before document upload endpoint |
| Prescription OCR + Invoice OCR + Infusion OCR (if separate files) | Status transitions before N8N notifications |
| Auth setup + Storage bucket creation | Cycle prerequisites before cycle closure |
