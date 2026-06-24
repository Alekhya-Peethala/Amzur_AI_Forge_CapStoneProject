# SPEC.md — Agent Specifications, I/O Schemas, Data Model, API Contracts

## System Architecture

```
┌──────────────┐     ┌──────────────┐     ┌──────────────┐
│  React UI    │────▶│  FastAPI     │────▶│  Supabase    │
│  (Next.js)   │◀────│  Backend     │◀────│  (DB/Auth)   │
└──────────────┘     └──────┬───────┘     └──────────────┘
                           │
                    ┌──────▼───────┐
                    │  OCR Engine  │
                    │  (Pipeline)  │
                    └──────┬───────┘
                           │
                    ┌──────▼───────┐
                    │  N8N Webhook │
                    │  (Emails)    │
                    └──────────────┘
```

## Data Model

### Tables

#### users
```sql
CREATE TABLE users (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  email TEXT UNIQUE NOT NULL,
  full_name TEXT,
  role TEXT CHECK (role IN ('patient', 'approver')) NOT NULL DEFAULT 'patient',
  created_at TIMESTAMPTZ DEFAULT NOW(),
  updated_at TIMESTAMPTZ DEFAULT NOW()
);
```

#### requests
```sql
CREATE TABLE requests (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  request_id TEXT UNIQUE NOT NULL,  -- REQ-YYYY-NNNNNN
  patient_id UUID REFERENCES users(id),
  drug_name TEXT NOT NULL,
  cycle_number INTEGER NOT NULL,
  infusion_date DATE,
  status TEXT CHECK (status IN (
    'PRESCRIPTION_PENDING',
    'PRESCRIPTION_APPROVED',
    'PRESCRIPTION_REJECTED',
    'DRUG_DELIVERED',
    'PENDING_POST_INFUSION_DOCS',
    'POST_INFUSION_VERIFIED',
    'POST_INFUSION_REJECTED',
    'CYCLE_CLOSED'
  )) DEFAULT 'PRESCRIPTION_PENDING',
  created_at TIMESTAMPTZ DEFAULT NOW(),
  updated_at TIMESTAMPTZ DEFAULT NOW()
);
```

#### documents
```sql
CREATE TABLE documents (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  request_id UUID REFERENCES requests(id),
  doc_type TEXT CHECK (doc_type IN ('prescription', 'invoice', 'infusion_form')) NOT NULL,
  file_url TEXT NOT NULL,
  ocr_text TEXT,
  extracted_json JSONB,
  ocr_confidence DECIMAL(3,2),
  uploaded_by UUID REFERENCES users(id),
  created_at TIMESTAMPTZ DEFAULT NOW()
);
```

#### approvals
```sql
CREATE TABLE approvals (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  request_id UUID REFERENCES requests(id),
  document_id UUID REFERENCES documents(id),
  approver_id UUID REFERENCES users(id),
  action TEXT CHECK (action IN ('approved', 'rejected', 'verified')),
  notes TEXT,
  created_at TIMESTAMPTZ DEFAULT NOW()
);
```

#### cycle_status
```sql
CREATE TABLE cycle_status (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  request_id UUID REFERENCES requests(id),
  cycle_number INTEGER NOT NULL,
  prescription_verified BOOLEAN DEFAULT FALSE,
  invoice_verified BOOLEAN DEFAULT FALSE,
  infusion_form_verified BOOLEAN DEFAULT FALSE,
  cycle_closed BOOLEAN DEFAULT FALSE,
  closed_by UUID REFERENCES users(id),
  closed_at TIMESTAMPTZ,
  created_at TIMESTAMPTZ DEFAULT NOW()
);
```

## API Contracts

### Auth Endpoints

#### POST /api/auth/register
```json
{
  "email": "string",
  "password": "string",
  "full_name": "string",
  "role": "patient" | "approver"
}
```
Response:
```json
{
  "user": { "id": "uuid", "email": "string", "role": "string" },
  "token": "string"
}
```

#### POST /api/auth/login
```json
{
  "email": "string",
  "password": "string"
}
```
Response:
```json
{
  "user": { "id": "uuid", "email": "string", "role": "string" },
  "token": "string"
}
```

### Request Endpoints

#### POST /api/requests
```json
{
  "drug_name": "string",
  "cycle_number": "integer",
  "infusion_date": "YYYY-MM-DD"
}
```
Response:
```json
{
  "request_id": "REQ-2026-000001",
  "status": "PRESCRIPTION_PENDING"
}
```

