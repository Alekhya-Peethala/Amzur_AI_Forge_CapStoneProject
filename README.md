# SafeCare Drug Approval & Cycle Management System

## What It Does

SafeCare is an AI-powered document extraction and approval workflow system for healthcare providers managing drug approval cycles (e.g., KEYTRUDA/pembrolizumab treatments). It automates:

1. **OCR Extraction** — Extracts structured data from prescriptions, invoices, and infusion confirmation forms
2. **Approval Workflow** — Manages the lifecycle from prescription submission to cycle closure
3. **Email Notifications** — Automatically notifies patients and approvers at each stage
4. **Cycle Management** — Tracks multi-cycle treatments with prerequisite enforcement

## How to Run

### Prerequisites
- Python 3.11+
- Node.js 18+
- Supabase account (free tier works)
- N8N instance (or use n8n cloud)
- Gemini API key (for OCR fallback)

### Backend Setup
```bash
cd backend
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env  # Fill in your Supabase keys
uvicorn app.main:app --reload --port 8000
```

### Frontend Setup
```bash
cd frontend
npm install
cp .env.local.example .env.local  # Fill in Supabase URL and anon key
npm run dev
```

### N8N Setup
1. Import the 6 workflow templates (see docs/n8n-setup.md)
2. Configure webhook URLs in backend .env
3. Set up email credentials in N8N

### Supabase Setup
1. Create a new Supabase project
2. Run the SQL migrations in `backend/migrations/`
3. Create storage buckets: `prescriptions`, `invoices`, `infusion-forms`
4. Enable Email and Google OAuth in Authentication settings

## Current Phase Status

- **Phase 1 (Setup)**: ⬜ Not started
- **Phase 2 (OCR Pipeline)**: ⬜ Not started
- **Phase 3 (Workflow)**: ⬜ Not started
- **Phase 4 (Dashboards)**: ⬜ Not started
- **Phase 5 (Integration)**: ⬜ Not started
- **Phase 6 (Demo Prep)**: ⬜ Not started

## Tech Stack

| Layer | Technology | Purpose |
|-------|-----------|---------|
| Frontend | React/Next.js | User interface |
| Backend | Python FastAPI | API server, business logic |
| Database | Supabase (PostgreSQL) | Data storage |
| Auth | Supabase Auth | User authentication |
| Storage | Supabase Storage | Document file storage |
| OCR | PaddleOCR, EasyOCR, Tesseract, Gemini | Document text extraction |
| Notifications | N8N Webhooks | Email notifications |

## Project Documentation

| Document | Purpose |
|----------|---------|
| [REQUIREMENTS.md](REQUIREMENTS.md) | Problem statement, scope, success criteria |
| [SPEC.md](SPEC.md) | Agent specs, data model, API contracts |
| [PLAN.md](PLAN.md) | 2-week milestone plan |
| [DEPENDENCIES.md](DEPENDENCIES.md) | Phase dependency graph |
| [CHECKPOINTS.md](CHECKPOINTS.md) | Gate criteria per phase |
| [DELIVERABLES.md](DELIVERABLES.md) | Final demo checklist |
| [FUTURE_VISION.md](FUTURE_VISION.md) | In-scope, out-of-scope, stretch goals |
| [MVP_PREVIEW.md](MVP_PREVIEW.md) | What MVP looks like |
| [PROMPT_SEQUENCES.md](PROMPT_SEQUENCES.md) | Copilot prompt patterns |
| [docs/architecture.md](docs/architecture.md) | Architecture diagram |

## Sample Documents

The following sample documents are provided for testing:
- `samples/prescription.jpg` — Handwritten prescription from Omega Hospitals
- `samples/invoice.jpg` — Tax invoice from Absolute Distribution Solutions
- `samples/infusion-form.jpg` — Infusion Confirmation Form from MSD/KIRAN

## License

This project is for educational purposes (AI-Forge 2026 Capstone Project).
