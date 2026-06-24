# FUTURE_VISION.md

## In-Scope Features (MVP — 2 Weeks)

These features WILL be built and demonstrated:

1. **OCR Pipeline** — PaddleOCR → EasyOCR → Tesseract → Gemini fallback for prescriptions, invoices, infusion forms
2. **Document Upload** — Supabase Storage for prescriptions/, invoices/, infusion-forms/
3. **Request Management** — Patient creates requests, system generates REQ-YYYY-NNNNNN IDs
4. **Prescription Approval Workflow** — Approve/reject with status transitions and email notifications
5. **Post-Infusion Verification** — Invoice and infusion form verification with OCR extraction
6. **Cycle Management** — Multi-cycle tracking with prerequisite enforcement
7. **N8N Email Notifications** — 6 webhook-triggered email flows
8. **Patient Dashboard** — Request status, cycle history, document upload
9. **Approver Dashboard** — Review queues, pending actions, completed approvals
10. **Authentication** — Supabase Auth (email/password + Google OAuth)
11. **RBAC** — Patient and Approver role enforcement on API, UI, navigation

## Out-of-Scope Features (Post-MVP)

These features are explicitly deferred:

| Feature | Reason |
|---------|--------|
| Real-time drug interaction checking | Requires pharmacological database integration |
| Multi-language OCR (Hindi, Telugu, etc.) | Needs separate model training/data collection |
| Mobile native apps (iOS/Android) | Separate project scope; web-first approach |
| EMR/EHR system integration | Hospital-specific; needs API contracts per vendor |
| Advanced fraud detection ML models | Requires large historical dataset not available |
| HIPAA compliance certification | Months-long process; architecture supports it |
| Payment processing for drug orders | Out of scope for document extraction project |
| AI-powered clinical notes generation | Separate NLP project |
| Batch processing for 1000+ documents | Performance optimization phase |
| Offline OCR capability | Requires edge deployment strategy |

## Stretch Goals (If Time Permits)

These are nice-to-haves that can be attempted if core features are complete:

1. **OCR Confidence Scores** — Display confidence percentage for each extracted field
2. **Batch Upload** — Upload multiple documents at once for batch processing
3. **Document Comparison** — Compare prescriptions across cycles to detect changes
4. **Audit Trail** — Log all status changes with timestamps and user IDs
5. **Export to PDF** — Generate approval summary documents as PDF
6. **Search & Filter** — Advanced search across all requests by patient, date, status
7. **Dark Mode** — UI theme toggle for approver dashboard
8. **Webhook Retry Logic** — N8N notification retry with exponential backoff
9. **OCR Pre-processing** — Image enhancement (contrast, deskew) before OCR
10. **Field-level Validation** — Cross-validate extracted fields (e.g., line items sum = total)

## Future Phases (Beyond This Project)

### Phase 2: Intelligence Layer
- Drug interaction checker using medical knowledge base
- Automatic prescription validity verification
- Anomaly detection in invoice amounts
- Patient adherence tracking across cycles

### Phase 3: Integration Layer
- Hospital EMR/EHR integration (HL7/FHIR)
- Pharmacy inventory integration
- Insurance claim automation
- Lab results integration

### Phase 4: Scale Layer
- Multi-tenant deployment for multiple hospitals
- Batch processing pipeline for bulk document handling
- Advanced analytics dashboard with ML insights
- Mobile app for patients

## Technology Evolution Path

```
MVP (Current)                    Phase 2                      Phase 3
├── PaddleOCR/EasyOCR           ├── + Medical NLP models      ├── + FHIR integration
├── Supabase (DB/Auth/Store)    ├── + Drug interaction DB     ├── + EMR connectors
├── FastAPI backend             ├── + Async processing        ├── + Event streaming
├── N8N email webhooks          ├── + N8N full workflows      ├── + Multi-channel alerts
├── React dashboards            ├── + Advanced analytics      ├── + Mobile apps
└── Gemini OCR fallback         ├── + Custom OCR fine-tuning  └── + Edge deployment
```

## Success Metrics (MVP vs Future)

| Metric | MVP Target | Future Target |
|--------|-----------|---------------|
| OCR Field Accuracy | ≥90% | ≥98% |
| Processing Time | <30s per doc | <5s per doc |
| Concurrent Users | 10-50 | 1000+ |
| Document Types | 3 (Rx, Invoice, Infusion) | 10+ |
| Cycle Support | Sequential | Parallel + branching |
| Notification Channels | Email only | Email + SMS + Push |
