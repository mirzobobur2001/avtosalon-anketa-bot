# Avtosalon Anketa Bot

UzAuto Motors / DRIVER'S VILLAGE avtosalon shartnomasi (PDF) asosida
"NEO INSURANCE CORP" ariza-anketasini (docx) avtomatik to'ldiruvchi
Telegram bot.

## Qanday ishlaydi

1. Gruppada kimdir shartnoma PDF faylini yuboradi
2. Bot PDF matnini o'qib, quyidagilarni ajratib oladi:
   - xaridor F.I.Sh., manzili, telefoni, passporti
   - avtomobil modeli, narxi
   - bo'lib to'lash muddati va boshlang'ich to'lov foizi
   - shartnoma raqami
3. Shartnoma raqamining oxiridagi harflardan xaridor toifasi aniqlanadi:
   - **Z** yoki **Y** → harbiy xizmatchi
   - **SH** → oddiy fuqaro
4. Toifaga qarab tegishli jadvaldan sug'urta summasi va badali qidiriladi:
   - Harbiy → `data/harbiy_jadvali.xlsx`
   - Oddiy → `engine/oddiy_jadvali.py` ichidagi qo'lda kiritilgan ro'yxat
   - Hech biri topilmasa → formula bilan taxminiy hisoblanadi va ogohlantiriladi
5. To'ldirilgan anketa (.docx) gruppaga javob sifatida yuboriladi

## O'rnatish

### 1. Talablar
- Python 3.10+
- Telegram bot tokeni (BotFather orqali, `/newbot`)

### 2. O'rnatish

```bash
cd avtosalon_bot
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

### 3. Ishga tushirish

```bash
export BOT_TOKEN="123456789:ABCdefGhIJKlmNoPQRstuVWXyz"
python3 bot.py
```

Bot ishga tushgach, uni Telegram gruppangizga qo'shing va **admin** qiling
(fayllarni o'qiy olishi uchun ortiqcha huquq kerak emas, oddiy a'zolik
yetarli — lekin ba'zi gruppa sozlamalarida botlar fayl yubora olishi uchun
ruxsat kerak bo'ladi).

### 4. Doimiy ishlab turishi uchun (VPS'da, masalan systemd bilan)

`/etc/systemd/system/avtosalon-bot.service` fayl yarating:

```ini
[Unit]
Description=Avtosalon Anketa Telegram Bot
After=network.target

[Service]
Type=simple
WorkingDirectory=/opt/avtosalon_bot
Environment=BOT_TOKEN=123456789:ABCdefGhIJKlmNoPQRstuVWXyz
ExecStart=/opt/avtosalon_bot/venv/bin/python3 bot.py
Restart=always
RestartSec=5

[Install]
WantedBy=multi-user.target
```

So'ng:

```bash
sudo systemctl daemon-reload
sudo systemctl enable --now avtosalon-bot
sudo systemctl status avtosalon-bot
```

Yoki Docker bilan (`Dockerfile` ilova qilingan):

```bash
docker build -t avtosalon-bot .
docker run -d --name avtosalon-bot -e BOT_TOKEN="..." --restart unless-stopped avtosalon-bot
```

## Yangi model yoki jadval qo'shish

- **Harbiylar jadvali**: `data/harbiy_jadvali.xlsx` faylini yangilang
  (ustunlar tartibi o'zgarmasligi kerak).
- **Oddiy odamlar jadvali**: `engine/oddiy_jadvali.py` faylidagi
  `ODDIY_JADVALI` ro'yxatiga yangi model qo'shing.

## Ma'lum cheklovlar

- PDF skan qilingan rasm bo'lsa (matn qatlami yo'q), bot ma'lumot
  ajrata olmaydi — bunday holatda xatolik haqida xabar beradi.
- Shartnoma formatida katta o'zgarish bo'lsa (masalan band raqamlari,
  so'z tartibi), `engine/contract_parser.py` dagi regexlarni yangilash
  kerak bo'lishi mumkin.
- Hozircha "oddiy odamlar" jadvalida faqat COBALT va DAMAS modellari bor.
