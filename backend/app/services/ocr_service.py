import subprocess
import time
from pathlib import Path

from sqlalchemy.orm import Session

from app.models.schemas import OCRRaw, ReceiptImage


class OCRService:
    def __init__(self, language: str = "deu"):
        self.language = language

    def run_ocr(self, image_path: str, receipt_image: ReceiptImage, db: Session) -> OCRRaw:
        """Run OCR on an image file and persist the raw result."""
        start = time.time()
        raw_text = self._extract_text(image_path)
        elapsed_ms = int((time.time() - start) * 1000)

        ocr_raw = OCRRaw(
            receipt_image_id=receipt_image.id,
            raw_text=raw_text,
            ocr_engine="tesseract",
            processing_time_ms=elapsed_ms,
        )
        db.add(ocr_raw)
        db.flush()
        return ocr_raw

    def _extract_text(self, image_path: str) -> str:
        """Call tesseract CLI. Falls back to empty string on failure."""
        try:
            result = subprocess.run(
                ["tesseract", image_path, "stdout", "-l", self.language],
                capture_output=True,
                text=True,
                timeout=30,
            )
            return result.stdout.strip() if result.returncode == 0 else ""
        except (FileNotFoundError, subprocess.TimeoutExpired):
            # Tesseract not installed or timed out – return placeholder
            return ""
