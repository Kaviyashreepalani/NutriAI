"""Deterministic lab-report text parsing (no AI).

Handles the two common layouts in Indian lab PDFs:
  * one test per line:     "Haemoglobin   10.8   g/dL   12.0 - 15.0"
  * one cell per line:     "Haemoglobin" / "10.8" / "g/dL" / "12.0 - 15.0"
Reference ranges and HIGH/LOW flags come from the report itself. Nothing is invented: a test that
cannot be read is simply not returned.
"""
import hashlib
import io
import re
from typing import Any, Dict, List, Optional, Tuple

from app.core.config import settings
from app.core.errors import BadRequestException
from app.services.ocr.normalizer import (
    PARAMETER_DEFINITIONS,
    convert_unit,
    is_value_plausible,
    match_parameter_alias,
)

NUM_RE = re.compile(r"^[<>≤≥]?\s*\d+(?:,\d{2,3})*(?:[.,]\d+)?$")
THOUSANDS_RE = re.compile(r"^\d{1,3}(?:,\d{2,3})*,\d{3}(?:\.\d+)?$")
RANGE_RE = re.compile(r"(\d+(?:\.\d+)?)\s*(?:-|–|—|to)\s*(\d+(?:\.\d+)?)")
UNIT_RE = re.compile(r"^[a-zA-Zµμ%/^0-9.\s]{1,16}$")


def sniff_mime_type(data: bytes) -> str:
    if len(data) < 8:
        return "application/octet-stream"
    if data.startswith(b"%PDF-"):
        return "application/pdf"
    if data.startswith(b"\xff\xd8\xff"):
        return "image/jpeg"
    if data.startswith(b"\x89PNG\r\n\x1a\n"):
        return "image/png"
    if data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return "image/webp"
    return "application/octet-stream"


def validate_file_upload(file_bytes: bytes, filename: str) -> Tuple[str, str, int]:
    if not file_bytes:
        raise BadRequestException("FILE_EMPTY", "The uploaded file is empty.")
    max_bytes = settings.MAX_UPLOAD_MB * 1024 * 1024
    size = len(file_bytes)
    if size > max_bytes:
        raise BadRequestException("FILE_TOO_LARGE", f"File is larger than {settings.MAX_UPLOAD_MB} MB.")
    mime = sniff_mime_type(file_bytes)
    if mime not in ("application/pdf", "image/jpeg", "image/png", "image/webp"):
        raise BadRequestException("INVALID_FILE_TYPE", "Only PDF, JPG, PNG or WEBP files are accepted.")
    return mime, hashlib.sha256(file_bytes).hexdigest(), size


def extract_text_from_pdf(pdf_bytes: bytes) -> Tuple[str, List[str]]:
    """Text layer of a PDF (PyMuPDF), plus table rows (pdfplumber). Scanned PDFs return little/no text."""
    text = ""
    try:
        import pymupdf as fitz  # type: ignore
    except ImportError:  # older PyMuPDF
        import fitz  # type: ignore
    try:
        with fitz.open(stream=pdf_bytes, filetype="pdf") as doc:
            text = "\n".join(page.get_text("text") for page in doc)
    except Exception:
        text = ""
    table_lines: List[str] = []
    try:
        import pdfplumber

        with pdfplumber.open(io.BytesIO(pdf_bytes)) as pdf:
            for page in pdf.pages[:10]:
                for table in page.extract_tables() or []:
                    for row in table:
                        cells = [str(c).strip() for c in row if c and str(c).strip()]
                        if len(cells) >= 2:
                            table_lines.append("   ".join(cells))
                if len(text.strip()) < 50:
                    text += "\n" + (page.extract_text() or "")
    except Exception:
        pass
    lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
    lines += table_lines
    return text + ("\n" + "\n".join(table_lines) if table_lines else ""), lines


def extract_metadata(text: str) -> Tuple[Optional[str], Optional[str]]:
    report_date = None
    m = re.search(
        r"(?:Report(?:ed)?\s*(?:Date|On)?|Collected\s*(?:On|Date)?|Sample\s*Date|Date)\s*[:\-]?\s*"
        r"([0-3]?\d[/\-.][01]?\d[/\-.](?:19|20)?\d{2}|[0-3]?\d[\s\-][A-Za-z]{3,9}[\s\-,]+(?:19|20)\d{2})",
        text, re.IGNORECASE)
    if m:
        report_date = m.group(1).strip()
    lab_name = None
    for line in text.splitlines()[:12]:
        if re.search(r"(laborator|diagnostic|patholog|hospital|clinic|labs?\b)", line, re.IGNORECASE) and 4 <= len(line.strip()) <= 80:
            lab_name = line.strip()
            break
    return lab_name, report_date


def _parse_number(raw: str) -> Optional[float]:
    raw = re.sub(r"^[<>≤≥]\s*", "", raw.strip())
    # "1,250" is one thousand two hundred fifty; "10,8" is a decimal comma.
    raw = raw.replace(",", "") if THOUSANDS_RE.match(raw) else raw.replace(",", ".")
    try:
        return float(raw)
    except ValueError:
        return None


def _parse_range(text: Optional[str]) -> Tuple[Optional[float], Optional[float]]:
    if not text:
        return None, None
    m = RANGE_RE.search(text)
    if m:
        return float(m.group(1)), float(m.group(2))
    m = re.search(r"(?:<|less than|upto|up to)\s*(\d+(?:\.\d+)?)", text, re.IGNORECASE)
    if m:
        return None, float(m.group(1))
    m = re.search(r"(?:>|more than|above)\s*(\d+(?:\.\d+)?)", text, re.IGNORECASE)
    if m:
        return float(m.group(1)), None
    return None, None


