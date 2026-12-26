"""PDF -> matn -> tahlil -> hisob-kitob -> to'ldirilgan anketa (docx).

Bu modul butun jarayonni bitta funksiyaga birlashtiradi, shunda uni
istalgan interfeys (Telegram bot, CLI, boshqa skript) chaqira oladi.
"""
import io
import os

import pdfplumber

from .contract_parser import parse_contract, ParseError, NotAContractError
from .compute import compute_insurance
from .anketa import build_anketa


class PipelineError(Exception):
    pass


class NotAContract(PipelineError):
    """PDF avtosalon shartnomasiga o'xshamaydi (chek yoki boshqa hujjat bo'lishi mumkin).

    Botda bu holat xatolik sifatida ko'rsatilmaydi — jim o'tkazib yuboriladi.
    """
    pass


def extract_pdf_text(pdf_bytes: bytes) -> str:
    with pdfplumber.open(io.BytesIO(pdf_bytes)) as pdf:
        return "\n".join(page.extract_text() or "" for page in pdf.pages)


def process_contract_pdf(pdf_bytes: bytes, out_dir: str, manual_down_payment=None) -> dict:
    """Natija: {"contract_data":..., "insurance":..., "docx_path":..., "warnings": [...]}

    manual_down_payment: agar PDF caption'ida xodim haqiqiy bosh to'lov summasini
    ko'rsatgan bo'lsa (so'mda), shu summa shartnoma/jadval ma'lumotlaridan ustun
    qo'yiladi (engine.compute.compute_insurance ga uzatiladi)."""
    text = extract_pdf_text(pdf_bytes)
    if not text.strip():
        raise PipelineError(
            "PDF ichidan matn o'qib bo'lmadi (skan qilingan rasm bo'lishi mumkin)."
        )

    try:
        contract_data = parse_contract(text)
    except NotAContractError:
        raise NotAContract("Bu PDF avtosalon shartnomasiga o'xshamaydi")
    except ParseError as e:
        raise PipelineError(f"Shartnomadan ma'lumot ajratib bo'lmadi: {e}")

    insurance = compute_insurance(contract_data, manual_down_payment=manual_down_payment)

    warnings = []
    if manual_down_payment is not None:
        warnings.append(
            f"✏️ Qo'lda ko'rsatilgan bosh to'lov asosida hisoblandi: "
            f"{int(manual_down_payment):,} so'm."
        )
    else:
        if "formula" in insurance["source"]:
            warnings.append(
                "Diqqat: bu shartnoma uchun tayyor jadvalda mos qator topilmadi, "
                "shuning uchun summalar FORMULA bilan taxminiy hisoblandi. "
                "Iltimos, tekshirib chiqing!"
            )
        stated_pct = contract_data.get("down_pct")
        used_pct = insurance.get("down_pct")
        if stated_pct is not None and used_pct is not None and abs(used_pct - stated_pct) > 0.02:
            warnings.append(
                f"Diqqat: xaridor shartnomada yozilgan {stated_pct*100:.0f}% dan farqli "
                f"({used_pct*100:.1f}%) boshlang'ich to'lov qilgan (to'lov jadvali asosida "
                f"hisoblandi). Summalar shunga mos tuzatildi, tekshirib chiqing."
            )
    if contract_data.get("category") == "noma'lum":
        warnings.append(
            "Diqqat: shartnoma raqamidan xaridor toifasini (harbiy/oddiy) aniqlab bo'lmadi."
        )

    safe_name = "".join(
        c for c in contract_data["buyer_full_name"].split()[0] if c.isalnum()
    ) or "xaridor"
    out_path = os.path.join(out_dir, f"ariza-anketa-{safe_name}.docx")
    build_anketa(contract_data, insurance, out_path)

    return {
        "contract_data": contract_data,
        "insurance": insurance,
        "docx_path": out_path,
        "warnings": warnings,
    }


def recompute_with_override(contract_data: dict, manual_down_payment, out_dir: str) -> dict:
    """Oldin PDF'dan ajratib olingan contract_data'ni QAYTA PARSE QILMASDAN,
    faqat qo'lda ko'rsatilgan bosh to'lov summasi asosida sug'urtani qayta
    hisoblab, tuzatilgan anketa (.docx) tayyorlaydi. Guruhda shartnoma PDF'idan
    keyin alohida "bosh to'lov ... summasi" xabari kelganda ishlatiladi."""
    insurance = compute_insurance(contract_data, manual_down_payment=manual_down_payment)
    warnings = [
        f"✏️ Qo'lda ko'rsatilgan bosh to'lov asosida qayta hisoblandi: "
        f"{int(manual_down_payment):,} so'm."
    ]
    safe_name = "".join(
        c for c in contract_data["buyer_full_name"].split()[0] if c.isalnum()
    ) or "xaridor"
    out_path = os.path.join(out_dir, f"ariza-anketa-{safe_name}-tuzatilgan.docx")
    build_anketa(contract_data, insurance, out_path)

    return {
        "contract_data": contract_data,
        "insurance": insurance,
        "docx_path": out_path,
        "warnings": warnings,
    }
