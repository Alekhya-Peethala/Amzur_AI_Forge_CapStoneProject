-- Add OCR attempts tracking column
ALTER TABLE documents ADD COLUMN IF NOT EXISTS ocr_attempts JSONB DEFAULT '[]'::jsonb;

-- Comment for clarity
COMMENT ON COLUMN documents.ocr_attempts IS 'Full chain of OCR engine attempts with confidence scores and fallback reasons';
