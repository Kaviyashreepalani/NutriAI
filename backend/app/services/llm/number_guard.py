"""Number Guard: rejects any AI-written text containing numbers that are not in the verified source data.

Stricter than the original version:
  * no blanket whitelist of 1-10 (a "take 2 tablets" or "5 mg" would previously pass);
  * only list markers at the start of a line ("1." / "2)") are ignored;
  * numbers written as words next to a dose/unit ("two tablets", "five mg") are rejected;
  * dosing instructions (tablets, capsules, mg per day of a supplement) are always rejected.
"""
import re
from typing import Any, List, Set, Tuple

NUMBER_RE = re.compile(r"(?<![A-Za-z])\d+(?:[.,]\d+)?")
LIST_MARKER_RE = re.compile(r"(?m)^\s*\d{1,2}[.)]\s")
WORD_NUMBERS = r"(?:one|two|three|four|five|six|seven|eight|nine|ten|twice|thrice)"
WORD_DOSE_RE = re.compile(rf"\b{WORD_NUMBERS}\s+(?:mg|mcg|µg|g|grams?|tablets?|capsules?|pills?|times)\b", re.IGNORECASE)
DOSING_RE = re.compile(r"\b(?:take|consume|start|increase|double)\b[^.\n]{0,40}\b(?:tablets?|capsules?|pills?|supplements?|injections?|syrup)\b|\bdosage\b", re.IGNORECASE)


def _variants(value: float) -> Set[str]:
    out = {f"{value:g}", f"{value:.1f}", f"{value:.2f}", str(int(round(value)))}
    return out


def extract_numbers_from_json(obj: Any) -> Set[float]:
    found: Set[float] = set()
    if isinstance(obj, dict):
        for v in obj.values():
            found |= extract_numbers_from_json(v)
    elif isinstance(obj, (list, tuple)):
        for v in obj:
            found |= extract_numbers_from_json(v)
    elif isinstance(obj, bool):
        pass
    elif isinstance(obj, (int, float)):
        found.add(float(obj))
    elif isinstance(obj, str):
        for m in NUMBER_RE.findall(obj):
            try:
                found.add(float(m.replace(",", ".")))
            except ValueError:
                pass
    return found


def extract_numbers_from_text(text: str) -> List[float]:
    cleaned = LIST_MARKER_RE.sub(" ", text)
    out: List[float] = []
    for m in NUMBER_RE.findall(cleaned):
        try:
            out.append(float(m.replace(",", ".")))
        except ValueError:
            pass
    return out


class NumberGuard:
    @classmethod
    def audit_llm_response(cls, response_text: str, source: Any, allow_dosing_words: bool = False) -> Tuple[bool, List[str]]:
        allowed = extract_numbers_from_json(source)
        problems: List[str] = []
        for num in extract_numbers_from_text(response_text):
            if not any(abs(num - a) <= max(0.05, abs(a) * 0.01) for a in allowed):
                problems.append(f"{num:g}")
        for m in WORD_DOSE_RE.findall(response_text):
            problems.append(m)
        if not allow_dosing_words and DOSING_RE.search(response_text):
            problems.append("dosing_language")
        return (len(problems) == 0), problems
