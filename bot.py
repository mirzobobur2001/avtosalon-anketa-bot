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

from engine.pipeline import process_contract_pdf, PipelineError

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

    status_msg = await update.message.reply_text("Shartnoma qabul qilindi, qayta ishlanmoqda...")

    try:
        tg_file = await doc.get_file()
        pdf_bytes = bytes(await tg_file.download_as_bytearray())

        with tempfile.TemporaryDirectory() as tmp_dir:
            result = process_contract_pdf(pdf_bytes, tmp_dir)

            cd = result["contract_data"]
            ins = result["insurance"]

            category_label = {"harbiy": "Harbiy xizmatchi", "oddiy": "Oddiy fuqaro"}.get(
                cd.get("category"), "Noma'lum"
            )

            caption_lines = [
                f"✅ Shartnoma: {cd.get('contract_no')}",
                f"Xaridor: {cd.get('buyer_full_name')}",
                f"Avtomobil: {cd.get('vehicle_model')}",
                f"Narx: {int(cd.get('total_price')):,} so'm",
                f"Toifa: {category_label}",
                f"Sug'urta summasi: {int(ins['insured_sum']):,} so'm",
                f"Sug'urta badali (zalog): {int(ins['zalog']):,} so'm",
                f"Manba: {ins['source']}",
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

        await status_msg.delete()

    except PipelineError as e:
        await status_msg.edit_text(f"❌ Xatolik: {e}")
    except Exception:
        logger.exception("Kutilmagan xatolik")
        await status_msg.edit_text(
            "❌ Kutilmagan xatolik yuz berdi. Shartnomani qo'lda tekshirib ko'ring."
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
