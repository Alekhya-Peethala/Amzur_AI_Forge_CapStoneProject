# Architecture Diagram — SafeCare DocExtract

## System Architecture (Mermaid)

```mermaid
graph TB
    subgraph Frontend["Frontend Layer"]
        UI["React/Next.js UI"]
        PatientDash["Patient Dashboard"]
        ApproverDash["Approver Dashboard"]
        UploadUI["Document Upload"]
        ReviewUI["Document Review"]
    end

    subgraph Backend["Backend Layer - FastAPI"]
        API["API Gateway"]
        AuthSvc["Auth Service"]
        RequestSvc["Request Service"]
        DocSvc["Document Service"]
        ApprovalSvc["Approval Service"]
        DashboardSvc["Dashboard Service"]
    end

    subgraph OCR["OCR Pipeline"]
        OCR hierarchy["OCR Engine Hierarchy"]
        Paddle["PaddleOCR"]
        Easy["EasyOCR"]
        Tesseract["Tesseract"]
        Gemini["Gemini (Fallback)"]
        Validator["Validation Agent"]
    end

    subgraph Agents["AI Agents"]
        NotifAgent["Notification Agent"]
        CycleAgent["Cycle Manager Agent"]
        ValidAgent["Validation Agent"]
    end

    subgraph Supabase["Supabase Services"]
        DB[("PostgreSQL DB")]
        Auth["Supabase Auth"]
        Storage["Supabase Storage"]
        Buckets["prescriptions/\ninvoices/\ninfusion-forms/"]
    end

    subgraph N8N["N8N Webhooks"]
        Webhook1["prescription.approved"]
        Webhook2["prescription.rejected"]
        Webhook3["documents.pending"]
        Webhook4["postinfusion.approved"]
        Webhook5["postinfusion.rejected"]
        Webhook6["cycle.closed"]
    end

    subgraph Email["Email Service"]
        SMTP["Email Delivery"]
    end

    subgraph Users["User Roles"]
        Patient["Patient"]
        Approver["Approver"]
    end

    %% Frontend to Backend
    UI --> API
    PatientDash --> API
    ApproverDash --> API
    UploadUI --> API
    ReviewUI --> API

    %% Backend to Supabase
    API --> Auth
    API --> DB
    API --> Storage
    Storage --> Buckets

    %% Backend to OCR
    API --> DocSvc
    DocSvc --> OCR hierarchy
    OCR hierarchy --> Paddle
    OCR hierarchy --> Easy
    OCR hierarchy --> Tesseract
    OCR hierarchy --> Gemini
    OCR hierarchy --> Validator

    %% Backend to Agents
    API --> NotifAgent
    API --> CycleAgent
    DocSvc --> ValidAgent

    %% Agents to N8N
    NotifAgent --> Webhook1
    NotifAgent --> Webhook2
    NotifAgent --> Webhook3
    NotifAgent --> Webhook4
    NotifAgent --> Webhook5
    NotifAgent --> Webhook6

    %% N8N to Email
    Webhook1 --> SMTP
    Webhook2 --> SMTP
    Webhook3 --> SMTP
    Webhook4 --> SMTP
    Webhook5 --> SMTP
    Webhook6 --> SMTP

    %% Users
    Patient --> UI
    Approver --> UI
```

## Data Flow Diagram

