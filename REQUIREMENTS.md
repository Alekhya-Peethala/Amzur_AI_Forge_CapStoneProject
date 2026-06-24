# REQUIREMENTS.md

## Problem Statement

Healthcare providers managing drug approval workflows (e.g., KEYTRUDA/pembrolizumab treatments) currently rely on manual document handling for prescriptions, invoices, and infusion confirmation forms. This process is slow, error-prone, and creates delays in patient care. The SafeCare Drug Approval & Cycle Management System automates OCR extraction from these medical documents, validates data, and manages the approval lifecycle — reducing processing time from days to minutes while ensuring compliance and audit trails.

## In-Scope Features (Will Be Built & Demoed)

1. **Prescription OCR Extraction** — Extract patient name, drug name, dosage, doctor name, and date from handwritten/printed prescriptions using PaddleOCR/EasyOCR with Gemini fallback
2. **Invoice OCR Extraction** — Extract invoice number, date, vendor name, line items, amounts, and GST from medical invoices (primary focus)
3. **Infusion Form OCR Extraction** — Extract patient name, infusion date, cycle number, administered-by from infusion confirmation forms
4. **Patient Request Creation** — Patients can create drug approval requests with cycle number and infusion date
5. **Document Upload** — Upload prescriptions, invoices, and infusion forms to Supabase Storage
6. **Approver Review Dashboard** — Side-by-side view of original document and extracted JSON for verification
7. **Prescription Approval/Rejection** — Approvers can approve or reject prescriptions with status updates
8. **Invoice & Infusion Form Verification** — Approvers verify post-infusion documents
9. **Cycle Management** — Track multi-cycle treatments with prerequisites (previous cycle docs must be verified before next approval)
10. **N8N Email Notifications** — Trigger emails for approval, rejection, missing documents, and cycle closure
11. **Patient Dashboard** — View requests, status, and cycle history
12. **Approver Dashboard** — View pending reviews, queues, and completed approvals
13. **Authentication** — Email/password login and Google OAuth via Supabase
14. **RBAC** — Role-based access control for Patient and Approver roles

## Out-of-Scope Features (Will NOT Be Built)

1. **Real-time meeting transcription** — Not part of document extraction scope (Project 1)
2. **API documentation parsing** — Out of scope (Project 2)
3. **Mobile native app** — Web-only for this phase; native apps require separate project
4. **AI-powered fraud detection** — Would require historical claim data not available in 2 weeks
5. **Multi-language OCR** — English-only for MVP; Hindi/regional languages need separate training
6. **Drug interaction checking** — Requires pharmacological database integration, out of scope
7. **Payment processing** — No financial transactions in this phase
8. **Advanced analytics/ML predictions** — Dashboard analytics only, no predictive models
9. **HIPAA compliance certification** — Architecture supports it, but formal certification takes months
10. **Integration with hospital EMR systems** — Standalone system for this phase

## Assumptions

### Environment Assumptions
- Development environment: Python 3.11+, Node.js 18+
- Supabase project already provisioned (database, auth, storage)
- N8N instance accessible for webhook notifications
- Gemini API key available for OCR fallback

### Data Assumptions
- Documents are uploaded as PDF, JPG, or PNG
- Prescriptions are handwritten or printed English text
- Invoices follow Indian medical invoice format (with GST)
- Infusion forms are printed/typed (not handwritten)
- Sample documents available for testing (3 provided)

### User Assumptions
- Patients have basic digital literacy
- Approvers are trained staff familiar with document verification
- Users have modern browsers (Chrome, Firefox, Edge)

### Integration Assumptions
- Supabase handles all auth, database, and storage
- N8N handles all email notifications via webhooks
- Backend is Python FastAPI running locally or on a server
- No localhost calls from N8N to backend (webhook-only architecture)

### LLM Assumptions
- Gemini used only as OCR fallback (not primary extractor)
- No GPT-4o for medical document OCR (compliance restrictions)
- OCR hierarchy: PaddleOCR → EasyOCR → Tesseract → Gemini (last resort)

## Success Criteria

1. **OCR Accuracy** — Invoice extraction achieves ≥90% field accuracy on provided sample documents
2. **End-to-End Flow** — Complete cycle from patient request → prescription approval → post-infusion docs → cycle closure works without errors
3. **Notification Delivery** — N8N emails are triggered and delivered for all 6 event types (approved, rejected, pending, verified, correction, closed)
4. **Dashboard Functionality** — Both patient and approver dashboards display correct data from Supabase within 2 seconds
5. **Cycle Logic** — System correctly enforces prerequisite checks (cannot approve next cycle without verified previous cycle docs)

## 2-Week Capacity Reality Check

### Week 1: Foundation + Core OCR
- Day 1-2: Project setup, Supabase schema, auth, FastAPI scaffolding
- Day 3-4: Prescription OCR with PaddleOCR/EasyOCR
- Day 5-6: Invoice OCR (primary focus) + Infusion form OCR
- Day 7: Integration testing, bug fixes

### Week 2: Workflow + Dashboards
- Day 8-9: Approval workflow, cycle management logic
- Day 10-11: N8N email integration, notification flows
- Day 12-13: Patient and Approver dashboards (React/Next.js)
- Day 14: End-to-end testing, demo preparation
- Day 15: Buffer for bugs, documentation, final demo

### Risk Factors
- Handwritten prescription OCR may need extra tuning (use provided sample images)
- N8N webhook setup could take time if unfamiliar
- Dashboard UI complexity — keep it functional, not fancy

## Deliverables List

See separate document: `DELIVERABLES.md`
