import uuid
from datetime import datetime, timezone
from typing import List, Optional

from fastapi import APIRouter, Depends, File, Request, UploadFile, status
from pydantic import BaseModel, Field
from sqlalchemy import desc, select
from sqlalchemy.ext.asyncio import AsyncSession

import app.db.models as models
from app.api.deps import client_ip, get_current_user, get_owned, has_consent, log_audit_event
from app.api.serializers import lab_result, report_summary
from app.core.errors import BadRequestException, ConflictException
from app.db.session import get_db
from app.services.ocr.extractor import extract_report
from app.services.ocr.normalizer import PARAMETER_DEFINITIONS, convert_unit, is_value_plausible
from app.services.ocr.parser import validate_file_upload
from app.services.storage import get_storage_provider

router = APIRouter(prefix="/reports", tags=["reports"])


class Correction(BaseModel):
    id: uuid.UUID
    value: float = Field(ge=0, le=100000)
    unit: Optional[str] = Field(default=None, max_length=32)


class CorrectionsRequest(BaseModel):
    corrections: List[Correction] = Field(max_length=40)


class ManualResult(BaseModel):
    parameter_code: str
    value: float = Field(ge=0, le=100000)
    unit: Optional[str] = Field(default=None, max_length=32)


def _parse_date(raw: Optional[str]):
    if not raw:
        return None
    for fmt in ("%d/%m/%Y", "%d-%m-%Y", "%d.%m.%Y", "%Y-%m-%d", "%d/%m/%y", "%d-%m-%y", "%d %b %Y", "%d %B %Y", "%d-%b-%Y"):
        try:
            return datetime.strptime(raw.strip().replace(",", ""), fmt).date()
        except ValueError:
            continue
    return None


async def _param_ids(db: AsyncSession):
    return {p.code: p.id for p in (await db.execute(select(models.LabParameter))).scalars().all()}


async def _rows(db: AsyncSession, report_id):
    res = await db.execute(
        select(models.ExtractedLabResult, models.LabParameter.code)
        .outerjoin(models.LabParameter, models.ExtractedLabResult.parameter_id == models.LabParameter.id)
        .where(models.ExtractedLabResult.report_id == report_id)
        .order_by(models.ExtractedLabResult.created_at)
    )
    return res.all()


async def _detail(db: AsyncSession, report: models.UploadedReport):
    rows = await _rows(db, report.id)
    return {**report_summary(report, [r for r, _ in rows]), "results": [lab_result(r, c) for r, c in rows],
            "has_text_layer": (report.raw_ocr or {}).get("has_text_layer"), "ai_used": (report.raw_ocr or {}).get("ai_used")}


def _apply_value(row: models.ExtractedLabResult, code: str, value: float, unit: Optional[str]) -> None:
    unit = unit or row.unit or PARAMETER_DEFINITIONS[code]["canonical_unit"]
    canonical, known = convert_unit(code, value, unit)
    if canonical is None:
        raise BadRequestException("UNKNOWN_UNIT", f"Unit '{unit}' is not recognised for this test.",
                                  {"allowed_units": list(PARAMETER_DEFINITIONS[code]["allowed_units"].keys())})
    if not is_value_plausible(code, canonical):
        meta = PARAMETER_DEFINITIONS[code]
        raise BadRequestException("IMPLAUSIBLE_VALUE", "This value is outside the possible range for this test. Please check it.",
                                  {"parameter": code, "min": meta["plausible_min"], "max": meta["plausible_max"], "unit": meta["canonical_unit"]})
    row.value_numeric = value
    row.unit = unit
    row.canonical_value = canonical
    row.user_corrected = True
    row.needs_review = False
    row.confirmed_at = datetime.now(timezone.utc)
    flag = "UNKNOWN"
    if row.ref_low is not None or row.ref_high is not None:
        flag = "NORMAL"
        if row.ref_low is not None and canonical < float(row.ref_low):
            flag = "LOW"
        elif row.ref_high is not None and canonical > float(row.ref_high):
            flag = "HIGH"
    row.flag = flag


@router.post("", status_code=status.HTTP_201_CREATED)
async def upload_report(request: Request, file: UploadFile = File(...), current_user: models.User = Depends(get_current_user),
                        db: AsyncSession = Depends(get_db)):
    content = await file.read()
    mime, sha, size = validate_file_upload(content, file.filename or "report")
    extraction = await extract_report(content, mime, allow_ai=await has_consent(db, current_user.id, "report_ocr"))

    report_id = uuid.uuid4()
    ext = {"application/pdf": "pdf", "image/jpeg": "jpg", "image/png": "png", "image/webp": "webp"}[mime]
    key = f"reports/{current_user.id}/{report_id}.{ext}"
    await get_storage_provider().put(key, content, mime)

    report = models.UploadedReport(
        id=report_id, user_id=current_user.id, storage_key=key,
        original_filename=(file.filename or f"report.{ext}")[:255], mime_type=mime, size_bytes=size, sha256=sha,
        ocr_engine=extraction["engine"][:64], ocr_status="needs_review",
        report_date=_parse_date(extraction["report_date"]), lab_name=(extraction["lab_name"] or None) and extraction["lab_name"][:255],
        raw_ocr={k: extraction[k] for k in ("warnings", "has_text_layer", "ai_used", "line_count", "consistency_checks")},
    )
    db.add(report)
    params = await _param_ids(db)
    for r in extraction["results"]:
        db.add(models.ExtractedLabResult(
            report_id=report_id, user_id=current_user.id, parameter_id=params.get(r["parameter_code"]),
            raw_name=r["raw_name"], raw_value=r["raw_value"], value_numeric=r["value_numeric"], unit=(r["unit"] or "")[:64],
            canonical_value=r["canonical_value"], ref_low=r["ref_low"], ref_high=r["ref_high"], flag=r["flag"],
            ocr_confidence=r["ocr_confidence"], needs_review=r["needs_review"], user_corrected=False,
            original_ocr_value=r["original_ocr_value"],
        ))
    await log_audit_event(db, current_user.id, "report_upload", "uploaded_reports", str(report_id),
                          {"engine": extraction["engine"], "found": len(extraction["results"])}, client_ip(request), commit=False)
    await db.commit()
    return await _detail(db, report)