```mermaid
sequenceDiagram
    participant P as Patient
    participant A as Approver
    participant BE as Backend (FastAPI)
    participant OCR as OCR Engine
    participant SB as Supabase
    participant N8N as N8N Webhooks
    participant E as Email

    Note over P,E: Phase 1: Prescription Submission
    P->>BE: Create Request (drug, cycle, date)
    BE->>SB: Insert request (REQ-YYYY-NNNNNN)
    BE-->>P: Request ID returned
    P->>BE: Upload Prescription
    BE->>SB: Store in prescriptions/
    BE->>OCR: Extract prescription data
    OCR-->>BE: {patient_name, drug_name, dosage, ...}
    BE->>SB: Store OCR results
    BE-->>P: Upload successful

    Note over P,E: Phase 2: Prescription Approval
    A->>BE: View prescription review queue
    BE->>SB: Fetch pending requests
    SB-->>BE: Request list
    BE-->>A: Show image + extracted JSON
    A->>BE: Approve Prescription
    BE->>SB: Update status → PRESCRIPTION_APPROVED
    BE->>N8N: POST webhook (prescription.approved)
    N8N->>E: Send approval email
    E-->>P: "Prescription approved"

    Note over P,E: Phase 3: Post-Infusion Documents
    P->>BE: Upload Invoice
    BE->>SB: Store in invoices/
    BE->>OCR: Extract invoice data
    OCR-->>BE: {invoice_number, amount, ...}
    BE->>SB: Store OCR results

    P->>BE: Upload Infusion Form
    BE->>SB: Store in infusion-forms/
    BE->>OCR: Extract infusion data
    OCR-->>BE: {infusion_date, cycle_number, ...}
    BE->>SB: Store OCR results

    Note over P,E: Phase 4: Verification & Closure
    A->>BE: View post-infusion queue
    BE-->>A: Show invoice + infusion form
    A->>BE: Verify Invoice
    BE->>SB: Update status → POST_INFUSION_VERIFIED
    A->>BE: Verify Infusion Form
    BE->>SB: Update status → POST_INFUSION_VERIFIED

    A->>BE: Close Cycle
    BE->>SB: Update status → CYCLE_CLOSED
    BE->>N8N: POST webhook (cycle.closed)
    N8N->>E: Send completion email
    E-->>P: "Cycle completed and closed"
```

## OCR Engine Hierarchy

```mermaid
graph LR
    Input["Document Image"] --> Paddle["PaddleOCR"]
    Paddle -->|confidence >= 0.7| Output["Extraction Result"]
    Paddle -->|confidence < 0.7| Easy["EasyOCR"]
    Easy -->|confidence >= 0.7| Output
    Easy -->|confidence < 0.7| Tesseract["Tesseract"]
    Tesseract -->|confidence >= 0.7| Output
    Tesseract -->|confidence < 0.7| Gemini["Gemini API"]
    Gemini --> Output

    style Paddle fill:#4CAF50,color:white
    style Easy fill:#8BC34A,color:white
    style Tesseract fill:#FFC107,color:black
    style Gemini fill:#FF9800,color:white
```

## Status State Machine

```mermaid
stateDiagram-v2
    [*] --> PRESCRIPTION_PENDING: Patient creates request

    PRESCRIPTION_PENDING --> PRESCRIPTION_APPROVED: Approver approves
    PRESCRIPTION_PENDING --> PRESCRIPTION_REJECTED: Approver rejects

    PRESCRIPTION_REJECTED --> PRESCRIPTION_PENDING: Patient re-uploads

    PRESCRIPTION_APPROVED --> DRUG_DELIVERED: Drug delivered

    DRUG_DELIVERED --> PENDING_POST_INFUSION_DOCS: Patient uploads docs

    PENDING_POST_INFUSION_DOCS --> POST_INFUSION_VERIFIED: Approver verifies
    PENDING_POST_INFUSION_DOCS --> POST_INFUSION_REJECTED: Approver rejects

    POST_INFUSION_REJECTED --> PENDING_POST_INFUSION_DOCS: Patient re-uploads

    POST_INFUSION_VERIFIED --> CYCLE_CLOSED: Approver closes cycle

    CYCLE_CLOSED --> [*]
```

## Deployment Architecture

```mermaid
graph TB
    subgraph Local["Local Development"]
        FE["Next.js :3000"]
        BE["FastAPI :8000"]
        BE --> OCR_L["OCR Engines (Local)"]
    end

    subgraph Cloud["Cloud Services"]
        SB["Supabase"]
        N8N["N8N"]
        GEMINI["Gemini API"]
    end

    subgraph Email["Email"]
        SMTP["SMTP Server"]
    end

    FE --> BE
    BE --> SB
    BE --> GEMINI
    BE --> N8N
    N8N --> SMTP

    style Local fill:#E3F2FD
    style Cloud fill:#E8F5E9
    style Email fill:#FFF3E0
```
