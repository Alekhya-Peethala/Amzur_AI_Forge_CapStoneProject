# PROMPT_SEQUENCES.md — Copilot Agent Mode Prompt Patterns

## OCR Extraction Prompts

### Prescription Extraction Prompt
```
Extract structured data from this medical prescription image.

Expected fields:
- patient_name: Full name of the patient
- drug_name: Name of the prescribed medication
- dosage: Dosage strength (e.g., 200mg)
- doctor_name: Prescribing doctor's name
- prescription_date: Date written (format: DD/MM/YYYY)
- diagnosis: Medical condition/diagnosis
- frequency: Dosage frequency (e.g., @ 3 weeks)

Return as JSON with these exact keys. If a field is not found, use null.
Include ocr_confidence (0.0-1.0) based on text clarity.
```

### Invoice Extraction Prompt
```
Extract structured data from this medical invoice/tax invoice.

Expected fields:
- invoice_number: Invoice or reference number
- invoice_date: Date of invoice (format: DD/MM/YYYY)
- vendor_name: Name of the supplier/vendor
- buyer_name: Name of the buyer/recipient
- items: Array of line items, each with:
  - description: Product description
  - qty: Quantity
  - hsn_code: HSN code (if present)
  - batch_no: Batch number (if present)
  - mfd_date: Manufacturing date (if present)
  - exp_date: Expiry date (if present)
  - mrp: Maximum Retail Price
  - rate: Rate per unit
  - amount: Line total
- total_amount: Grand total
- gst_rate: GST percentage (if present)
- amount_in_words: Amount in words (if present)

Return as JSON with these exact keys.
Cross-validate: sum of line item amounts should equal total_amount.
```

### Infusion Form Extraction Prompt
```
Extract structured data from this infusion confirmation form.

Expected fields:
- patient_name: Full name of the patient
- patient_code: Unique patient code/ID
- cycle_number: Treatment cycle number
- infusion_date: Date of infusion (format: DD/MM/YYYY)
- drug_name: Drug being infused
- number_of_vials: Number of vials used
- prescribing_doctor: Name of the prescribing oncologist
- hospital_name: Hospital/clinic name
- administered_by: Name of person who administered (if present)

Return as JSON with these exact keys.
```

## Validation Prompts

### Invoice Validation Prompt
```
Validate this extracted invoice JSON data:

{extracted_json}

Check:
1. All required fields are present (invoice_number, invoice_date, vendor_name, total_amount)
2. Line item amounts sum approximately equals total_amount (allow 1% tolerance for rounding)
3. Dates are valid and in reasonable range (not future, not older than 2 years)
4. Amounts are non-negative numbers
5. If GST is present, verify GST calculation is reasonable

Return:
- valid: boolean
- errors: array of validation errors
- warnings: array of non-critical issues
```

### Prescription Validation Prompt
```
Validate this extracted prescription JSON data:

{extracted_json}

Check:
1. patient_name is present and non-empty
2. drug_name is present and is a known medication
3. dosage is in valid format (number + unit)
4. doctor_name is present
5. prescription_date is valid and recent (within last 30 days)
6. All text fields have reasonable length (not OCR garbage)

Return:
- valid: boolean
- errors: array of validation errors
- warnings: array of non-critical issues
```

## Code Generation Prompts

### FastAPI Endpoint Prompt
```
Create a FastAPI endpoint for {endpoint_name}:

Method: {GET/POST/PUT/DELETE}
Path: {path}
Purpose: {purpose}

Requirements:
- Use Supabase client for database operations
- Include JWT authentication dependency
- Include role-based access control (patient/approver)
- Return proper HTTP status codes
- Include error handling

Database table: {table_name}
Fields: {field_list}
```

### React Component Prompt
```
Create a React component for {component_name}:

Purpose: {purpose}
Props: {prop_list}

Requirements:
- Use Next.js App Router conventions
- Fetch data from /api/{endpoint}
- Show loading state while fetching
- Handle error states
- Responsive design (mobile-friendly)
- Use existing CSS classes from globals.css
```

## N8N Webhook Prompts

### Webhook Call Prompt
```
Create a Python function to call N8N webhook:

Webhook URL: {webhook_url}
Event Type: {event_type}
API Key: {api_key}

Payload structure:
{
  "event": "{event_type}",
  "request_id": "{request_id}",
  "patient_email": "{patient_email}",
  "patient_name": "{patient_name}",
  "drug_name": "{drug_name}",
  "cycle_number": {cycle_number},
  "timestamp": "{iso_timestamp}",
  "additional_data": {optional_data}
}

Include:
- HTTP POST request
- x-api-key header
- Timeout handling
- Error logging
```

## Architecture Diagram Prompt

```
Generate a Mermaid architecture diagram showing:

1. Frontend (React/Next.js) → Backend (FastAPI)
2. Backend → Supabase (Database, Auth, Storage)
3. Backend → OCR Engine (PaddleOCR, Gemini)
4. Backend → N8N Webhooks (6 notification flows)
5. User roles: Patient and Approver
6. Data flow: Upload → OCR → Extract → Validate → Approve → Notify

Use proper Mermaid syntax with subgraphs for each layer.
```
