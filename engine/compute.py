"""Shartnoma ma'lumotlaridan sug'urta summasi/badalini aniqlash:
1) Harbiy bo'lsa — Excel jadvalidan qidiradi (yaxlitlash: 1000 so'mgacha yuqoriga)
2) Oddiy bo'lsa — qo'lda kiritilgan jadvaldan (COBALT/DAMAS) qidiradi
3) Hech biri topilmasa — formula bilan taxminiy hisoblaydi va buni belgilaydi
"""
import math

from .harbiy_jadvali import find_harbiy_row
from .oddiy_jadvali import find_oddiy_row

HARBIY_RATE = 0.007  # 0.35% x 2 (fin risk + zalog)
ODDIY_RATE = 0.008   # 0.4% x 2


def _formula_fallback(price, down_pct, term_months, category):
    financed = price * (1 - (down_pct or 0))
    rate = HARBIY_RATE if category == "harbiy" else ODDIY_RATE
    total_premium = financed * rate * ((term_months or 48) / 12)
    zalog = total_premium  # formula orqali fin_risk alohida ajratilmaydi
    return {
        "insured_sum": financed,
        "zalog": zalog,
        "fin_risk": 50_000,
        "total_premium": zalog + 50_000,
        "source": "formula (taxminiy)",
        "down_pct": down_pct,
        "term_months": term_months,
    }


def compute_insurance(contract_data: dict) -> dict:
    category = contract_data.get("category")
    price = contract_data["total_price"]
    model = contract_data.get("vehicle_model", "")

    down_pct = contract_data.get("down_pct")
    term_months = contract_data.get("term_months")

    if category == "harbiy":
        row = find_harbiy_row(model, model, price, down_pct, term_months)
        if row:
            return {
                "insured_sum": row["insured_sum"],
                "zalog": row["zalog_rounded"],
                "fin_risk": row["fin_risk"],
                "total_premium": row["zalog_rounded"] + row["fin_risk"],
                "source": "harbiy_jadvali.xlsx",
                "down_pct": row["down_pct"],
                "term_months": row["term_months"],
            }
        return _formula_fallback(
            price, contract_data.get("down_pct"), contract_data.get("term_months"), category
        )

    if category == "oddiy":
        row = find_oddiy_row(model, price, down_pct, term_months)
        if row:
            return {
                "insured_sum": row["insured_sum"],
                "zalog": row["zalog"],
                "fin_risk": row["fin_risk"],
                "total_premium": row["total_premium"],
                "source": "oddiy_jadvali (qo'lda kiritilgan)",
                "down_pct": row["down_pct"],
                "term_months": row["term_months"],
            }
        return _formula_fallback(
            price, contract_data.get("down_pct"), contract_data.get("term_months"), category
        )

    # category noma'lum bo'lsa ham formula bilan taxminiy hisoblab, ogohlantiramiz
    result = _formula_fallback(
        price, contract_data.get("down_pct"), contract_data.get("term_months"), "oddiy"
    )
    result["source"] = "formula (toifa noma'lum — tekshiring!)"
    return result
