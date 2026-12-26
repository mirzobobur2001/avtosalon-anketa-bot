# -*- coding: utf-8 -*-
"""UzAuto Motors / DRIVER'S VILLAGE avtosalon shartnomasi (PDF matni)dan
kerakli maydonlarni ajratib oluvchi modul.

Kirish: PDF dan ajratilgan (yoki Read tool orqali olingan) oddiy matn.
Chiqish: dict, ContractData maydonlari bilan.

Eslatma: bu regexlar ikkita real shartnoma namunasi asosida yozilgan.
Yangi namunalarda format biroz farq qilsa, ishlamay qolishi mumkin —
shunday holatda ParseError ko'tariladi va qo'lda tekshirish kerak bo'ladi.
"""
import re


class ParseError(Exception):
    pass


class NotAContractError(ParseError):
    """PDF matni avtosalon shartnomasiga o'xshamaydi (masalan: chek, boshqa hujjat).

    Bu holatda botda foydalanuvchiga xatolik xabari ko'rsatilmaydi — guruhda
    chek yoki boshqa PDF yuborilishi tabiiy holat, shuning uchun sukut saqlanadi.
    """
    pass


def _search(pattern, text, group=1, flags=re.IGNORECASE | re.DOTALL):
    m = re.search(pattern, text, flags)
    if not m:
        return None
    return m.group(group).strip()


