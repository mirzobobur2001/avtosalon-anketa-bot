"""Shartnoma ma'lumotlaridan sug'urta summasi/badalini aniqlash:
1) Harbiy bo'lsa — Excel jadvalidan qidiradi (yaxlitlash: 1000 so'mgacha yuqoriga)
2) Oddiy bo'lsa — qo'lda kiritilgan jadvaldan (COBALT/DAMAS) qidiradi
3) Hech biri topilmasa — formula bilan taxminiy hisoblaydi va buni belgilaydi
"""
import math

from .harbiy_jadvali import find_harbiy_row
from .oddiy_jadvali import find_oddiy_row
from .special_cases import find_special_case

HARBIY_RATE = 0.007  # 0.35% x 2 (fin risk + zalog)
ODDIY_RATE = 0.008   # 0.4% x 2


def _financed_from_schedule(price, monthly_payment, term_months):
    """To'lov jadvalidagi oylik to'lov summasidan haqiqiy moliyalashtirilgan
    (sug'urtalanadigan) qoldiqni hisoblaydi: umumiy_narx - (oylik*muddat).

    Bu shartnomada yozilgan "kamida X%" degan taxminiy foizdan ancha aniqroq,
    chunki xaridor ko'pincha belgilangan minimal foizdan ko'proq boshlang'ich
    to'lov qilgan bo'ladi — bunday holatda yozilgan % ishonchli emas, lekin
    oylik to'lov jadvali har doim haqiqiy qoldiqni aks ettiradi."""
    if not monthly_payment or not term_months:
        return None
    financed = monthly_payment * term_months
    financed = round(financed / 1000.0) * 1000  # 1958333.33*48 kabi kasrlarni tekislash
    if financed <= 0 or financed > price:
        return None
    return financed


def _round_up_1000(value):
    return math.ceil(value / 1000.0) * 1000


def _round_up_50000_with_margin(value, min_margin=10_000):
    """Oddiy mijozlar uchun (odatda bosh to'lovi standart % dan katta bo'lgan,
    formula orqali taxminiy hisoblangan hollarda): avval eng yaqin 50.000
    so'mgacha yuqoriga yaxlitlanadi; agar shu yaxlitlashdan hosil bo'lgan farq
    juda kichik (10.000 so'mdan kam) bo'lsa, ko'proq sug'urta mukofoti olish
    maqsadida yana bitta 50.000 so'mlik qadam qo'shiladi.

    Masalan: 897.600 -> 900.000 (farq 2.400, kichik) -> +50.000 -> 950.000
             737.600 -> 750.000 (farq 12.400, yetarli) -> 750.000 (o'zgarmaydi)
    """
    rounded = math.ceil(value / 50_000.0) * 50_000
    if rounded - value < min_margin:
        rounded += 50_000
    return rounded


def _formula_fallback(price, down_pct, term_months, category, financed_override=None):
    financed = financed_override if financed_override is not None else price * (1 - (down_pct or 0))
    rate = HARBIY_RATE if category == "harbiy" else ODDIY_RATE
    total_premium = financed * rate * ((term_months or 48) / 12)
    zalog = total_premium  # formula orqali fin_risk alohida ajratilmaydi
    if category == "harbiy":
        # Harbiylar uchun zalog har doim 1000 so'mgacha yuqoriga yaxlitlanadi —
        # jadvaldan topilganda ham, formula bilan taxminiy hisoblanganda ham.
        zalog = _round_up_1000(zalog)
    else:
        # Oddiy mijozlar uchun (bosh to'lov standart % dan farq qilgani sababli
        # formula bilan hisoblanganda): 50.000 so'mgacha yaxlitlash + kerak
        # bo'lsa qo'shimcha marja qadami.
        zalog = _round_up_50000_with_margin(zalog)
    return {
        "insured_sum": financed,
        "zalog": zalog,
        "fin_risk": 50_000,
        "total_premium": zalog + 50_000,
        "source": "formula (taxminiy)",
        "down_pct": down_pct,
        "term_months": term_months,
    }


def compute_insurance(contract_data: dict, manual_down_payment=None) -> dict:
    """manual_down_payment berilsa (so'mda) — bu avtosalon xodimi/agent tomonidan
    guruhda alohida ko'rsatilgan HAQIQIY bosh to'lov summasi bo'lib, shartnomaning
    o'z to'lov jadvalidan hisoblangan summadan ustun qo'yiladi (xaridor
    shartnomada ko'rsatilgandan ham, jadvaldan chiqqandan ham ko'proq to'lagan
    holatlar uchun)."""
    category = contract_data.get("category")
    price = contract_data["total_price"]
    model = contract_data.get("vehicle_model", "")

    down_pct = contract_data.get("down_pct")
    term_months = contract_data.get("term_months")

    if manual_down_payment is not None:
        # Qo'lda ko'rsatilgan bosh to'lov — shartnoma/jadval ma'lumotlaridan ustun.
        financed_from_schedule = price - manual_down_payment
        if financed_from_schedule <= 0 or financed_from_schedule > price:
            financed_from_schedule = None
    else:
        # To'lov jadvalidan hisoblangan haqiqiy moliyalashtirilgan summa bor bo'lsa,
        # undan aniq boshlang'ich to'lov foizini chiqaramiz — jadval bilan solishtirish
        # va formula fallback shu aniqroq % asosida ishlaydi.
        financed_from_schedule = _financed_from_schedule(
            price, contract_data.get("monthly_payment"), term_months
        )
    actual_down_pct = (
        (price - financed_from_schedule) / price if financed_from_schedule is not None else down_pct
    )

    # Narx + bosh to'lov + muddat ANIQ bir oldindan kelishilgan kombinatsiyaga
    # mos kelsa, standart jadval/formula o'rniga shu qat'iy belgilangan
    # badaldan foydalanamiz (bk. engine/special_cases.py).
    down_payment_amount = (
        price - financed_from_schedule if financed_from_schedule is not None else None
    )
    special = find_special_case(price, down_payment_amount, term_months)
    if special:
        return {
            "insured_sum": financed_from_schedule,
            "zalog": special["zalog"],
            "fin_risk": 50_000,
            "total_premium": special["zalog"] + 50_000,
            "source": "maxsus holat (qo'lda belgilangan)",
            "down_pct": actual_down_pct,
            "term_months": term_months,
        }

    if category == "harbiy":
        row = find_harbiy_row(model, model, price, actual_down_pct, term_months)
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
        return _formula_fallback(price, actual_down_pct, term_months, category,
                                  financed_override=financed_from_schedule)

    if category == "oddiy":
        row = find_oddiy_row(model, price, actual_down_pct, term_months)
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
        return _formula_fallback(price, actual_down_pct, term_months, category,
                                  financed_override=financed_from_schedule)

    # category noma'lum bo'lsa ham formula bilan taxminiy hisoblab, ogohlantiramiz
    result = _formula_fallback(price, actual_down_pct, term_months, "oddiy",
                               financed_override=financed_from_schedule)
    result["source"] = "formula (toifa noma'lum — tekshiring!)"
    return result
