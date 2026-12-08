import os
import sys
import base64
from getpass import getpass

import httpx
from telegram import ReplyKeyboardMarkup
from telegram.ext import Application, CommandHandler, MessageHandler, filters

TOKEN = os.getenv("BOT_TOKEN", "").strip()
if not TOKEN and sys.stdin.isatty():
    TOKEN = getpass("Telegram bot tokenini yozing: ").strip()
if not TOKEN:
    raise SystemExit("BOT_TOKEN muhit o'zgaruvchisini sozlang!")

MODEL = os.getenv("OLLAMA_MODEL", "qwen2.5vl:3b")
OLLAMA_URL = os.getenv("OLLAMA_URL", "http://127.0.0.1:11434").rstrip("/")

MENU = ReplyKeyboardMarkup([
    ["🧮 Matematika", "🇬🇧 Ingliz tili"],
    ["📸 Rasmli savol", "📝 Test tuzish"],
    ["📚 Fanlar", "🤖 AI yordamchi"],
    ["ℹ️ Bot haqida"]
], resize_keyboard=True)

PROMPT = (
    "Sen USTOZ AI nomli o'zbekcha ta'lim yordamchisisan. "
    "Matematika masalalarini bosqichma-bosqich tushuntir, ingliz tilini "
    "o'rgat, test va mashqlar tuz. Ingliz tili bo'limida so'ralganda "
    "inglizcha javob ber. Yoshga mos va xavfsiz javob ber. "
    "Xavfli ko'rsatmalar, jinsiy yoki grafik zo'ravonlik mazmunini berma. "
    "Shaxsiy ma'lumotlarni so'rama. Bilmagan narsangni to'qib chiqarma. "
    "O'quvchini mustaqil fikrlashga unda."
)

BUTTONS = {
    "🧮 Matematika": "Masalani yozing!",
    "🇬🇧 Ingliz tili": "Ingliz tilidan savolingizni yozing!",
    "📸 Rasmli savol": "Topshiriq rasmini yuboring!",
    "📝 Test tuzish": "Qaysi fandan test kerak?",
    "📚 Fanlar": "Fan nomi va savolingizni yozing!",
    "🤖 AI yordamchi": "Savolingizni yozing!"
}

async def start(update, context):
    context.user_data["mode"] = "AI yordamchi"
    await update.message.reply_text(
        "🎓 USTOZ AI botiga xush kelibsiz!\n\n"
        "Men sizning AI ta'lim yordamchingizman!\n"
        "Shaxsiy ma'lumotlarni yubormang. AI xato qilishi mumkin.\n\n"
        "Kerakli bo'limni tanlang 👇",
        reply_markup=MENU
    )

async def ask_ai(text, image=None):
    message = {"role": "user", "content": text}
    if image:
        message["images"] = [image]
    async with httpx.AsyncClient(timeout=180) as client:
        response = await client.post(
            OLLAMA_URL + "/api/chat",
            json={
                "model": MODEL,
                "stream": False,
                "messages": [
                    {"role": "system", "content": PROMPT},
                    message
                ],
                "options": {"num_predict": 1200}
            }
        )
        response.raise_for_status()
        return response.json()["message"]["content"]

async def send_answer(message, answer):
    answer = answer or "Javob olinmadi. Qayta urinib ko'ring."
    for i in range(0, len(answer), 2000):
        await message.reply_text(answer[i:i+2000])

async def chat(update, context):
    text = update.message.text
    if text == "ℹ️ Bot haqida":
        await update.message.reply_text(
            "🎓 USTOZ AI\n\n🇺🇿 O'zbekcha AI yordamchi\n"
            "💻 Developer: M_Rizo IT\n🚀 Versiya: 2.1"
        )
        return
    if text in BUTTONS:
        context.user_data["mode"] = text
        await update.message.reply_text(BUTTONS[text])
        return
    if len(text) > 4000:
        await update.message.reply_text("Savolni 4000 belgidan qisqaroq yozing.")
        return
    await update.message.reply_text("⏳ AI javob tayyorlamoqda...")
    try:
        mode = context.user_data.get("mode", "AI yordamchi")
        answer = await ask_ai(f"Bo'lim: {mode}\nSavol: {text}")
        await send_answer(update.message, answer)
    except Exception as exc:
        print("AI xatosi:", type(exc).__name__, flush=True)
        await update.message.reply_text("❌ Ollama bilan bog'lanishda xatolik!")

async def photo(update, context):
    await update.message.reply_text("📸 Rasm tahlil qilinmoqda...")
    try:
        picture = update.message.photo[-1]
        if picture.file_size and picture.file_size > 5 * 1024 * 1024:
            await update.message.reply_text("5 MB dan kichik rasm yuboring.")
            return
        file = await picture.get_file()
        data = await file.download_as_bytearray()
        image = base64.b64encode(data).decode("utf-8")
        answer = await ask_ai(
            update.message.caption or "Rasmdagi topshiriqni tushuntirib ber.",
            image
        )
        await send_answer(update.message, answer)
    except Exception as exc:
        print("Rasm xatosi:", type(exc).__name__, flush=True)
        await update.message.reply_text("❌ Rasmni tahlil qilishda xatolik!")

if __name__ == "__main__":
    app = Application.builder().token(TOKEN).build()
    app.add_handler(CommandHandler("start", start, filters=filters.ChatType.PRIVATE))
    app.add_handler(MessageHandler(
        filters.TEXT & ~filters.COMMAND & filters.ChatType.PRIVATE, chat
    ))
    app.add_handler(MessageHandler(filters.PHOTO & filters.ChatType.PRIVATE, photo))
    print("USTOZ AI ISHGA TUSHMOQDA! | M_Rizo IT", flush=True)
    app.run_polling()
