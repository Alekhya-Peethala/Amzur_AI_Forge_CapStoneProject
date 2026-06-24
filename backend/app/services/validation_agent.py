"""Validation Agent — cross-validates extracted OCR data."""

import logging
from typing import Tuple, List

logger = logging.getLogger(__name__)


class ValidationAgent:
    """Validates extracted data from OCR results."""

    def validate_prescription(self, data: dict) -> Tuple[bool, List[str], List[str]]:
        """
        Validate extracted prescription data.

        Returns:
            (valid, errors, warnings)
        """
        errors = []
        warnings = []

        # Required fields
        required = ["patient_name", "drug_name", "dosage", "doctor_name"]
        for field in required:
            if not data.get(field):
                errors.append(f"Missing required field: {field}")

        # Validate dosage format
        dosage = data.get("dosage", "")
        if dosage and not any(unit in dosage.lower() for unit in ["mg", "ml", "g", "mcg"]):
            warnings.append(f"Dosage format may be incorrect: {dosage}")

        # Validate date
        prescription_date = data.get("prescription_date", "")
        if prescription_date:
            # Basic date format check
            if not any(sep in prescription_date for sep in ["/", "-", "."]):
                warnings.append(f"Date format may be incorrect: {prescription_date}")

        # Check for OCR garbage (very short or very long fields)
        for field in ["patient_name", "doctor_name"]:
            value = data.get(field, "")
            if value and len(value) > 100:
                warnings.append(f"{field} seems too long, possible OCR error")

        return len(errors) == 0, errors, warnings

    def validate_invoice(self, data: dict) -> Tuple[bool, List[str], List[str]]:
        """
        Validate extracted invoice data.

        Returns:
            (valid, errors, warnings)
        """
        errors = []
        warnings = []

        # Required fields
        required = ["invoice_number", "invoice_date", "vendor_name", "total_amount"]
        for field in required:
            if not data.get(field):
                errors.append(f"Missing required field: {field}")

        # Validate total amount
        total = data.get("total_amount")
        if total is not None:
            try:
                total_float = float(total)
                if total_float < 0:
                    errors.append("Total amount cannot be negative")
            except (ValueError, TypeError):
                errors.append(f"Invalid total amount: {total}")

        # Validate line items sum
        items = data.get("items", [])
        if items and total is not None:
            try:
                item_sum = sum(float(item.get("amount", 0)) for item in items)
                total_float = float(total)
                # Allow 1% tolerance for rounding
                if abs(item_sum - total_float) > total_float * 0.01 + 0.01:
                    warnings.append(
                        f"Line items sum ({item_sum}) doesn't match total ({total_float})"
                    )
            except (ValueError, TypeError):
                warnings.append("Could not validate line items sum")

        # Validate date
        invoice_date = data.get("invoice_date", "")
        if invoice_date:
            if not any(sep in invoice_date for sep in ["/", "-", "."]):
                warnings.append(f"Date format may be incorrect: {invoice_date}")

        return len(errors) == 0, errors, warnings

    def validate_infusion_form(self, data: dict) -> Tuple[bool, List[str], List[str]]:
        """
        Validate extracted infusion form data.

        Returns:
            (valid, errors, warnings)
        """
        errors = []
        warnings = []

        # Required fields
        required = ["patient_name", "infusion_date", "cycle_number"]
        for field in required:
            if not data.get(field):
                errors.append(f"Missing required field: {field}")

        # Validate cycle number
        cycle = data.get("cycle_number")
        if cycle is not None:
            try:
                cycle_int = int(cycle)
                if cycle_int < 1:
                    errors.append("Cycle number must be positive")
            except (ValueError, TypeError):
                errors.append(f"Invalid cycle number: {cycle}")

        # Validate date
        infusion_date = data.get("infusion_date", "")
        if infusion_date:
            if not any(sep in infusion_date for sep in ["/", "-", "."]):
                warnings.append(f"Date format may be incorrect: {infusion_date}")

        return len(errors) == 0, errors, warnings

    def validate(self, doc_type: str, data: dict) -> Tuple[bool, List[str], List[str]]:
        """Route to appropriate validator based on doc_type."""
        validators = {
            "prescription": self.validate_prescription,
            "invoice": self.validate_invoice,
            "infusion_form": self.validate_infusion_form,
        }
        validator = validators.get(doc_type)
        if not validator:
            return False, [f"Unknown document type: {doc_type}"], []
        return validator(data)


# Singleton instance
validation_agent = ValidationAgent()
