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
import time

from telegram import Update
from telegram.constants import ParseMode
from telegram.ext import Application, MessageHandler, CommandHandler, ContextTypes, filters

from engine.pipeline import process_contract_pdf, recompute_with_override, PipelineError, NotAContract
from engine.override_parser import parse_manual_down_payment

logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s", level=logging.INFO
)
logger = logging.getLogger(__name__)

BOT_TOKEN = os.environ.get("BOT_TOKEN")

# Bu guruhlarda (masalan "... - Kapital Sug'urta" guruhlari) bot hech qanday
# javob yozmasligi, faqat shartnomalarni passiv tarzda (ichki holatini
# yangilab) tekshirishi kerak. Chat ID'larni vergul bilan ajratib
# SILENT_CHAT_IDS environment o'zgaruvchisiga yozib qo'ying (masalan:
# "-1001234567890,-1009876543210"). /chatid buyrug'i orqali guruh ID'sini
# topish mumkin.
SILENT_CHAT_IDS = {
    int(x) for x in os.environ.get("SILENT_CHAT_IDS", "").replace(" ", "").split(",") if x
}

# Shartnoma qayta ishlangandan keyin shuncha soniya ichida kelgan "bosh to'lov"
# xabari o'sha shartnomaga tegishli deb hisoblanadi (keyin e'tiborsiz qoldiriladi).
OVERRIDE_WINDOW_SECONDS = 30 * 60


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

    chat_id = update.effective_chat.id
    is_silent = chat_id in SILENT_CHAT_IDS

    # Agar shartnoma yuborilayotganda caption sifatida bosh to'lov summasi ham
    # yozilgan bo'lsa (masalan PDF'ni caption bilan yuborilsa), shuni darhol
    # hisobga olamiz.
    manual_override = parse_manual_down_payment(update.message.caption)

    with tempfile.TemporaryDirectory() as tmp_dir:
        try:
            result = process_contract_pdf(pdf_bytes, tmp_dir, manual_down_payment=manual_override)
        except NotAContract:
            # Bu PDF avtosalon shartnomasiga o'xshamaydi (chek, boshqa hujjat va h.k.) —
            # guruhda bunday fayllar ham yuborilishi mumkin, shuning uchun jim o'tkazib yuboramiz.
            return
        except PipelineError as e:
            if not is_silent:
                await update.message.reply_text(f"❌ Xatolik: {e}")
            return
        except Exception:
            logger.exception("Kutilmagan xatolik")
            if not is_silent:
                await update.message.reply_text(
                    "❌ Kutilmagan xatolik yuz berdi. Shartnomani qo'lda tekshirib ko'ring."
                )
            return

        cd = result["contract_data"]
        ins = result["insurance"]

        # Keyinroq alohida xabar bilan "bosh to'lov ... summasi" kelsa (masalan
        # shartnoma pastiga reply qilib yoki shunchaki keyingi xabar sifatida),
        # shu shartnomani qayta hisoblab bera olishimiz uchun eslab qolamiz.
        context.chat_data["last_contract"] = {
            "contract_data": cd,
            "doc_message_id": update.message.message_id,
            "timestamp": time.time(),
        }

        if is_silent:
            # Bu guruhda bot hech qanday javob yozmaydi — faqat ichki holatni
            # (last_contract) yangilab, passiv tarzda tekshirgan bo'ladi.
            return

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
            sent = await update.message.reply_document(
                document=f,
                filename=os.path.basename(result["docx_path"]),
                caption=caption,
            )
        context.chat_data["last_contract"]["bot_reply_message_id"] = sent.message_id


async def handle_text(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Guruhdagi oddiy matnli xabarlarni tekshiradi: agar unda "bosh to'lov"
    (haqiqiy boshlang'ich to'lov) summasi ko'rsatilgan bo'lsa va yaqinda
    (OVERRIDE_WINDOW_SECONDS ichida) shu guruhda shartnoma qayta ishlangan
    bo'lsa — o'sha shartnomani shu summa asosida qayta hisoblab, tuzatilgan
    anketani qaytadan yuboradi. Boshqa barcha matnli xabarlar e'tiborsiz
    qoldiriladi (botga javob yozishga majburlamaydi)."""
    text = update.message.text or ""
    amount = parse_manual_down_payment(text)
    if amount is None:
        return

    last = context.chat_data.get("last_contract")
    if not last:
        return
    if time.time() - last["timestamp"] > OVERRIDE_WINDOW_SECONDS:
        return  # juda eski — ehtimol boshqa shartnomaga tegishli, chalkashmaslik uchun o'tkazib yuboramiz

    chat_id = update.effective_chat.id
    is_silent = chat_id in SILENT_CHAT_IDS

    with tempfile.TemporaryDirectory() as tmp_dir:
        try:
            result = recompute_with_override(last["contract_data"], amount, tmp_dir)
        except Exception:
            logger.exception("Bosh to'lovni qayta hisoblashda xatolik")
            return

        if is_silent:
            return

        cd = result["contract_data"]
        ins = result["insurance"]
        caption_lines = [
            f"✏️ Tuzatilgan anketa (bosh to'lov: {int(amount):,} so'm)",
            f"Shartnoma: {cd.get('contract_no')}",
            f"Xaridor: {cd.get('buyer_full_name')}",
            f"Avtomobil: {cd.get('vehicle_model')}",
            f"Narx: {int(cd.get('total_price')):,} so'm",
            f"Sug'urta summasi: {int(ins['insured_sum']):,} so'm",
            f"Sug'urta badali: {int(ins['zalog']):,} so'm",
        ]
        caption = "\n".join(caption_lines)

        with open(result["docx_path"], "rb") as f:
            await update.message.reply_document(
                document=f,
                filename=os.path.basename(result["docx_path"]),
                caption=caption,
            )


async def chatid(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Guruh/chat ID'sini aniqlash uchun yordamchi buyruq (masalan
    SILENT_CHAT_IDS'ga qaysi guruhlarni qo'shishni bilish uchun)."""
    await update.message.reply_text(f"Chat ID: {update.effective_chat.id}")


def main():
    if not BOT_TOKEN:
        raise SystemExit("BOT_TOKEN environment o'zgaruvchisi o'rnatilmagan!")

    app = Application.builder().token(BOT_TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("chatid", chatid))
    app.add_handler(MessageHandler(filters.Document.PDF, handle_document))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_text))

    logger.info("Bot ishga tushdi...")
    app.run_polling(allowed_updates=Update.ALL_TYPES)


if __name__ == "__main__":
    main()
