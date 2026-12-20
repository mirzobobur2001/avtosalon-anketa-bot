"""Oddiy (harbiy bo'lmagan) xaridorlar uchun qo'lda kiritilgan belgilangan
sug'urta jadvali. Bu jadval rasm ko'rinishida foydalanuvchi tomonidan
taqdim etilgan (2026-12-20) va keyinchalik og'zaki aniqlashtirilgan:

- COBALT: har doim 50% boshlang'ich to'lov, 24 oy muddat
- DAMAS:  har doim 30% boshlang'ich to'lov, 30 oy muddat

Yangi modellar qo'shilganda shu ro'yxatga yangi yozuv qo'shish kifoya.
"""

ODDIY_JADVALI = [
    # COBALT
    {
        "brand": "COBALT",
        "modification": "GX-STYLE AT PLUS (MCM)",
        "price": 156_100_000,
        "down_pct": 0.50,
        "term_months": 24,
        "insured_sum": 78_050_000,
        "zalog": 1_300_000,
        "fin_risk": 50_000,
        "total_premium": 1_350_000,
    },
    {
        "brand": "COBALT",
        "modification": "GX-MIDNIGHT AT (MCM)",
        "price": 165_200_000,
        "down_pct": 0.50,
        "term_months": 24,
        "insured_sum": 82_600_000,
        "zalog": 1_350_000,
        "fin_risk": 50_000,
        "total_premium": 1_400_000,
    },
    # DAMAS
    {
        "brand": "DAMAS",
        "modification": "D11 STYLE",
        "price": 93_156_000,
        "down_pct": 0.30,
        "term_months": 30,
        "insured_sum": 65_209_200,
        "zalog": 1_400_000,
        "fin_risk": 50_000,
        "total_premium": 1_500_000,
    },
    {
        "brand": "DAMAS",
        "modification": "D3 STYLE",
        "price": 96_449_000,
        "down_pct": 0.30,
        "term_months": 30,
        "insured_sum": 67_514_300,
        "zalog": 1_550_000,
        "fin_risk": 50_000,
        "total_premium": 1_600_000,
    },
    {
        "brand": "DAMAS",
        "modification": "DAMAS-2 D2 STYLE PLUS (Дамас Делюкс пассажирский)",
        "price": 96_932_000,
        "down_pct": 0.30,
        "term_months": 30,
        "insured_sum": 67_852_400,
        "zalog": 1_650_000,
        "fin_risk": 50_000,
        "total_premium": 1_700_000,
    },
]


def find_oddiy_row(brand_guess, price, tolerance=50_000):
    """Try to find a matching row by brand keyword and price (within
    tolerance so'm, since contract price may be typed slightly
    differently)."""
    brand_guess = (brand_guess or "").upper()
    best = None
    for row in ODDIY_JADVALI:
        if row["brand"] in brand_guess or brand_guess in row["brand"]:
            if abs(row["price"] - price) <= tolerance:
                return row
            if best is None:
                best = row
    return None