#### GET /api/requests
Response:
```json
{
  "requests": [
    {
      "request_id": "REQ-2026-000001",
      "drug_name": "KEYTRUDA",
      "cycle_number": 1,
      "status": "PRESCRIPTION_APPROVED",
      "created_at": "2026-01-28T10:00:00Z"
    }
  ]
}
```

#### GET /api/requests/{request_id}
Response:
```json
{
  "request_id": "REQ-2026-000001",
  "drug_name": "KEYTRUDA",
  "cycle_number": 1,
  "status": "PRESCRIPTION_APPROVED",
  "documents": [
    {
      "id": "uuid",
      "doc_type": "prescription",
      "file_url": "https://supabase.co/storage/...",
      "ocr_text": "...",
      "extracted_json": {},
      "ocr_confidence": 0.87
    }
  ],
  "approvals": [
    {
      "approver": "dr.venkatesh@omega.com",
      "action": "approved",
      "created_at": "2026-01-29T14:30:00Z"
    }
  ]
}
```

### Document Endpoints

#### POST /api/documents/upload
```json
{
  "request_id": "string",
  "doc_type": "prescription" | "invoice" | "infusion_form",
  "file": "binary"
}
```
Response:
```json
{
  "document_id": "uuid",
  "file_url": "https://supabase.co/storage/...",
  "ocr_status": "processing"
}
```

#### GET /api/documents/{document_id}/ocr
Response:
```json
{
  "document_id": "uuid",
  "ocr_text": "raw extracted text...",
  "extracted_json": {
    "patient_name": "P. Vijaya Lakshmi",
    "drug_name": "Pembrolizumab",
    "dosage": "200mg"
  },
  "ocr_confidence": 0.87,
  "ocr_engine": "paddleocr"
}
```

### Approval Endpoints

#### POST /api/approvals/prescription
```json
{
  "request_id": "string",
  "action": "approved" | "rejected",
  "notes": "string (optional)"
}
```
Response:
```json
{
  "status": "PRESCRIPTION_APPROVED",
  "notification_sent": true
}
```

#### POST /api/approvals/document
```json
{
  "request_id": "string",
  "doc_type": "invoice" | "infusion_form",
  "action": "verified" | "rejected",
  "notes": "string (optional)"
}
```
Response:
```json
{
  "status": "POST_INFUSION_VERIFIED",
  "notification_sent": true
}
```

#### POST /api/approvals/close-cycle
```json
{
  "request_id": "string"
}
```
Response:
```json
{
  "status": "CYCLE_CLOSED",
  "notification_sent": true
}
```

### Dashboard Endpoints

#### GET /api/dashboard/patient
Response:
```json
{
  "cards": {
    "total_requests": 3,
    "pending": 1,
    "approved": 1,
    "completed_cycles": 1
  },
  "active_requests": [...],
  "closed_cycles": [...]
}
```

#### GET /api/dashboard/approver
Response:
```json
{
  "cards": {
    "pending_prescriptions": 2,
    "pending_documents": 3,
    "pending_closures": 1,
    "completed_closures": 5
  },
  "prescription_queue": [...],
  "post_infusion_queue": [...]
}
```

## Agent Specifications

### OCR Agent
- **Purpose**: Extract structured data from medical documents
- **Input**: Document file (PDF/JPG/PNG)
- **Output**: `{ ocr_text: string, extracted_json: object, confidence: float, engine: string }`
- **Hierarchy**: PaddleOCR → EasyOCR → Tesseract → Gemini (fallback)
- **Retry Logic**: If confidence < 0.7, try next engine in hierarchy

### Notification Agent
- **Purpose**: Trigger N8N webhooks for email notifications
- **Input**: Event type + request data
- **Output**: `{ sent: boolean, response_code: int }`
- **Events**: prescription.approved, prescription.rejected, documents.pending, postinfusion.approved, postinfusion.rejected, cycle.closed
- **Security**: Include `x-api-key: n8n-secret-abc123` header

### Cycle Manager Agent
- **Purpose**: Enforce cycle prerequisites and manage status transitions
- **Input**: Request ID + action
- **Output**: `{ new_status: string, valid: boolean, message: string }`
- **Rules**:
  - First cycle: Only prescription required
  - Subsequent cycles: Previous cycle must have verified invoice + infusion form
  - Cannot close cycle without both invoice and infusion form verified

### Validation Agent
- **Purpose**: Cross-validate extracted data
- **Input**: Extracted JSON + document type
- **Output**: `{ valid: boolean, errors: string[], warnings: string[] }`
- **Checks**:
  - Invoice: line items sum ≈ total amount
  - Prescription: required fields present (patient_name, drug_name, dosage)
  - Infusion form: cycle number matches request, date is valid
