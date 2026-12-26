"""Lab report extraction orchestrator.

1. PDFs with a text layer -> deterministic parser (fast, exact).
2. Gemini (if a key is configured) reads the document itself -- works for photos and scanned PDFs.
3. Results are merged and cross-checked:
   * value found by BOTH and equal            -> confirmed (needs_review = False unless implausible)
   * found by both but different               -> deterministic value kept, flagged for review
   * found only by AI, and the number appears in the PDF text -> grounded, flagged only if implausible
   * found only by AI from a photo/scan (no text to check)     -> ALWAYS flagged for user review
Nothing is ever invented: with no key, a photo simply yields no values and the user types them in.
"""
import re
from typing import Any, Dict, List, Optional

from app.core.config import settings
from app.services.llm import client
from app.services.ocr.consistency import apply_consistency_checks
from app.services.ocr.parser import build_result, extract_metadata, extract_text_from_pdf, parse_lab_lines

AI_SYSTEM = (
    "You read Indian medical laboratory reports. Extract ONLY values that are printed in the document. "
    "Never guess, never compute, never fill in missing values. Copy numbers, units and reference ranges exactly "
    "as printed. Include every haematology and iron-related test (haemoglobin, RBC count, MCV, MCH, MCHC, RDW, "
    "ferritin, serum iron, TIBC, transferrin saturation, vitamin B12, folate, CRP, 25-hydroxy vitamin D, serum calcium) that is present."
)
AI_SCHEMA = {
    "type": "OBJECT",
    "properties": {
        "lab_name": {"type": "STRING"},
        "report_date": {"type": "STRING", "description": "as printed"},
        "is_lab_report": {"type": "BOOLEAN"},
        "tests": {
            "type": "ARRAY",
            "items": {
                "type": "OBJECT",
                "properties": {
                    "test_name": {"type": "STRING"},
                    "value": {"type": "STRING", "description": "numeric result exactly as printed"},
                    "unit": {"type": "STRING"},
                    "reference_range": {"type": "STRING"},
                },
                "required": ["test_name", "value"],
            },
        },
    },
    "required": ["tests", "is_lab_report"],
}


def _number_in_text(value: str, text: str) -> bool:
    v = value.strip().replace(",", ".")
    v = re.sub(r"^[<>≤≥]\s*", "", v)
    if not v:
        return False
    candidates = {v}
    try:
        f = float(v)
        candidates |= {f"{f:g}", f"{f:.1f}", f"{f:.2f}"}
    except ValueError:
        return False
    if re.search(r"\d,\d{3}\b", value):
        return value.strip() in text
    norm = text.replace(",", ".")
    return any(re.search(rf"(?<![\d.]){re.escape(c)}(?![\d])", norm) for c in candidates)


async def ai_extract(file_bytes: bytes, mime_type: str) -> Optional[Dict[str, Any]]:
    if not (settings.ENABLE_LLM_OCR and client.is_available()):
        return None
    parts = [client.file_part(file_bytes, mime_type), {"text": "Extract the lab test results from this report."}]
    return await client.generate_json(AI_SYSTEM, parts, AI_SCHEMA, temperature=0.0)


async def extract_report(file_bytes: bytes, mime_type: str, allow_ai: bool = True) -> Dict[str, Any]:
    """`allow_ai=False` (the user's privacy choice) keeps the file on this server; photos then need manual entry."""
    warnings: List[str] = []
    text, lines = "", []
    if mime_type == "application/pdf":
        text, lines = extract_text_from_pdf(file_bytes)
    has_text = len(text.strip()) >= 40

    det_rows = parse_lab_lines(lines) if has_text else []
    det = {r["parameter_code"]: r for r in det_rows}
    lab_name, report_date = extract_metadata(text) if has_text else (None, None)

    # Ask the AI when there is no text layer, or when the deterministic parser missed key tests.
    need_ai = (not has_text) or ("HB" not in det) or len(det) < 3
    ai_rows: Dict[str, Dict[str, Any]] = {}
    ai_used = False
    if need_ai and allow_ai:
        ai = await ai_extract(file_bytes, mime_type)
        if ai is not None:
            ai_used = True
            if ai.get("is_lab_report") is False:
                warnings.append("not_a_lab_report")
            lab_name = lab_name or (ai.get("lab_name") or None)
            report_date = report_date or (ai.get("report_date") or None)
            for t in ai.get("tests", []) or []:
                row = build_result(str(t.get("test_name", "")), str(t.get("value", "")), t.get("unit"),
                                   t.get("reference_range"), settings.OCR_CONFIDENCE_THRESHOLD, source="ai")
                if not row or row["parameter_code"] in ai_rows:
                    continue
                grounded = has_text and _number_in_text(str(t.get("value", "")), text)
                row["grounded_in_text"] = grounded
                if not grounded:
                    row["needs_review"] = True  # photo / scan: user must confirm every AI-read value
                ai_rows[row["parameter_code"]] = row
        elif not has_text:
            warnings.append("image_needs_ai" if not client.is_available() else "ai_read_failed")

    if need_ai and not allow_ai and not has_text:
        warnings.append("image_needs_ai")

    merged: Dict[str, Dict[str, Any]] = {}
    for code in list(det) + [c for c in ai_rows if c not in det]:
        d, a = det.get(code), ai_rows.get(code)
        if d and a:
            same = abs(float(d["canonical_value"]) - float(a["canonical_value"])) <= max(0.05, abs(float(d["canonical_value"])) * 0.01)
            row = dict(d)
            row["source"] = "text+ai" if same else "text"
            if not same:
                row["needs_review"] = True
                row["ai_disagreement"] = a["raw_value"]
            merged[code] = row
        else:
            merged[code] = d or a

    checks = apply_consistency_checks(list(merged.values()))
    if any(not c["ok"] for c in checks):
        warnings.append("values_inconsistent")
    if not merged:
        warnings.append("no_values_found")
    engine = "pymupdf+pdfplumber" + ("+gemini" if ai_used and client.provider_name() == "gemini" else ("+llm" if ai_used else ""))
    return {
        "results": list(merged.values()),
        "lab_name": lab_name,
        "report_date": report_date,
        "engine": engine,
        "has_text_layer": has_text,
        "ai_used": ai_used,
        "warnings": warnings,
        "consistency_checks": checks,
        "line_count": len(lines),
    }
