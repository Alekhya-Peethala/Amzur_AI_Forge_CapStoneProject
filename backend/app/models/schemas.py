"""Pydantic models for API requests and responses."""

from pydantic import BaseModel, EmailStr
from typing import Optional, List, Any
from datetime import datetime, date
from decimal import Decimal


class UserCreate(BaseModel):
    email: str
    password: str
    full_name: str
    role: str = "patient"


class UserLogin(BaseModel):
    email: str
    password: str


class UserResponse(BaseModel):
    id: str
    email: str
    full_name: str
    role: str
    created_at: datetime


class AuthResponse(BaseModel):
    user: UserResponse
    token: str


class RequestCreate(BaseModel):
    drug_name: str
    cycle_number: int
    infusion_date: date


class RequestResponse(BaseModel):
    request_id: str
    drug_name: str
    cycle_number: int
    infusion_date: Optional[date]
    status: str
    created_at: datetime


class RequestDetail(BaseModel):
    request_id: str
    drug_name: str
    cycle_number: int
    infusion_date: Optional[date]
    status: str
    documents: List[dict] = []
    approvals: List[dict] = []
    created_at: datetime


class DocumentUpload(BaseModel):
    request_id: str
    doc_type: str  # prescription, invoice, infusion_form


class OCRResult(BaseModel):
    document_id: str
    ocr_text: str
    extracted_json: dict
    ocr_confidence: float
    ocr_engine: str


class ApprovalAction(BaseModel):
    request_id: str
    action: str  # approved, rejected, verified
    notes: Optional[str] = None


class DashboardCards(BaseModel):
    total_requests: int = 0
    pending: int = 0
    approved: int = 0
    completed_cycles: int = 0
    pending_prescriptions: int = 0
    pending_documents: int = 0
    pending_closures: int = 0
    completed_closures: int = 0


class DashboardResponse(BaseModel):
    cards: DashboardCards
    active_requests: List[dict] = []
    closed_cycles: List[dict] = []
    prescription_queue: List[dict] = []
    post_infusion_queue: List[dict] = []


class HealthResponse(BaseModel):
    status: str
    app: str
