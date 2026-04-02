import re
from typing import Optional

from sqlalchemy.orm import Session

from app.models.schemas import OCRRaw, ParsedItem, Receipt, ReceiptLine

STOP_WORDS = {"summe", "gesamt", "total", "zwischensumme", "zu zahlen", "bar", "ec", "karte", "gegeben", "zurueck"}
SKIP_WORDS = {"rabatt", "aktion", "pfand", "leergut", "steuernr", "ust", "mwst", "steuer", "bon-nr", "filiale", "datum"}


class ParserService:
    LINE_PATTERN = re.compile(
        r"^(.+?)\s+([\d]+[.,]\d{2})\s*([AB]?)$", re.MULTILINE
    )

    def parse(self, ocr_raw, receipt, db) -> list:
        raw_text = ocr_raw.raw_text
        lines = raw_text.split("\n") if raw_text else []
        parsed_items = []

        for idx, line_text in enumerate(lines, start=1):
            line_text = line_text.strip()
            if not line_text:
                continue

            lower = line_text.lower()

            if any(sw in lower for sw in STOP_WORDS):
                break

            if any(sw in lower for sw in SKIP_WORDS):
                continue

            if line_text.startswith("-") or lower.startswith("rabatt"):
                continue

            receipt_line = ReceiptLine(
                receipt_id=receipt.id,
                ocr_raw_id=getattr(ocr_raw, "id", None),
                line_number=idx,
                raw_text=line_text,
            )
            db.add(receipt_line)
            db.flush()

            item = self._extract_item(line_text, receipt_line, receipt, db)
            if item:
                parsed_items.append(item)

        return parsed_items

    def _extract_item(self, text, receipt_line, receipt, db) -> Optional[ParsedItem]:
        match = self.LINE_PATTERN.match(text)
        if not match:
            return None

        product_label = match.group(1).strip()
        price_str = match.group(2).replace(",", ".")
        try:
            price = float(price_str)
        except ValueError:
            return None

        if price <= 0 or len(product_label) < 2:
            return None

        quantity = 1.0
        qty_match = re.match(r"^(\d+)\s*[xX]\s*(.+)$", product_label)
        if qty_match:
            quantity = float(qty_match.group(1))
            product_label = qty_match.group(2).strip()

        weight = None
        unit = None
        wt_match = re.search(r"(\d+[.,]?\d*)\s*(kg|g|ml|l|stk)\b", product_label, re.IGNORECASE)
        if wt_match:
            wt_str = wt_match.group(1).replace(",", ".")
            weight = float(wt_str)
            unit = wt_match.group(2).lower()

        confidence = 0.85 if len(product_label) > 3 else 0.6

        item = ParsedItem(
            receipt_line_id=getattr(receipt_line, "id", None),
            receipt_id=receipt.id,
            product_label=product_label,
            price=price,
            quantity=quantity,
            unit=unit,
            weight=weight,
            confidence=confidence,
        )
        db.add(item)
        db.flush()
        return item
