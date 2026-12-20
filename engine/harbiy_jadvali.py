"""Harbiylar uchun sug'urta jadvalini Excel fayldan (data/harbiy_jadvali.xlsx)
o'qib, qidirish uchun ro'yxatga aylantiradi."""
import math
import os
import openpyxl

XLSX_PATH = os.path.join(os.path.dirname(__file__), "..", "data", "harbiy_jadvali.xlsx")

_CACHE = None


def _round_up_1000(value):
    return math.ceil(value / 1000.0) * 1000


def load_harbiy_jadvali(path=XLSX_PATH):
    global _CACHE
    if _CACHE is not None:
        return _CACHE

    wb = openpyxl.load_workbook(path, data_only=True)
    ws = wb.active
    rows = []
    for row in ws.iter_rows(min_row=4, max_col=12):
        vals = [c.value for c in row]
        if vals[0] is None or vals[1] is None:
            continue
        (idx, model, modification, price, down_pct, down_sum, term_months,
         monthly_payment, insured_sum, zalog, fin_risk, total) = vals[:12]
        rows.append({
            "model": str(model).strip().upper(),
            "modification": str(modification).strip().upper(),
            "price": float(price),
            "down_pct": float(down_pct),
            "term_months": int(term_months),
            "insured_sum": float(insured_sum),
            "zalog": float(zalog),
            "zalog_rounded": _round_up_1000(float(zalog)),
            "fin_risk": float(fin_risk),
            "total_premium": float(total),
            "total_premium_rounded": _round_up_1000(float(zalog)) + float(fin_risk),
        })
    _CACHE = rows
    return rows


def find_harbiy_row(model_guess, modification_guess, price, tolerance=10_000):
    rows = load_harbiy_jadvali()
    model_guess = (model_guess or "").upper()
    modification_guess = (modification_guess or "").upper()

    # 1) exact-ish match: model contained + price close
    candidates = [r for r in rows if abs(r["price"] - price) <= tolerance]
    if not candidates:
        # widen: match on model name alone
        candidates = [r for r in rows if r["model"] in model_guess or model_guess in r["model"]]
        if not candidates:
            return None

    # Prefer one whose modification string overlaps the guess
    for r in candidates:
        if r["modification"] and (r["modification"] in modification_guess or
                                   modification_guess in r["modification"]):
            return r
    # otherwise just return the closest price match
    candidates.sort(key=lambda r: abs(r["price"] - price))
    return candidates[0]
