# PLAN.md — 2-Week Milestone Plan

## Overview

- **Duration**: 15 calendar days (2 weeks)
- **Methodology**: Phase-based with regression testing after each phase
- **Core Focus**: Invoice Extraction (highest priority)

---

## Week 1: Foundation + OCR Pipeline

### Phase 1: Project Setup (Day 1-2)
**Goal**: Working dev environment with Supabase connected

| Task | Owner | Status |
|------|-------|--------|
| Initialize Python FastAPI project | - | ⬜ |
| Initialize Next.js frontend project | - | ⬜ |
| Create Supabase project (if not exists) | - | ⬜ |
| Design and create database schema (5 tables) | - | ⬜ |
| Set up Supabase Storage buckets (prescriptions/, invoices/, infusion-forms/) | - | ⬜ |
| Configure Supabase Auth (email + Google OAuth) | - | ⬜ |
| Create .env files with Supabase URL, keys | - | ⬜ |
| Test basic API connectivity to Supabase | - | ⬜ |
| Set up N8N webhook endpoints (6 flows) | - | ⬜ |

**Gate**: API can connect to Supabase, auth works, storage buckets exist

### Phase 2: OCR Pipeline — Prescription (Day 3-4)
**Goal**: Prescription OCR working with PaddleOCR/EasyOCR

| Task | Owner | Status |
|------|-------|--------|
| Install PaddleOCR or Compatable OCR | - | ⬜ |
| Create OCR engine hierarchy class | - | ⬜ |
| Build prescription-specific extraction prompts | - | ⬜ |
| Test with provided handwritten prescription image | - | ⬜ |
| Implement confidence scoring | - | ⬜ |
| Implement Gemini fallback for low-confidence results | - | ⬜ |
| Create OCR result caching (avoid re-processing) | - | ⬜ |

**Gate**: Prescription extraction achieves ≥80% accuracy on sample image

### Phase 3: OCR Pipeline — Invoice + Infusion (Day 5-6)
**Goal**: All 3 document types extractable

| Task | Owner | Status |
|------|-------|--------|
| Build invoice-specific extraction logic | - | ⬜ |
| Handle invoice line items, GST, amounts | - | ⬜ |
| Test with provided invoice image | - | ⬜ |
| Build infusion form extraction logic | - | ⬜ |
| Test with provided infusion confirmation form | - | ⬜ |
| Implement data validation per document type | - | ⬜ |
| Create /api/documents/upload endpoint | - | ⬜ |
| Create /api/documents/{id}/ocr endpoint | - | ⬜ |

**Gate**: All 3 document types extractable, invoice ≥90% accuracy

### Phase 4: Regression Testing (Day 7)
**Goal**: All previous features still work

| Task | Owner | Status |
|------|-------|--------|
| Re-test prescription OCR | - | ⬜ |
| Re-test invoice OCR | - | ⬜ |
| Re-test infusion form OCR | - | ⬜ |
| Fix any bugs discovered | - | ⬜ |
| Update documentation | - | ⬜ |

**Gate**: All Phase 1-3 features working, no regressions

---

## Week 2: Workflow + Dashboards

### Phase 5: Request Management + Approval Workflow (Day 8-9)
**Goal**: Patients can create requests, approvers can approve/reject

| Task | Owner | Status |
|------|-------|--------|
| Create /api/requests endpoint (POST, GET) | - | ⬜ |
| Implement REQ-YYYY-NNNNNN ID generation | - | ⬜ |
| Create /api/approvals/prescription endpoint | - | ⬜ |
| Implement status transitions (PENDING → APPROVED/REJECTED) | - | ⬜ |
| Implement cycle prerequisite checks | - | ⬜ |
| Create /api/approvals/document endpoint | - | ⬜ |
| Create /api/approvals/close-cycle endpoint | - | ⬜ |
| Test complete workflow with sample data | - | ⬜ |

**Gate**: Full request lifecycle works (create → approve → verify → close)

