# -*- coding: utf-8 -*-
"""Foydalanuvchi tomonidan qo'lda belgilangan MAXSUS HOLATLAR.

Ba'zi narx + bosh to'lov + sug'urta muddati kombinatsiyasi uchun standart
formula/jadval hisob-kitobi o'rniga qat'iy belgilangan sug'urta badali
(zalog) ishlatilishi kerak bo'lishi mumkin (masalan avtosalon/mijoz bilan
alohida kelishilgan holatlarda). Bunday holatlar shu yerga qo'shiladi.

Har bir element:
  {"price": <narx so'mda>, "down_payment": <bosh to'lov so'mda>,
   "term_months": <sug'urta/to'lov muddati oyda>, "zalog": <belgilangan badal>}

Diqqat: bu umumiy qoidani (formula/jadvallarni) o'zgartirmaydi — faqat
quyida ro'yxatga olingan ANIQ kombinatsiyalar uchun ishlaydi.
"""

SPECIAL_CASES = [
    {
        # AVLIYOQULOVA SABOHAT HASANOVNA, shartnoma 1-444-2026-07299YG,
        # CAPTIVA Premier, 2026-12-26'da kelishilgan.
        "price": 349_900_000,
        "down_payment": 100_000_000,
        "term_months": 60,
        "zalog": 8_750_000,
    },
]

_TOLERANCE = 1_000  # so'm — kichik yaxlitlash/parsing farqlariga chidamli bo'lish uchun


def find_special_case(price, down_payment, term_months):
    """Mos kelgan maxsus holatni (dict) qaytaradi, topilmasa None."""
    if price is None or down_payment is None or term_months is None:
        return None
    for case in SPECIAL_CASES:
        if (
            abs(case["price"] - price) <= _TOLERANCE
            and abs(case["down_payment"] - down_payment) <= _TOLERANCE
            and case["term_months"] == term_months
        ):
            return case
    return None
