import os
import datetime
import smtplib
from email.mime.text import MIMEText

import whisper
from pydub import AudioSegment

from telegram import Update
from telegram.ext import (
    ApplicationBuilder,
    MessageHandler,
    ContextTypes,
    filters,
)

import gspread
from oauth2client.service_account import ServiceAccountCredentials

# ================= CONFIG =================

BOT_TOKEN = "7290116521:AAHk__7hiL6akvmI_Ueq7_WCkegx8SFJdrY" # 🔐 update with regenerated token
# BOT_TOKEN = "8174336388:AAEj712C8u-VPr9j6FV9gyQbYVdwKhnShpU"
AUTHORIZED_USER_ID = 1020735640

EA_EMAIL = "shareoptionpro55@gmail.com"
EMAIL_FROM = "shareoptionpro55@gmail.com"
EMAIL_PASSWORD = "qnoahkhrmxxqaume"
# EMAIL_PASSWORD = "tyvwovefekhquufg"

# 🔹 IMPORTANT: Spreadsheet FILE name and TAB name
SPREADSHEET_NAME = "UserName"   # Google Sheet FILE name
WORKSHEET_NAME = "Sheet1"       # Tab inside the sheet

VOICE_DIR = "voice"
os.makedirs(VOICE_DIR, exist_ok=True)

# ================= GOOGLE SHEET =================

scope = [
    "https://spreadsheets.google.com/feeds",
    "https://www.googleapis.com/auth/drive",
]

creds = ServiceAccountCredentials.from_json_keyfile_name(
    "shareoptionpro55credentials.json", scope
)
client = gspread.authorize(creds)

# ✅ CORRECT way to open Google Sheet
spreadsheet = client.open(SPREADSHEET_NAME)
sheet = spreadsheet.worksheet(WORKSHEET_NAME)

# ================= WHISPER =================

model = whisper.load_model("base")

# ================= EMAIL =================

def send_email(task):
    msg = MIMEText(f"New task received:\n\n{task}")
    msg["Subject"] = "New Voice Task"
    msg["From"] = EMAIL_FROM
    msg["To"] = EA_EMAIL

    with smtplib.SMTP("smtp.gmail.com", 587) as server:
        server.starttls()
        server.login(EMAIL_FROM, EMAIL_PASSWORD)
        server.send_message(msg)

# ================= VOICE HANDLER =================

async def handle_voice(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.message.from_user.id
    chat_id = update.message.chat.id

    # 🔐 Authorization check
    if user_id != AUTHORIZED_USER_ID:
        await context.bot.send_message(chat_id, "❌ Unauthorized user")
        return

    voice = update.message.voice
    file = await context.bot.get_file(voice.file_id)

    ogg_path = os.path.join(VOICE_DIR, "voice.ogg")
    wav_path = os.path.join(VOICE_DIR, "voice.wav")

    await file.download_to_drive(ogg_path)

    # Convert OGG → WAV
    AudioSegment.from_ogg(ogg_path).export(wav_path, format="wav")

    # Whisper transcription
    result = model.transcribe(
        wav_path,
        language="en",
        temperature=0.0
    )
    task_text = result["text"].strip()

    # Save to Google Sheet
    sheet.append_row([
        datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        user_id,
        task_text,
        "Sent to EA"
    ])

    # Send Email
    send_email(task_text)

    # Telegram confirmation
    await context.bot.send_message(
        chat_id,
        f"✅ Task delivered to EA:\n\n{task_text}"
    )

# ================= START BOT =================

app = ApplicationBuilder().token(BOT_TOKEN).build()
app.add_handler(MessageHandler(filters.VOICE, handle_voice))

print("🤖 Bot running with Whisper (Python 3.12)...")
app.run_polling()