def parse_contract(text: str) -> dict:
    data = {}

    # --- Shartnoma raqami ---
    contract_no = _search(r"№\s*([\w\-]+?)\s*-?\s*сонли\s*ШАРТНОМА", text)
    if not contract_no:
        raise NotAContractError("Shartnoma raqami topilmadi")
    data["contract_no"] = contract_no

    # --- Toifa: shartnoma raqamining охиридаги harflar ---
    m = re.search(r"(\d+)([A-Za-z]+)$", contract_no)
    suffix_letters = m.group(2).upper() if m else ""
    data["suffix_letters"] = suffix_letters
    if suffix_letters.startswith("Z") or suffix_letters.startswith("Y"):
        data["category"] = "harbiy"
    elif suffix_letters.startswith("SH"):
        data["category"] = "oddiy"
    else:
        data["category"] = "noma'lum"

    # --- Diler va vakili (odatda o'zgarmas, lekin baribir o'qiymiz) ---
    data["diler_vakili"] = _search(r"сонли Дилерлик шартномаси бўйича.*?,\s*([A-Za-z\s\.]+?)\s+ишончнома", text)
    data["diler_nomi"] = _search(r'"([^"]+)"\s*MCHJ', text) or "DRIVER`S VILLAGE"

    # --- Xaridor ---
    buyer = _search(r"ва\s+фуқаро\s+([^,]+),", text)
    data["buyer_full_name"] = buyer

    # passport series + number
    m = re.search(r"([A-Z]{2})\s*-\s*серияли\s*№\s*(\d+)", text)
    if m:
        data["passport_series"] = m.group(1)
        data["passport_number"] = m.group(2)

    # --- Avtomobil modeli, rangi, narxi (spetsifikatsiya jadvalidan) ---
    # Qator namunasi:
    #   "1 DAMAS-2 LB2 PLUS NEW Summit White(GAZ) дона 1 96 370 000.00 96 370 000.00"
    #   "1 COBALT GX-MIDNIGHT AT (MCM) Summit White(GAZ) дона 1 165 200 000.00 165 200 000.00"
    model_line = None
    for line in text.splitlines():
        if re.search(r"дона\s+1\s+[\d\s]+\.\d{2}\s+[\d\s]+\.\d{2}", line):
            model_line = line
            break
    if model_line:
        m2 = re.match(
            r"\s*1\s+(.+?)\s+дона\s+1\s+([\d ]+\.\d{2})\s+([\d ]+\.\d{2})",
            model_line,
        )
        if m2:
            rest = m2.group(1).strip()
            # rang odatda "<So'z(lar)>(<KOD>)" ko'rinishida oxirida keladi,
            # modeldagi "(MCM)" kabi qisqartmalardan farqli o'laroq rang nomi
            # faqat harf va bo'sh joylardan iborat bo'ladi.
            cm = re.match(r"^(.*?)\s+([A-Za-z]+\s+[A-Za-z]+\([A-Za-z]+\))$", rest)
            if cm:
                data["vehicle_model"] = cm.group(1).strip()
                data["vehicle_color"] = cm.group(2).strip()
            else:
                data["vehicle_model"] = rest
                data["vehicle_color"] = None
            data["unit_price"] = float(m2.group(2).replace(" ", ""))
            data["total_price"] = float(m2.group(3).replace(" ", ""))

    if "total_price" not in data:
        raise ParseError("Avtomobil narxi/modeli topilmadi — qo'lda tekshiring")

    # --- Boshlang'ich to'lov foizi (shartnomada yozilgan) ---
    # Diqqat: bu ko'pincha "30% dan kam bo'lmagan" kabi MINIMAL chegara bo'ladi,
    # xaridor amalda ko'proq boshlang'ich to'lov qilgan bo'lishi mumkin — shuning
    # uchun bu qiymatga ko'r-ko'rona ishonib bo'lmaydi, pastdagi to'lov jadvali
    # orqali hisoblangan haqiqiy summa ustunroq qo'yiladi (pipeline/compute'da).
    down_pct = _search(r"умумий қийматининг\s*(\d+)\s*%\s*фоизи", text)
    data["down_pct"] = float(down_pct) / 100.0 if down_pct else None

    # --- Bo'lib to'lash muddati (oy) ---
    # Diqqat: PDF matnga aylantirilganda "календар" va "ой давомида" orasida
    # qator ko'chishi (line-wrap) bo'lishi mumkin (masalan "...60 (oltmish)
    # календар\nой давомида..."), shuning uchun so'zlar orasida oddiy bo'shliq
    # emas, har qanday bo'shliq belgisi (\s+, \n ham) kutiladi.
    term = _search(r"(\d+)\s*\([^)]*\)\s*календар\s+ой\s+давомида", text)
    data["term_months"] = int(term) if term else None

    # --- Oylik to'lov summasi (to'lov jadvalining birinchi qatoridan) ---
    # Jadvaldagi har bir qator "<tartib_raqami> <kun.oy.yil> <summa>" ko'rinishida
    # takrorlanadi (3 ustunli jadval bitta qatorga tekislanadi). Shuning uchun
    # birinchi "kun.oy.yil summa" juftligini olish — bu aniq oylik to'lov miqdori,
    # va undan haqiqiy moliyalashtirilgan (sug'urtalanadigan) summani hisoblash
    # mumkin: umumiy_narx - (oylik_tolov * muddat_oy) = haqiqiy boshlang'ich to'lov.
    # Bu usul shartnomada yozilgan "kamida X%" degan taxminiy foizdan ancha aniqroq.
    monthly_payment_m = re.search(r"\d{2}\.\d{2}\.\d{4}\s+(\d+(?:\.\d+)?)", text)
    data["monthly_payment"] = float(monthly_payment_m.group(1)) if monthly_payment_m else None

    # --- Xaridor manzili, telefoni, JSHSHIR (9-band, "ТОМОНЛАРНИНГ МАНЗИЛЛАРИ") ---
    # Bu bo'lim ikki ustunli jadval (Dилер | Харидор) bo'lib, PDF matnga
    # aylantirilganda ikkala ustun bir qatorga yopishib qoladi. Shu sababli
    # xaridorga oid maydonlarni aniq o'ziga xos qo'shni matn bo'yicha topamiz.
    section9 = text[text.rfind("ТОМОНЛАРНИНГ МАНЗИЛЛАРИ"):] if "ТОМОНЛАРНИНГ МАНЗИЛЛАРИ" in text else text

    # "...дорогаМанзил: <manzil matni>" — shu qatorning qolgan qismi
    addr = _search(r"Манзил:\s*([^\n]+)", section9)
    data["buyer_address"] = addr

    jshshir = _search(r"ЖШШИР:\s*(\d+)", section9)
    data["buyer_jshshir"] = jshshir

    # Xaridorning telefon raqami doim "ИФУТ: <raqam> Тел.: <xaridor tel>"
    # qatorida keladi (dilerning o'z telefoni bundan keyinroq, ИФУТсиz keladi)
    buyer_phone = _search(r"ИФУТ:\s*\d+\s*Тел\.:\s*([\+\d\s\(\)\-]+)", section9)
    data["buyer_phone"] = buyer_phone.strip() if buyer_phone else None

    return data


if __name__ == "__main__":
    import sys
    with open(sys.argv[1], encoding="utf-8") as f:
        txt = f.read()
    import json
    print(json.dumps(parse_contract(txt), ensure_ascii=False, indent=2))
