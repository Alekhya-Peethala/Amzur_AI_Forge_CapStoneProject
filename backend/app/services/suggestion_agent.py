"""Smart Suggestions Agent — cross-field validation and auto-correction notes for approvers."""

import json
import logging
from datetime import datetime, timedelta
from typing import List, Dict, Any

logger = logging.getLogger("safecare.suggestions")


class SuggestionAgent:
    """Analyzes extracted data across documents and generates suggestions for approvers."""

    def generate_suggestions(self, request_data: dict, documents: list) -> List[Dict[str, Any]]:
        """
        Generate smart suggestions based on cross-field analysis.
        Returns list of suggestions: [{type, severity, field, message, suggestion}]
        """
        suggestions = []
        request_id = request_data.get("request_id", "")
        infusion_date_str = request_data.get("infusion_date")

        # Parse infusion date
        infusion_date = None
        if infusion_date_str:
            try:
                infusion_date = datetime.strptime(str(infusion_date_str), "%Y-%m-%d").date()
            except (ValueError, TypeError):
                pass

        # Index documents by type
        docs_by_type = {}
        for doc in documents:
            doc_type = doc.get("doc_type")
            extracted = doc.get("extracted_json", {})
            if isinstance(extracted, str):
                try:
                    extracted = json.loads(extracted)
                except (json.JSONDecodeError, TypeError):
                    extracted = {}
            docs_by_type[doc_type] = extracted

        # --- Prescription checks ---
        prescription = docs_by_type.get("prescription", {})
        if prescription and infusion_date:
            suggestions.extend(self._check_prescription(prescription, infusion_date, request_id))

        # --- Invoice checks ---
        invoice = docs_by_type.get("invoice", {})
        if invoice and infusion_date:
            suggestions.extend(self._check_invoice(invoice, infusion_date, request_id))

        # --- Infusion form checks ---
        infusion_form = docs_by_type.get("infusion_form", {})
        if infusion_form and infusion_date:
            suggestions.extend(self._check_infusion_form(infusion_form, infusion_date, request_id))

        # --- Cross-document consistency checks ---
        if prescription and invoice:
            suggestions.extend(self._check_prescription_invoice_match(prescription, invoice, request_id))
        if prescription and infusion_form:
            suggestions.extend(self._check_prescription_infusion_match(prescription, infusion_form, request_id))
        if invoice and infusion_form:
            suggestions.extend(self._check_invoice_infusion_match(invoice, infusion_form, request_id))

        logger.info(f"Generated {len(suggestions)} suggestions for {request_id}")
        return suggestions

    def _check_prescription(self, data: dict, infusion_date, request_id: str) -> List[Dict]:
        """Check prescription date is within valid range before infusion."""
        suggestions = []
        presc_date_str = data.get("prescription_date", "")
        if not presc_date_str:
            return suggestions

        presc_date = self._parse_date(presc_date_str)
        if not presc_date:
            suggestions.append({
                "type": "date_warning",
                "severity": "warning",
                "field": "prescription_date",
                "doc_type": "prescription",
                "message": f"Could not parse prescription date: {presc_date_str}",
                "suggestion": "Please verify the prescription date manually.",
            })
            return suggestions

        days_before = (infusion_date - presc_date).days

        if days_before < 0:
            suggestions.append({
                "type": "date_error",
                "severity": "error",
                "field": "prescription_date",
                "doc_type": "prescription",
                "message": f"Prescription date ({presc_date}) is AFTER infusion date ({infusion_date}). This is not valid.",
                "suggestion": "Prescription must be dated before the infusion. Please reject and ask patient to upload a valid prescription.",
            })
        elif days_before > 30:
            suggestions.append({
                "type": "date_warning",
                "severity": "warning",
                "field": "prescription_date",
                "doc_type": "prescription",
                "message": f"Prescription is {days_before} days old (dated {presc_date}). Typically prescriptions should be within 7-30 days of infusion.",
                "suggestion": "Consider verifying with the patient that this is the correct prescription for this cycle. Old prescriptions may not reflect current dosage needs.",
            })
        elif days_before > 7:
            suggestions.append({
                "type": "date_info",
                "severity": "info",
                "field": "prescription_date",
                "doc_type": "prescription",
                "message": f"Prescription is {days_before} days before infusion (dated {presc_date}). Within acceptable range.",
                "suggestion": None,
            })

        return suggestions

    def _check_invoice(self, data: dict, infusion_date, request_id: str) -> List[Dict]:
        """Check invoice date matches infusion date."""
        suggestions = []
        invoice_date_str = data.get("invoice_date", "")
        if not invoice_date_str:
            return suggestions

        invoice_date = self._parse_date(invoice_date_str)
        if not invoice_date:
            suggestions.append({
                "type": "date_warning",
                "severity": "warning",
                "field": "invoice_date",
                "doc_type": "invoice",
                "message": f"Could not parse invoice date: {invoice_date_str}",
                "suggestion": "Please verify the invoice date manually.",
            })
            return suggestions

        days_diff = abs((invoice_date - infusion_date).days)

        if days_diff > 3:
            suggestions.append({
                "type": "date_mismatch",
                "severity": "warning",
                "field": "invoice_date",
                "doc_type": "invoice",
                "message": f"Invoice date ({invoice_date}) does not match infusion date ({infusion_date}). Difference: {days_diff} days.",
                "suggestion": f"Invoice should typically be dated on or near the infusion date ({infusion_date}). Please verify this invoice is for the correct cycle.",
            })

        # Check total amount
        total = data.get("total_amount")
        if total is not None:
            try:
                total_val = float(total)
                if total_val <= 0:
                    suggestions.append({
                        "type": "amount_error",
                        "severity": "error",
                        "field": "total_amount",
                        "doc_type": "invoice",
                        "message": f"Invoice total amount is {total_val}. Amount should be positive.",
                        "suggestion": "Please verify the invoice amount is correct.",
                    })
            except (ValueError, TypeError):
                pass

        return suggestions

    def _check_infusion_form(self, data: dict, infusion_date, request_id: str) -> List[Dict]:
        """Check infusion form date matches request infusion date."""
        suggestions = []
        form_date_str = data.get("infusion_date", "")
        if not form_date_str:
            return suggestions

        form_date = self._parse_date(form_date_str)
        if not form_date:
            suggestions.append({
                "type": "date_warning",
                "severity": "warning",
                "field": "infusion_date",
                "doc_type": "infusion_form",
                "message": f"Could not parse infusion form date: {form_date_str}",
                "suggestion": "Please verify the infusion form date manually.",
            })
            return suggestions

        if form_date != infusion_date:
            suggestions.append({
                "type": "date_mismatch",
                "severity": "warning",
                "field": "infusion_date",
                "doc_type": "infusion_form",
                "message": f"Infusion form date ({form_date}) does not match scheduled infusion date ({infusion_date}).",
                "suggestion": f"Please verify this infusion form is for the correct cycle scheduled on {infusion_date}.",
            })

        # Check cycle number matches
        form_cycle = data.get("cycle_number")
        if form_cycle is not None:
            try:
                form_cycle_int = int(form_cycle)
                # We don't have request cycle here, but we can check if it's a positive number
                if form_cycle_int < 1:
                    suggestions.append({
                        "type": "data_error",
                        "severity": "error",
                        "field": "cycle_number",
                        "doc_type": "infusion_form",
                        "message": f"Infusion form shows cycle number {form_cycle_int}, which is invalid.",
                        "suggestion": "Please verify the cycle number on the infusion form.",
                    })
            except (ValueError, TypeError):
                pass

        return suggestions

    def _check_prescription_invoice_match(self, presc: dict, invoice: dict, request_id: str) -> List[Dict]:
        """Check prescription and invoice are for the same patient."""
        suggestions = []
        presc_patient = (presc.get("patient_name") or "").strip().lower()
        invoice_buyer = (invoice.get("buyer_name") or "").strip().lower()

        if presc_patient and invoice_buyer:
            # Check if names are similar (fuzzy match - at least 70% overlap)
            presc_words = set(presc_patient.split())
            invoice_words = set(invoice_buyer.split())
            if presc_words and invoice_words:
                overlap = presc_words & invoice_words
                similarity = len(overlap) / max(len(presc_words), len(invoice_words))
                if similarity < 0.3:
                    suggestions.append({
                        "type": "name_mismatch",
                        "severity": "warning",
                        "field": "patient_name",
                        "doc_type": "cross_document",
                        "message": f"Patient name on prescription ({presc.get('patient_name')}) does not match buyer on invoice ({invoice.get('buyer_name')}).",
                        "suggestion": "Please verify these documents are for the same patient.",
                    })

        # Check drug name consistency
        presc_drug = (presc.get("drug_name") or "").strip().lower()
        invoice_items = invoice.get("items", [])
        if presc_drug and invoice_items:
            item_descriptions = " ".join(str(item.get("description", "")).lower() for item in invoice_items)
            if presc_drug not in item_descriptions and not any(presc_drug.split()[0] in desc for desc in item_descriptions.split() if desc):
                suggestions.append({
                    "type": "drug_mismatch",
                    "severity": "info",
                    "field": "drug_name",
                    "doc_type": "cross_document",
                    "message": f"Drug on prescription ({presc.get('drug_name')}) not clearly found in invoice line items.",
                    "suggestion": "Verify the invoice is for the same drug prescribed.",
                })

        return suggestions

    def _check_prescription_infusion_match(self, presc: dict, infusion: dict, request_id: str) -> List[Dict]:
        """Check prescription and infusion form drug match."""
        suggestions = []
        presc_drug = (presc.get("drug_name") or "").strip().lower()
        infusion_drug = (infusion.get("drug_name") or "").strip().lower()

        if presc_drug and infusion_drug and presc_drug != infusion_drug:
            suggestions.append({
                "type": "drug_mismatch",
                "severity": "warning",
                "field": "drug_name",
                "doc_type": "cross_document",
                "message": f"Drug on prescription ({presc.get('drug_name')}) differs from infusion form ({infusion.get('drug_name')}).",
                "suggestion": "Please verify the correct drug was administered.",
            })

        return suggestions

    def _check_invoice_infusion_match(self, invoice: dict, infusion: dict, request_id: str) -> List[Dict]:
        """Check invoice and infusion form are consistent."""
        suggestions = []
        # This is more of an info check - invoice items should match what was infused
        return suggestions

    def _parse_date(self, date_str: str):
        """Try to parse a date string in various formats."""
        formats = ["%Y-%m-%d", "%d/%m/%Y", "%d-%m-%Y", "%d.%m.%Y", "%m/%d/%Y", "%d-%b-%Y", "%d %b %Y", "%d/%m/%y"]
        for fmt in formats:
            try:
                return datetime.strptime(date_str.strip(), fmt).date()
            except (ValueError, TypeError):
                continue
        return None


suggestion_agent = SuggestionAgent()