### Phase 6: N8N Email Integration (Day 10-11)
**Goal**: All 6 notification types working

| Task | Owner | Status |
|------|-------|--------|
| Create NotificationAgent class | - | ⬜ |
| Implement prescription.approved webhook call | - | ⬜ |
| Implement prescription.rejected webhook call | - | ⬜ |
| Implement documents.pending webhook call | - | ⬜ |
| Implement postinfusion.approved webhook call | - | ⬜ |
| Implement postinfusion.rejected webhook call | - | ⬜ |
| Implement cycle.closed webhook call | - | ⬜ |
| Add x-api-key header to all N8N calls | - | ⬜ |
| Test all 6 email flows end-to-end | - | ⬜ |

**Gate**: All 6 email notifications sent and received correctly

### Phase 7: Patient Dashboard (Day 12)
**Goal**: Patient can view requests and upload documents

| Task | Owner | Status |
|------|-------|--------|
| Create patient dashboard layout | - | ⬜ |
| Implement cards (Total, Pending, Approved, Completed) | - | ⬜ |
| Implement active requests table | - | ⬜ |
| Implement closed cycles table | - | ⬜ |
| Create "New Request" form | - | ⬜ |
| Create document upload UI | - | ⬜ |
| Connect to /api/dashboard/patient endpoint | - | ⬜ |

**Gate**: Patient dashboard displays correct data, upload works

### Phase 8: Approver Dashboard (Day 13)
**Goal**: Approvers can review and approve documents

| Task | Owner | Status |
|------|-------|--------|
| Create approver dashboard layout | - | ⬜ |
| Implement cards (Prescription Queue, Doc Queue, Closures, Completed) | - | ⬜ |
| Implement prescription review UI (side-by-side: image + JSON) | - | ⬜ |
| Implement post-infusion review UI | - | ⬜ |
| Add approve/reject buttons with API calls | - | ⬜ |
| Connect to /api/dashboard/approver endpoint | - | ⬜ |

**Gate**: Approver can review documents, approve/reject, see updated queues

### Phase 9: End-to-End Integration (Day 14)
**Goal**: Complete flow works from login to cycle closure

| Task | Owner | Status |
|------|-------|--------|
| Test patient login → create request → upload prescription | - | ⬜ |
| Test approver login → review → approve prescription | - | ⬜ |
| Test email notification received | - | ⬜ |
| Test patient upload invoice + infusion form | - | ⬜ |
| Test approver verify → close cycle | - | ⬜ |
| Test cycle prerequisite enforcement | - | ⬜ |
| Fix any integration bugs | - | ⬜ |

**Gate**: Full flow works without errors

### Phase 10: Demo Preparation (Day 15)
**Goal**: Ready for final demonstration

| Task | Owner | Status |
|------|-------|--------|
| Prepare demo script (walkthrough) | - | ⬜ |
| Prepare code walkthrough notes | - | ⬜ |
| Create architecture diagram (Mermaid) | - | ⬜ |
| Document tech stack rationale | - | ⬜ |
| Test demo with sample data end-to-end | - | ⬜ |
| Clean up code, remove debug logs | - | ⬜ |
| Final regression test | - | ⬜ |

**Gate**: Demo ready, all features working, documentation complete

---

## Critical Path

```
Phase 1 (Setup) → Phase 2-3 (OCR) → Phase 5 (Workflow) → Phase 6 (N8N) → Phase 7-8 (Dashboards) → Phase 9 (E2E) → Phase 10 (Demo)
```

## Risk Mitigation

| Risk | Impact | Mitigation |
|------|--------|------------|
| Handwritten OCR accuracy low | High | Use Gemini fallback, pre-process images |
| N8N setup takes too long | Medium | Use simple webhook test first, refine later |
| Dashboard UI complexity | Medium | Keep it functional, use simple CSS grid |
| Supabase rate limits | Low | Cache OCR results, batch reads |
| Cycle logic bugs | High | Write unit tests for prerequisite checks |
