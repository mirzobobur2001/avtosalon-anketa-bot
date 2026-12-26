# -*- coding: utf-8 -*-
"""Matndan (guruh xabari yoki PDF caption'idan) qo'lda ko'rsatilgan
"bosh to'lov" (haqiqiy boshlang'ich to'lov) summasini ajratib olish.

Avtosalon xodimlari ba'zida xaridor shartnomada yozilgan foizdan ko'proq
bosh to'lov qilganini alohida xabar bilan bildirishadi. Format turlicha
bo'lishi mumkin, masalan:

  - "bosh to'lov 40 million"
  - "40 million to'laydi"
  - "40 million"            (hech qanday kalit so'zsiz, shunchaki summa)
  - "40mln"
  - "40.000.000"
  - "40,000,000"
  - "40 000 000"
  - "40000000"

parse_manual_down_payment(text) shu summani so'mda (int) qaytaradi,
hech narsa topilmasa None qaytaradi.
"""
import re

_MILLION_WORD = r"(?:million|mln|млн)"


def _normalize_apostrophes(text: str) -> str:
    return (
        text.replace("\u2019", "'")
        .replace("\u02bb", "'")
        .replace("\u02bc", "'")
        .replace("`", "'")
    )


def parse_manual_down_payment(text):
    """Berilgan matndan bosh to'lov summasini (so'mda, int) ajratib oladi.

    Hech narsa topilmasa None qaytaradi. Diqqat: bu funksiya shartnoma
    raqami, telefon raqami kabi boshqa uzun sonlarni ham summa deb
    o'qib yuborishi mumkin — shuning uchun chaqiruvchi kod buni faqat
    tegishli kontekstda (masalan, yaqinda qayta ishlangan shartnomaga
    reply/davomida) ishlatishi kerak.
    """
    if not text:
        return None
    text = _normalize_apostrophes(text)

    # 1) "<son> million/mln" ko'rinishi (masalan "40 million", "40.5mln")
    m = re.search(r"(\d+(?:[.,]\d+)?)\s*" + _MILLION_WORD + r"\b", text, re.IGNORECASE)
    if m:
        value = float(m.group(1).replace(",", "."))
        return int(round(value * 1_000_000))

    # 2) nuqta yoki vergul bilan guruhlangan to'liq summa (masalan "40.000.000")
    m = re.search(r"\b\d{1,3}(?:[.,]\d{3}){2,}\b", text)
    if m:
        digits = re.sub(r"[.,]", "", m.group(0))
        return int(digits)

    # 3) bo'sh joy bilan guruhlangan summa (masalan "40 000 000")
    m = re.search(r"\b\d{1,3}(?: \d{3}){2,}\b", text)
    if m:
        digits = re.sub(r" ", "", m.group(0))
        return int(digits)

    # 4) kamida 7 xonali oddiy son (masalan "40000000") — 1 mln so'mdan katta
    m = re.search(r"\b\d{7,}\b", text)
    if m:
        return int(m.group(0))

    return None