@router.get("")
async def list_reports(current_user: models.User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    reports = (await db.execute(select(models.UploadedReport).where(models.UploadedReport.user_id == current_user.id,
               models.UploadedReport.deleted_at.is_(None)).order_by(desc(models.UploadedReport.created_at)))).scalars().all()
    out = []
    for r in reports:
        rows = await _rows(db, r.id)
        out.append({**report_summary(r, [x for x, _ in rows]), "key_values": {c: float(x.canonical_value) for x, c in rows if c and x.canonical_value is not None}})
    return out


@router.get("/{report_id}")
async def get_report(report_id: uuid.UUID, current_user: models.User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    report = await get_owned(db, models.UploadedReport, report_id, current_user, "Report")
    return await _detail(db, report)


@router.patch("/{report_id}/results")
async def correct_results(report_id: uuid.UUID, payload: CorrectionsRequest, current_user: models.User = Depends(get_current_user),
                          db: AsyncSession = Depends(get_db)):
    report = await get_owned(db, models.UploadedReport, report_id, current_user, "Report")
    if report.ocr_status == "confirmed":
        raise ConflictException("This report is already confirmed. Upload a new report to change values.")
    rows = {str(r.id): (r, c) for r, c in await _rows(db, report.id)}
    for corr in payload.corrections:
        if str(corr.id) not in rows:
            raise BadRequestException("UNKNOWN_RESULT", "One of the values does not belong to this report.")
        row, code = rows[str(corr.id)]
        if not code:
            raise BadRequestException("UNKNOWN_TEST", "This test is not used by NutriAI.")
        _apply_value(row, code, corr.value, corr.unit)
    await db.commit()
    return await _detail(db, report)


@router.post("/{report_id}/results", status_code=201)
async def add_result(report_id: uuid.UUID, payload: ManualResult, current_user: models.User = Depends(get_current_user),
                     db: AsyncSession = Depends(get_db)):
    """Add a value the reader missed (typed by the user from their report)."""
    report = await get_owned(db, models.UploadedReport, report_id, current_user, "Report")
    if report.ocr_status == "confirmed":
        raise ConflictException("This report is already confirmed.")
    code = payload.parameter_code.upper()
    if code not in PARAMETER_DEFINITIONS:
        raise BadRequestException("UNKNOWN_TEST", "Unknown test.")
    existing = [c for _, c in await _rows(db, report.id)]
    if code in existing:
        raise ConflictException("This test is already in the report; edit its value instead.")
    params = await _param_ids(db)
    row = models.ExtractedLabResult(report_id=report.id, user_id=current_user.id, parameter_id=params.get(code),
                                    raw_name=code, raw_value=str(payload.value), flag="UNKNOWN", ocr_confidence=1.0,
                                    original_ocr_value=None)
    _apply_value(row, code, payload.value, payload.unit)
    db.add(row)
    await db.commit()
    return await _detail(db, report)


@router.post("/{report_id}/confirm")
async def confirm_report(report_id: uuid.UUID, current_user: models.User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    report = await get_owned(db, models.UploadedReport, report_id, current_user, "Report")
    rows = await _rows(db, report.id)
    pending = [c or r.raw_name for r, c in rows if r.needs_review]
    if pending:
        raise BadRequestException("REVIEW_PENDING", "Please check and confirm the highlighted values first.", {"pending": pending})
    if not any(c for _, c in rows):
        raise BadRequestException("NO_VALUES", "No usable test values in this report. Add at least haemoglobin.")
    now = datetime.now(timezone.utc)
    for r, _ in rows:
        r.confirmed_at = r.confirmed_at or now
    report.ocr_status = "confirmed"
    await db.commit()
    return await _detail(db, report)


@router.delete("/{report_id}", status_code=204)
async def delete_report(report_id: uuid.UUID, current_user: models.User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    report = await get_owned(db, models.UploadedReport, report_id, current_user, "Report")
    try:
        await get_storage_provider().delete(report.storage_key)
    except Exception:
        pass
    report.deleted_at = datetime.now(timezone.utc)
    await db.commit()
