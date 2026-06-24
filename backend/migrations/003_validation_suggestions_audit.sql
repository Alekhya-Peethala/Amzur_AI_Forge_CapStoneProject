-- Migration 003: Validation, Smart Suggestions, Audit Trail
-- Run this in Supabase SQL Editor

-- Add validation columns to documents table
ALTER TABLE documents ADD COLUMN IF NOT EXISTS validation_status TEXT DEFAULT 'unknown';
ALTER TABLE documents ADD COLUMN IF NOT EXISTS validation_errors JSONB DEFAULT '[]'::jsonb;
ALTER TABLE documents ADD COLUMN IF NOT EXISTS validation_warnings JSONB DEFAULT '[]'::jsonb;

-- Add smart suggestions column to documents table
ALTER TABLE documents ADD COLUMN IF NOT EXISTS smart_suggestions JSONB DEFAULT '[]'::jsonb;

-- Status history / audit trail table
CREATE TABLE IF NOT EXISTS status_history (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  request_uuid UUID REFERENCES requests(id) ON DELETE CASCADE,
  from_status TEXT,
  to_status TEXT NOT NULL,
  changed_by UUID REFERENCES users(id),
  changed_by_email TEXT,
  notes TEXT,
  created_at TIMESTAMPTZ DEFAULT NOW()
);

-- Indexes for new tables
CREATE INDEX IF NOT EXISTS idx_status_history_request ON status_history(request_uuid);

-- RLS for status_history
ALTER TABLE status_history ENABLE ROW LEVEL SECURITY;

CREATE POLICY "Patients can view own request history" ON status_history
  FOR SELECT USING (
    EXISTS (SELECT 1 FROM requests WHERE id = request_uuid AND patient_id = auth.uid())
  );

CREATE POLICY "Approvers can view all history" ON status_history
  FOR SELECT USING (
    EXISTS (SELECT 1 FROM users WHERE id = auth.uid() AND role = 'approver')
  );

CREATE POLICY "System can insert history" ON status_history
  FOR INSERT WITH CHECK (true);
