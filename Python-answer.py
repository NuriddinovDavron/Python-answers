import csv
import math
import re
from datetime import datetime, timezone

# ---------------------------------------------------------------- 1) phone

_ALLOWED = re.compile(r"^\+?[\d\s\-\(\)\.]+$")


def clean_phone(s: str) -> str | None:
    if not isinstance(s, str):
        return None
    s = s.strip()
    # Only digits, spaces, dashes, dots, brackets, and a '+' at the very start.
    if not s or not _ALLOWED.match(s):
        return None
    digits = re.sub(r"\D", "", s)

    if len(digits) == 9:                                  # local number
        national = digits
    elif len(digits) == 12 and digits.startswith("998"):  # with country code
        national = digits[3:]
    else:
        return None

    return "+998" + national


# ------------------------------------------------------- 2) latest_records

def _parse_dt(value):
    try:
        text = str(value).strip()
        if text.endswith(("Z", "z")):
            text = text[:-1] + "+00:00"
        dt = datetime.fromisoformat(text)
    except (ValueError, TypeError):
        return datetime.min.replace(tzinfo=timezone.utc)
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def latest_records(records:list[dict]) -> list[dict]:
    best = {}  # id -> (datetime, record)
    for rec in records:
        dt = _parse_dt(rec.get("updated_at"))
        rid = rec["id"]
        # '>=' so that on equal timestamps the later record in the list wins
        if rid not in best or dt >= best[rid][0]:
            best[rid] = (dt, rec)
    return [best[rid][1] for rid in sorted(best)]


# -------------------------------------------------------- 3) monthly_totals

def monthly_totals(csv_path:str) -> dict:
    totals = {}
    with open(csv_path, newline="", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        for row in reader:
            raw_date = (row.get("date") or "").strip()
            raw_amount = (row.get("amount") or "").strip()
            if not raw_date or not raw_amount:
                continue
            try:
                dt = datetime.strptime(raw_date, "%Y-%m-%d")
                amount = float(raw_amount)
            except (ValueError, TypeError):
                continue
            if not math.isfinite(amount):
                continue
            key = dt.strftime("%Y-%m")
            totals[key] = totals.get(key, 0.0) + amount
    return {k: round(totals[k], 2) for k in sorted(totals)}


# ----------------------------------------------------------------- 4) flatten

def flatten(d:dict) -> dict:
    out = {}

    def _walk(obj, prefix):
        for key, value in obj.items():
            new_key = f"{prefix}.{key}" if prefix else str(key)
            if isinstance(value, dict) and value:
                _walk(value, new_key)
            else:
                out[new_key] = value  # scalars, lists, empty dicts

    _walk(d, "")
    return out