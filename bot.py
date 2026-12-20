#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Avtosalon anketa Telegram boti.

Ishlash tartibi:
  - Gruppadagi odam PDF shartnoma faylini yuboradi
  - Bot PDF'ni o'qiydi, xaridor/avtomobil ma'lumotlarini ajratib oladi
  - Shartnoma raqamidan xaridor toifasini (harbiy/oddiy) aniqlaydi
  - Tegishli jadvaldan (yoki topilmasa formula bilan) sug'urta summasini hisoblaydi
  - To'ldirilgan ariza-anketa (.docx) faylini tayyorlab, gruppaga javob qaytaradi

Ishga tushirish:
  1) python3 -m venv venv && source venv/bin/activate
  2) pip install -r requirements.txt
  3) export BOT_TOKEN="<BotFather bergan token>"
  4) python3 bot.py
"""
import logging
import os
import tempfile

from telegram import Update
from telegram.constants import ParseMode
from telegram.ext import Application, MessageHandler, CommandHandler, ContextTypes, filters

from engine.pipeline import process_contract_pdf, PipelineError, NotAContract

logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s", level=logging.INFO
)
logger = logging.getLogger(__name__)

BOT_TOKEN = os.environ.get("BOT_TOKEN")


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "Salom! Men avtosalon shartnomasi (PDF) asosida sug'urta anketasini "
        "avtomatik to'ldiraman.\n\n"
        "Shartnoma PDF faylini shu yerga (yoki gruppaga) yuboring."
    )


async def handle_document(update: Update, context: ContextTypes.DEFAULT_TYPE):
    doc = update.message.document
    if not doc or not (doc.file_name or "").lower().endswith(".pdf"):
        return  # faqat PDF fayllarga javob beramiz, boshqa fayllarni e'tiborsiz qoldiramiz

    try:
        tg_file = await doc.get_file()
        pdf_bytes = bytes(await tg_file.download_as_bytearray())
    except Exception:
        logger.exception("Faylni yuklab olishda xatolik")
        return

    with tempfile.TemporaryDirectory() as tmp_dir:
        try:
            result = process_contract_pdf(pdf_bytes, tmp_dir)
        except NotAContract:
            # Bu PDF avtosalon shartnomasiga o'xshamaydi (chek, boshqa hujjat va h.k.) —
            # guruhda bunday fayllar ham yuborilishi mumkin, shuning uchun jim o'tkazib yuboramiz.
            return
        except PipelineError as e:
            await update.message.reply_text(f"❌ Xatolik: {e}")
            return
        except Exception:
            logger.exception("Kutilmagan xatolik")
            await update.message.reply_text(
                "❌ Kutilmagan xatolik yuz berdi. Shartnomani qo'lda tekshirib ko'ring."
            )
            return

        cd = result["contract_data"]
        ins = result["insurance"]

        caption_lines = [
            f"✅ Shartnoma: {cd.get('contract_no')}",
            f"Xaridor: {cd.get('buyer_full_name')}",
            f"Avtomobil: {cd.get('vehicle_model')}",
            f"Narx: {int(cd.get('total_price')):,} so'm",
            f"Sug'urta summasi: {int(ins['insured_sum']):,} so'm",
            f"Sug'urta badali: {int(ins['zalog']):,} so'm",
        ]
        if result["warnings"]:
            caption_lines.append("")
            caption_lines.extend(f"⚠️ {w}" for w in result["warnings"])

        caption = "\n".join(caption_lines)

        with open(result["docx_path"], "rb") as f:
            await update.message.reply_document(
                document=f,
                filename=os.path.basename(result["docx_path"]),
                caption=caption,
            )


def main():
    if not BOT_TOKEN:
        raise SystemExit("BOT_TOKEN environment o'zgaruvchisi o'rnatilmagan!")

    app = Application.builder().token(BOT_TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(MessageHandler(filters.Document.PDF, handle_document))

    logger.info("Bot ishga tushdi...")
    app.run_polling(allowed_updates=Update.ALL_TYPES)


if __name__ == "__main__":
    main()
