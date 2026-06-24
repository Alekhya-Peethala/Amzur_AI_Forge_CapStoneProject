-- SafeCare DocExtract Database Schema
-- Run this in Supabase SQL Editor

-- Users table (extends Supabase auth.users)
CREATE TABLE IF NOT EXISTS users (
  id UUID PRIMARY KEY REFERENCES auth.users(id) ON DELETE CASCADE,
  email TEXT UNIQUE NOT NULL,
  full_name TEXT,
  role TEXT CHECK (role IN ('patient', 'approver')) NOT NULL DEFAULT 'patient',
  provider TEXT DEFAULT 'email',
  avatar_url TEXT,
  created_at TIMESTAMPTZ DEFAULT NOW(),
  updated_at TIMESTAMPTZ DEFAULT NOW()
);

-- Auto-create user profile on signup
CREATE OR REPLACE FUNCTION handle_new_user()
RETURNS TRIGGER AS $$
BEGIN
  INSERT INTO public.users (id, email, full_name, role, provider, avatar_url)
  VALUES (
    NEW.id,
    NEW.email,
    COALESCE(NEW.raw_user_meta_data->>'full_name', NEW.raw_user_meta_data->>'name', ''),
    COALESCE(NEW.raw_user_meta_data->>'role', 'patient'),
    COALESCE(NEW.raw_app_meta_data->>'provider', 'email'),
    COALESCE(NEW.raw_user_meta_data->>'avatar_url', NEW.raw_user_meta_data->>'picture', '')
  );
  RETURN NEW;
END;
$$ LANGUAGE plpgsql SECURITY DEFINER;

CREATE OR REPLACE TRIGGER on_auth_user_created
  AFTER INSERT ON auth.users
  FOR EACH ROW EXECUTE FUNCTION handle_new_user();

-- Drug approval requests
CREATE TABLE IF NOT EXISTS requests (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  request_id TEXT UNIQUE NOT NULL,
  patient_id UUID REFERENCES users(id) ON DELETE CASCADE,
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

-- Uploaded documents with OCR results
CREATE TABLE IF NOT EXISTS documents (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  request_uuid UUID REFERENCES requests(id) ON DELETE CASCADE,
  doc_type TEXT CHECK (doc_type IN ('prescription', 'invoice', 'infusion_form')) NOT NULL,
  file_url TEXT NOT NULL,
  file_name TEXT,
  ocr_text TEXT,
  extracted_json JSONB,
  ocr_confidence DECIMAL(3,2),
  ocr_engine TEXT,
  uploaded_by UUID REFERENCES users(id),
  created_at TIMESTAMPTZ DEFAULT NOW()
);

-- Approval actions
CREATE TABLE IF NOT EXISTS approvals (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  request_uuid UUID REFERENCES requests(id) ON DELETE CASCADE,
  document_uuid UUID REFERENCES documents(id),
  approver_id UUID REFERENCES users(id),
  action TEXT CHECK (action IN ('approved', 'rejected', 'verified')),
  notes TEXT,
  created_at TIMESTAMPTZ DEFAULT NOW()
);

-- Cycle tracking
CREATE TABLE IF NOT EXISTS cycle_status (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  request_uuid UUID REFERENCES requests(id) ON DELETE CASCADE,
  cycle_number INTEGER NOT NULL,
  prescription_verified BOOLEAN DEFAULT FALSE,
  invoice_verified BOOLEAN DEFAULT FALSE,
  infusion_form_verified BOOLEAN DEFAULT FALSE,
  cycle_closed BOOLEAN DEFAULT FALSE,
  closed_by UUID REFERENCES users(id),
  closed_at TIMESTAMPTZ,
  created_at TIMESTAMPTZ DEFAULT NOW(),
  UNIQUE(request_uuid, cycle_number)
);

-- Indexes
CREATE INDEX IF NOT EXISTS idx_requests_patient ON requests(patient_id);
CREATE INDEX IF NOT EXISTS idx_requests_status ON requests(status);
CREATE INDEX IF NOT EXISTS idx_documents_request ON documents(request_uuid);
CREATE INDEX IF NOT EXISTS idx_approvals_request ON approvals(request_uuid);
CREATE INDEX IF NOT EXISTS idx_cycle_status_request ON cycle_status(request_uuid);

-- Row Level Security
ALTER TABLE users ENABLE ROW LEVEL SECURITY;
ALTER TABLE requests ENABLE ROW LEVEL SECURITY;
ALTER TABLE documents ENABLE ROW LEVEL SECURITY;
ALTER TABLE approvals ENABLE ROW LEVEL SECURITY;
ALTER TABLE cycle_status ENABLE ROW LEVEL SECURITY;

CREATE POLICY "Users can view own profile" ON users
  FOR SELECT USING (auth.uid() = id);

CREATE POLICY "Users can update own profile" ON users
  FOR UPDATE USING (auth.uid() = id);

CREATE POLICY "Patients can view own requests" ON requests
  FOR SELECT USING (auth.uid() = patient_id);

CREATE POLICY "Patients can create requests" ON requests
  FOR INSERT WITH CHECK (auth.uid() = patient_id);

CREATE POLICY "Approvers can view all requests" ON requests
  FOR SELECT USING (
    EXISTS (SELECT 1 FROM users WHERE id = auth.uid() AND role = 'approver')
  );

CREATE POLICY "Approvers can update requests" ON requests
  FOR UPDATE USING (
    EXISTS (SELECT 1 FROM users WHERE id = auth.uid() AND role = 'approver')
  );

CREATE POLICY "Users can view request documents" ON documents
  FOR SELECT USING (
    EXISTS (SELECT 1 FROM requests WHERE id = request_uuid AND patient_id = auth.uid())
    OR EXISTS (SELECT 1 FROM users WHERE id = auth.uid() AND role = 'approver')
  );

CREATE POLICY "Patients can upload documents" ON documents
  FOR INSERT WITH CHECK (
    EXISTS (SELECT 1 FROM requests WHERE id = request_uuid AND patient_id = auth.uid())
  );

CREATE POLICY "Approvers can insert approvals" ON approvals
  FOR INSERT WITH CHECK (
    EXISTS (SELECT 1 FROM users WHERE id = auth.uid() AND role = 'approver')
  );

CREATE POLICY "Approvers can view approvals" ON approvals
  FOR SELECT USING (
    EXISTS (SELECT 1 FROM users WHERE id = auth.uid() AND role = 'approver')
  );

CREATE POLICY "View cycle status" ON cycle_status
  FOR SELECT USING (
    EXISTS (SELECT 1 FROM requests WHERE id = request_uuid AND patient_id = auth.uid())
    OR EXISTS (SELECT 1 FROM users WHERE id = auth.uid() AND role = 'approver')
  );

CREATE POLICY "Approvers can update cycle status" ON cycle_status
  FOR UPDATE USING (
    EXISTS (SELECT 1 FROM users WHERE id = auth.uid() AND role = 'approver')
  );

CREATE POLICY "Approvers can insert cycle status" ON cycle_status
  FOR INSERT WITH CHECK (
    EXISTS (SELECT 1 FROM users WHERE id = auth.uid() AND role = 'approver')
  );
