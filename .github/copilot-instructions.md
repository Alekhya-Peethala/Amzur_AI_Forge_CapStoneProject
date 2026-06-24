# Copilot Instructions — SafeCare DocExtract

## Tech Stack
- **Backend**: Python 3.11+, FastAPI, uvicorn
- **Frontend**: Next.js 14 (App Router), React 18, TypeScript
- **Database**: Supabase (PostgreSQL)
- **Auth**: Supabase Auth (Email/Password + Google OAuth)
- **Storage**: Supabase Storage
- **OCR**: PaddleOCR → EasyOCR → Tesseract → Gemini (fallback hierarchy)
- **Notifications**: N8N webhooks (email)
- **Styling**: Tailwind CSS, CSS Modules

## Folder Structure
```
SafeCare-DocExtract/
├── backend/
│   ├── app/
│   │   ├── __init__.py
│   │   ├── main.py              # FastAPI app entry
│   │   ├── config.py            # Settings, env vars
│   │   ├── models/              # Pydantic models
│   │   │   ├── __init__.py
│   │   │   ├── user.py
│   │   │   ├── request.py
│   │   │   ├── document.py
│   │   │   └── approval.py
│   │   ├── routers/             # API route handlers
│   │   │   ├── __init__.py
│   │   │   ├── auth.py
│   │   │   ├── requests.py
│   │   │   ├── documents.py
│   │   │   ├── approvals.py
│   │   │   └── dashboard.py
│   │   ├── services/            # Business logic
│   │   │   ├── __init__.py
│   │   │   ├── supabase_client.py
│   │   │   ├── ocr_engine.py
│   │   │   ├── notification_agent.py
│   │   │   ├── cycle_manager.py
│   │   │   └── validation_agent.py
│   │   └── utils/               # Helpers
│   │       ├── __init__.py
│   │       ├── auth.py
│   │       └── id_generator.py
│   ├── tests/
│   ├── requirements.txt
│   └── .env.example
├── frontend/
│   ├── src/
│   │   ├── app/
│   │   │   ├── layout.tsx
│   │   │   ├── page.tsx
│   │   │   ├── login/
│   │   │   ├── register/
│   │   │   ├── patient/
│   │   │   │   ├── dashboard/
│   │   │   │   ├── requests/
│   │   │   │   └── upload/
│   │   │   └── approver/
│   │   │       ├── dashboard/
│   │   │       └── review/
│   │   ├── components/
│   │   │   ├── ui/
│   │   │   ├── Dashboard.tsx
│   │   │   ├── RequestTable.tsx
│   │   │   ├── DocumentUpload.tsx
│   │   │   ├── OCRViewer.tsx
│   │   │   └── ApprovalButtons.tsx
│   │   └── lib/
│   │       ├── supabase.ts
│   │       └── api.ts
│   ├── public/
│   ├── package.json
│   ├── tsconfig.json
│   └── .env.local.example
├── docs/
│   ├── architecture.md
│   └── api-reference.md
├── .github/
│   └── copilot-instructions.md  # This file
├── REQUIREMENTS.md
├── SPEC.md
├── PLAN.md
├── README.md
└── .gitignore
```

## Agent Rules

### OCR Agent
- NEVER rely solely on GPT-4o for medical document OCR
- Always follow the hierarchy: PaddleOCR → EasyOCR → Tesseract → Gemini
- Always return confidence score with extraction results
- If confidence < 0.7, automatically try next engine in hierarchy
- Cache OCR results to avoid re-processing same document

### Notification Agent
- NEVER call localhost APIs from N8N
- Backend performs all business logic
- Backend calls N8N webhooks ONLY for notifications
- Always include `x-api-key: n8n-secret-abc123` header
- Handle webhook failures gracefully (log and continue)

### Cycle Manager Agent
- First cycle: Only prescription approval required
- Subsequent cycles: Previous cycle must have verified invoice + infusion form
- Never allow cycle closure without both invoice and infusion form verified
- Always check cycle prerequisites before status transitions

### Validation Agent
- Cross-validate invoice line items sum ≈ total amount (1% tolerance)
- Validate all required fields are present in extraction
- Flag anomalies for human review (don't auto-reject)
- Return both errors (blocking) and warnings (non-blocking)

## Golden Rules

1. **Medical documents are sensitive** — Never log extracted patient data
2. **OCR accuracy matters** — Always validate extraction before storing
3. **Status transitions are strict** — Never skip states in the workflow
4. **N8N is notification-only** — Never let N8N call backend APIs
5. **Test with sample images** — Use provided images for all OCR testing
6. **Regression test after every phase** — Previous features must still work
7. **Document everything** — Code comments, API docs, architecture diagrams
8. **Clean code only** — No debug prints, no commented code, no shortcuts