def build_result(raw_name: str, raw_value: str, unit: Optional[str], ref_text: Optional[str],
                 confidence_threshold: float, source: str = "text") -> Optional[Dict[str, Any]]:
    """Normalise one reading. Returns None for tests NutriAI does not use."""
    code, score = match_parameter_alias(raw_name)
    if not code:
        return None
    value = _parse_number(raw_value)
    if value is None:
        return None
    unit = (unit or "").strip() or None
    canonical, known_unit = convert_unit(code, value, unit)
    factor = 1.0
    if canonical is None:
        # Unit missing/unknown: assume canonical unit only if the value is plausible there; always ask to review.
        canonical = round(value, 2)
    else:
        factor = canonical / value if value else 1.0
    plausible = is_value_plausible(code, canonical)

    ref_low, ref_high = _parse_range(ref_text)
    # report ranges are in the report's unit -> convert with the same factor
    ref_low = round(ref_low * factor, 2) if ref_low is not None else None
    ref_high = round(ref_high * factor, 2) if ref_high is not None else None
    flag = "UNKNOWN"
    if ref_low is not None or ref_high is not None:
        flag = "NORMAL"
        if ref_low is not None and canonical < ref_low:
            flag = "LOW"
        elif ref_high is not None and canonical > ref_high:
            flag = "HIGH"

    censored = bool(re.match(r"^\s*[<>≤≥]", raw_value))  # "<3.0" is a limit, not a measurement
    needs_review = (score < confidence_threshold) or (not known_unit) or (not plausible) or censored
    return {
        "raw_name": raw_name.strip()[:255],
        "raw_value": raw_value.strip()[:128],
        "value_numeric": value,
        "unit": unit or PARAMETER_DEFINITIONS[code]["canonical_unit"],
        "parameter_code": code,
        "canonical_value": canonical,
        "canonical_unit": PARAMETER_DEFINITIONS[code]["canonical_unit"],
        "ref_low": ref_low,
        "ref_high": ref_high,
        "flag": flag,
        "ocr_confidence": round(score, 4),
        "needs_review": needs_review,
        "plausible": plausible,
        "unit_recognised": known_unit,
        "source": source,
        "original_ocr_value": raw_value.strip()[:128],
    }


LINE_RE = re.compile(
    r"^(?P<name>(?:25\s*[-(]?\s*(?=OH|[Hh]ydroxy|HYDROXY))?[A-Za-z][A-Za-z0-9\s().,\-/%]*?)\s*[:\-]?\s+"
    r"(?P<value>[<>≤≥]?\s*\d+(?:,\d{3})*(?:[.,]\d+)?)\s*"
    r"(?P<unit>(?:[xX]?10\^?\d{1,2}/)?[a-zA-Zµμ%/][a-zA-Zµμ%/^0-9.]*(?:/[a-zA-Zµμ0-9.^]+)?)?"
    r"(?:\s+(?P<flag>H|L|High|Low|HIGH|LOW))?"
    r"(?:\s+(?P<ref>.*\d.*))?$"
)


def parse_lab_lines(lines: List[str], confidence_threshold: Optional[float] = None) -> List[Dict[str, Any]]:
    threshold = confidence_threshold if confidence_threshold is not None else settings.OCR_CONFIDENCE_THRESHOLD
    found: Dict[str, Dict[str, Any]] = {}

    def keep(row: Optional[Dict[str, Any]]) -> None:
        if row and row["parameter_code"] not in found:
            found[row["parameter_code"]] = row

    # Layout A: single line per test (also covers table rows joined with spaces)
    for line in lines:
        line = re.sub(r"(?i)\b(vit(?:amin)?\.?\s*b)\s*-?\s*12\b", r"\1 12", line)
        line = re.sub(r"(?i)(vit(?:amin)?\.?)\s*b 12\b", r"\1 B12", line)
        parts = [p for p in re.split(r"\s{2,}|\t+", line.strip()) if p]
        if len(parts) >= 2 and _parse_number(parts[1]) is not None:
            unit = parts[2] if len(parts) > 2 and UNIT_RE.match(parts[2]) and not RANGE_RE.search(parts[2]) else None
            ref = next((p for p in parts[2:] if RANGE_RE.search(p) or re.search(r"[<>]\s*\d", p)), None)
            keep(build_result(parts[0], parts[1], unit, ref, threshold))
            continue
        m = LINE_RE.match(line.strip())
        if m:
            keep(build_result(m.group("name"), m.group("value"), m.group("unit"), m.group("ref"), threshold))

    # Layout B: name / value / unit / range on consecutive lines
    for i, line in enumerate(lines):
        code, _ = match_parameter_alias(line)
        if not code or code in found or i + 1 >= len(lines):
            continue
        nxt = lines[i + 1].strip()
        if not NUM_RE.match(nxt):
            continue
        unit = None
        ref = None
        for cand in lines[i + 2:i + 5]:
            c = cand.strip()
            if ref is None and (RANGE_RE.search(c) or re.search(r"[<>]\s*\d", c)):
                ref = c
            elif unit is None and UNIT_RE.match(c) and not NUM_RE.match(c) and not match_parameter_alias(c)[0]:
                unit = c
        keep(build_result(line, nxt, unit, ref, threshold))

    return list(found.values())
