"""OCR Engine with fallback: RapidOCR (PaddleOCR/ONNX) -> LiteLLM/Gemini."""

import io
import json
import logging
import time
import asyncio
from typing import Optional
from PIL import Image, ImageFilter, ImageEnhance
import numpy as np
import httpx

logger = logging.getLogger(__name__)


class OCREngine:
    """Multi-engine OCR with automatic fallback and attempt tracking."""

    def __init__(self):
        self.rapid = None
        self._initialize_engines()

    def _initialize_engines(self):
        """Initialize OCR engines."""
        try:
            from rapidocr_onnxruntime import RapidOCR
            self.rapid = RapidOCR()
            logger.info("RapidOCR (PaddleOCR/ONNX) initialized")
        except Exception as e:
            logger.warning(f"RapidOCR init failed: {e}")

    def _preprocess_image(self, image: Image.Image) -> Image.Image:
        """Preprocess image to improve OCR accuracy."""
        img = image.convert("L")
        img = img.filter(ImageFilter.SHARPEN)
        enhancer = ImageEnhance.Contrast(img)
        img = enhancer.enhance(2.0)
        enhancer = ImageEnhance.Brightness(img)
        img = enhancer.enhance(1.2)
        if img.width > 1024 or img.height > 1024:
            ratio = min(1024 / img.width, 1024 / img.height)
            img = img.resize((int(img.width * ratio), int(img.height * ratio)), Image.LANCZOS)
        return img

    async def extract(self, file_content: bytes, doc_type: str) -> dict:
        """
        Extract text from document using OCR hierarchy.
        Returns: { ocr_text, extracted_json, ocr_confidence, ocr_engine, ocr_attempts }
        """
        try:
            image = Image.open(io.BytesIO(file_content))
        except Exception as e:
            logger.error(f"Failed to open image: {e}")
            return {"ocr_text": "", "extracted_json": {}, "ocr_confidence": 0.0, "ocr_engine": "none", "ocr_attempts": [{"engine": "none", "confidence": 0, "text_preview": "", "time_seconds": 0, "status": "error", "reason": f"Invalid image file: {e}"}]}
        preprocessed = self._preprocess_image(image)
        img_array = np.array(preprocessed.convert("L"))
        attempts = []

        # Try RapidOCR (PaddleOCR via ONNX) - runs in thread to avoid blocking
        if self.rapid:
            try:
                start = time.time()
                result = await asyncio.wait_for(
                    asyncio.to_thread(self._rapid_extract, img_array),
                    timeout=30
                )
                elapsed = round(time.time() - start, 2)
                if result:
                    attempts.append({
                        "engine": "rapidocr-paddle",
                        "confidence": result["ocr_confidence"],
                        "text_preview": result["ocr_text"][:200] + "..." if len(result["ocr_text"]) > 200 else result["ocr_text"],
                        "time_seconds": elapsed,
                        "status": "success" if result["ocr_confidence"] >= 0.7 else "low_confidence",
                        "reason": None if result["ocr_confidence"] >= 0.7 else f"Confidence {result['ocr_confidence']:.0%} below threshold 70%"
                    })
                    if result["ocr_confidence"] >= 0.7:
                        result["ocr_attempts"] = attempts
                        result = await self._structure_json_with_llm(result, file_content, doc_type)
                        return result
                else:
                    attempts.append({
                        "engine": "rapidocr-paddle",
                        "confidence": 0,
                        "text_preview": "",
                        "time_seconds": elapsed,
                        "status": "no_text_found",
                        "reason": "No text detected in image"
                    })
            except asyncio.TimeoutError:
                attempts.append({
                    "engine": "rapidocr-paddle",
                    "confidence": 0,
                    "text_preview": "",
                    "time_seconds": 30,
                    "status": "timeout",
                    "reason": "Timed out after 30 seconds"
                })
                logger.warning("RapidOCR timed out after 30s")
            except Exception as e:
                attempts.append({
                    "engine": "rapidocr-paddle",
                    "confidence": 0,
                    "text_preview": "",
                    "time_seconds": 0,
                    "status": "error",
                    "reason": str(e)[:100]
                })
                logger.warning(f"RapidOCR failed: {e}")

        # LiteLLM/Gemini fallback
        try:
            start = time.time()
            result = await asyncio.wait_for(
                self._litellm_extract(file_content, doc_type),
                timeout=90
            )
            elapsed = round(time.time() - start, 2)
            attempts.append({
                "engine": "litellm-gemini",
                "confidence": result["ocr_confidence"],
                "text_preview": result["ocr_text"][:200] + "..." if len(result["ocr_text"]) > 200 else result["ocr_text"],
                "time_seconds": elapsed,
                "status": "success",
                "reason": "Fallback - local OCR below confidence threshold" if attempts else "Primary engine unavailable"
            })
            result["ocr_attempts"] = attempts
            return result
        except asyncio.TimeoutError:
            attempts.append({
                "engine": "litellm-gemini",
                "confidence": 0,
                "text_preview": "",
                "time_seconds": 90,
                "status": "timeout",
                "reason": "Timed out after 90 seconds"
            })
            logger.error("LiteLLM timed out after 90s")
        except Exception as e:
            attempts.append({
                "engine": "litellm-gemini",
                "confidence": 0,
                "text_preview": "",
                "time_seconds": 0,
                "status": "error",
                "reason": str(e)[:100]
            })
            logger.error(f"LiteLLM OCR failed: {e}")

        return {"ocr_text": "", "extracted_json": {}, "ocr_confidence": 0.0, "ocr_engine": "none", "ocr_attempts": attempts}

    def _rapid_extract(self, img_array: np.ndarray) -> Optional[dict]:
        """Extract using RapidOCR (PaddleOCR via ONNX Runtime)."""
        result, elapse = self.rapid(img_array)
        if not result:
            return None

        lines, total_conf, count = [], 0.0, 0
        for item in result:
            text = item[1]
            conf = float(item[2]) if item[2] is not None else 0.0
            lines.append(text)
            total_conf += conf
            count += 1

        ocr_text = "\n".join(lines)
        avg_conf = total_conf / count if count > 0 else 0
        return {
            "ocr_text": ocr_text,
            "extracted_json": {},
            "ocr_confidence": round(avg_conf, 2),
            "ocr_engine": "rapidocr-paddle"
        }

    REQUIRED_FIELDS = {
        "prescription": ["patient_name", "drug_name", "dosage", "doctor_name"],
        "invoice": ["invoice_number", "invoice_date", "vendor_name", "total_amount"],
        "infusion_form": ["patient_name", "infusion_date", "cycle_number"],
    }

    async def _structure_json_with_llm(self, result: dict, file_content: bytes, doc_type: str) -> dict:
        """After RapidOCR extracts text, use LLM to structure it into JSON."""
        from app.config import settings
        import base64

        ocr_text = result["ocr_text"]
        required = self.REQUIRED_FIELDS.get(doc_type, [])

        # Try text-only structuring first (faster, cheaper)
        structuring_prompt = (
            f"The following is OCR-extracted text from a medical {doc_type.replace('_', ' ')}.\n"
            f"Organize it into structured JSON. You MUST include these required fields: {', '.join(required)}.\n"
            f"Also include any other relevant fields you can identify.\n\n"
            f"OCR Text:\n{ocr_text}\n\n"
            f"Return ONLY the JSON object."
        )

        try:
            start = time.time()
            async with httpx.AsyncClient(timeout=60.0) as client:
                response = await client.post(
                    f"{settings.LITELLM_PROXY_URL}/chat/completions",
                    json={
                        "model": settings.LLM_MODEL,
                        "messages": [{"role": "user", "content": structuring_prompt}],
                        "max_tokens": 1500,
                    },
                    headers={"Authorization": f"Bearer {settings.LITELLM_API_KEY}", "Content-Type": "application/json"},
                )
                response.raise_for_status()
                data = response.json()

            content = data["choices"][0]["message"]["content"]
            extracted = self._parse_json_from_text(content)
            elapsed = round(time.time() - start, 2)

            # Check if required fields are present
            missing = [f for f in required if not extracted.get(f)] if extracted else required

            if extracted and not missing:
                result["extracted_json"] = extracted
                result["ocr_engine"] = "rapidocr-paddle + llm-structurer"
                result["ocr_attempts"].append({
                    "engine": "llm-structurer",
                    "confidence": result["ocr_confidence"],
                    "text_preview": str(extracted)[:200],
                    "time_seconds": elapsed,
                    "status": "success",
                    "reason": "LLM structured RapidOCR text into JSON",
                })
                logger.info(f"LLM structuring done in {elapsed}s")
            else:
                logger.warning(f"LLM structuring missing fields: {missing}, falling back to image+LLM")
                result = await self._llm_extract_with_image(result, file_content, doc_type)

        except Exception as e:
            logger.warning(f"LLM structuring failed: {e}, falling back to image+LLM")
            result = await self._llm_extract_with_image(result, file_content, doc_type)

        return result

    async def _llm_extract_with_image(self, result: dict, file_content: bytes, doc_type: str) -> dict:
        """Fallback: send image + OCR text to LLM for extraction."""
        from app.config import settings
        import base64

        b64_image = base64.b64encode(file_content).decode("utf-8")
        prompt = (
            f"The following image is a medical {doc_type.replace('_', ' ')}.\n"
            f"Here is text already extracted via OCR:\n{result['ocr_text']}\n\n"
            f"{self._get_extraction_prompt(doc_type)}"
        )

        try:
            start = time.time()
            async with httpx.AsyncClient(timeout=90.0) as client:
                response = await client.post(
                    f"{settings.LITELLM_PROXY_URL}/chat/completions",
                    json={
                        "model": settings.LLM_MODEL,
                        "messages": [{
                            "role": "user",
                            "content": [
                                {"type": "text", "text": prompt},
                                {"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{b64_image}"}},
                            ],
                        }],
                        "max_tokens": 2000,
                    },
                    headers={"Authorization": f"Bearer {settings.LITELLM_API_KEY}", "Content-Type": "application/json"},
                )
                response.raise_for_status()
                data = response.json()

            content = data["choices"][0]["message"]["content"]
            extracted = self._parse_json_from_text(content)
            elapsed = round(time.time() - start, 2)

            if extracted:
                result["extracted_json"] = extracted
                result["ocr_engine"] = "rapidocr-paddle + llm-vision"
                result["ocr_attempts"].append({
                    "engine": "llm-vision-fallback",
                    "confidence": result["ocr_confidence"],
                    "text_preview": str(extracted)[:200],
                    "time_seconds": elapsed,
                    "status": "success",
                    "reason": "LLM vision fallback for JSON extraction",
                })

        except Exception as e:
            logger.error(f"LLM vision fallback failed: {e}")

        return result

    async def _litellm_extract(self, file_content: bytes, doc_type: str) -> Optional[dict]:
        """Extract using LiteLLM proxy with Gemini vision model."""
        from app.config import settings
        import base64

        b64_image = base64.b64encode(file_content).decode("utf-8")
        prompt = self._get_extraction_prompt(doc_type)

        payload = {
            "model": settings.LLM_MODEL,
            "messages": [{
                "role": "user",
                "content": [
                    {"type": "text", "text": prompt},
                    {"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{b64_image}"}},
                ],
            }],
            "max_tokens": 2000,
        }

        async with httpx.AsyncClient(timeout=90.0) as client:
            response = await client.post(
                f"{settings.LITELLM_PROXY_URL}/chat/completions",
                json=payload,
                headers={"Authorization": f"Bearer {settings.LITELLM_API_KEY}", "Content-Type": "application/json"},
            )
            response.raise_for_status()
            data = response.json()

        content = data["choices"][0]["message"]["content"]
        extracted = self._parse_json_from_text(content)
        return {"ocr_text": content, "extracted_json": extracted, "ocr_confidence": 0.80, "ocr_engine": "litellm-gemini"}

    def _parse_json_from_text(self, text: str) -> dict:
        """Extract JSON from LLM response text."""
        if "```json" in text:
            start = text.index("```json") + 7
            end = text.index("```", start)
            return json.loads(text[start:end].strip())
        elif "```" in text:
            start = text.index("```") + 3
            end = text.index("```", start)
            return json.loads(text[start:end].strip())
        try:
            return json.loads(text)
        except json.JSONDecodeError:
            return {}

    def _get_extraction_prompt(self, doc_type: str) -> str:
        """Get type-specific extraction prompt."""
        prompts = {
            "prescription": (
                "Extract from this medical prescription and return JSON:\n"
                "- patient_name, drug_name, dosage, doctor_name, prescription_date, diagnosis, frequency\n"
                "Return ONLY the JSON object."
            ),
            "invoice": (
                "Extract from this medical invoice and return JSON:\n"
                "- invoice_number, invoice_date, vendor_name, buyer_name\n"
                "- items: array with description, qty, hsn_code, batch_no, amount\n"
                "- total_amount, gst_rate\n"
                "Return ONLY the JSON object."
            ),
            "infusion_form": (
                "Extract from this infusion confirmation form and return JSON:\n"
                "- patient_name, patient_code, cycle_number, infusion_date\n"
                "- drug_name, number_of_vials, prescribing_doctor, hospital_name\n"
                "Return ONLY the JSON object."
            ),
        }
        return prompts.get(doc_type, "Extract all text and return as JSON.")


ocr_engine = OCREngine()
