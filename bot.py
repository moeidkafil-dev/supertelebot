import os
import io
import asyncio
import logging
from datetime import datetime

from PIL import Image
import qrcode
import requests
from googletrans import Translator
from gtts import gTTS

from telegram import (
    Update, InlineKeyboardButton, InlineKeyboardMarkup, InputFile
)
from telegram.ext import (
    Application, CommandHandler, MessageHandler, CallbackQueryHandler,
    ContextTypes, filters
)

logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO
)
logger = logging.getLogger(__name__)

TOKEN = os.getenv("BOT_TOKEN")
ADMIN_ID = os.getenv("ADMIN_ID")  # optional
PORT = int(os.environ.get("PORT", "8080"))
PUBLIC_URL = os.getenv("RENDER_EXTERNAL_URL")  # e.g. https://super-bot.onrender.com

# ---------- Utilities ----------

def is_admin(user_id: int) -> bool:
    return ADMIN_ID and str(user_id) == str(ADMIN_ID)

def ensure_token() -> None:
    if not TOKEN:
        raise RuntimeError("BOT_TOKEN env var is missing!")

# ---------- Handlers ----------

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_first = update.effective_user.first_name or "دوست عزیز"
    text = (
        f"سلام {user_first} 👋\n"
        "به سوپر بات خوش اومدی!\n"
        "از دکمه‌های زیر استفاده کن یا /help رو بزن."
    )
    kb = [
        [
            InlineKeyboardButton("🎙️ متن → ویس", callback_data="menu_tts"),
            InlineKeyboardButton("🔳 ساخت QR", callback_data="menu_qr")
        ],
        [
            InlineKeyboardButton("🐱 گربه", callback_data="cat"),
            InlineKeyboardButton("🐶 سگ", callback_data="dog"),
            InlineKeyboardButton("😂 میم", callback_data="meme"),
        ],
        [
            InlineKeyboardButton("🆔 دیدن آیدی", callback_data="menu_id"),
            InlineKeyboardButton("ℹ️ درباره", callback_data="menu_about"),
        ]
    ]
    await update.effective_message.reply_text(text, reply_markup=InlineKeyboardMarkup(kb))

async def help_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    help_text = (
        "📖 دستورات:\n"
        "/start - شروع\n"
        "/help - راهنما\n"
        "/id - نمایش آیدی عددی\n"
        "/about - درباره ربات\n"
        "/say <متن> - تبدیل متن به ویس (TTS)\n"
        "/qrcode <متن> - ساخت QR Code\n"
        "/translate <متن> - ترجمه (fa↔en)\n"
        "/cat - عکس گربه | /dog - عکس سگ | /meme - میم تصادفی\n"
        "عکس بفرست → برات استیکر می‌کنم 😎"
    )
    await update.effective_message.reply_text(help_text)

async def id_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = update.effective_user.id
    await update.effective_message.reply_text(f"🆔 آیدی شما: `{uid}`", parse_mode="Markdown")

async def about_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.effective_message.reply_text("🤖 سوپر‌بات روی Render (نسخه webhook، بدون کلید API). ساخته‌شده برای آموزش و فان!")

# ----- AI-lite: ساده سلام/خدافظ -----
async def smalltalk(update: Update, context: ContextTypes.DEFAULT_TYPE):
    text = (update.effective_message.text or "").strip().lower()
    if "سلام" in text:
        await update.effective_message.reply_text("سلام داداش 😎 حالت چطوره؟")
    elif "خدافظ" in text or "خداحافظ" in text:
        await update.effective_message.reply_text("فعلاً! دوباره بیا 😉")

# ----- TTS -----
async def say_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    args = context.args
    if not args:
        await update.effective_message.reply_text("متن رو بعد از دستور /say بنویس.")
        return
    text = " ".join(args)
    tts = gTTS(text=text, lang="fa" if any('\u0600' <= ch <= '\u06FF' for ch in text) else "en")
    buf = io.BytesIO()
    tts.write_to_fp(buf)
    buf.seek(0)
    await update.effective_message.reply_voice(voice=buf, caption="🎙️ متن به ویس")

# ----- QR Code -----
async def qrcode_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    args = context.args
    if not args:
        await update.effective_message.reply_text("متن/لینک رو بعد از دستور /qrcode بنویس.")
        return
    data = " ".join(args)
    img = qrcode.make(data)
    out = io.BytesIO()
    img.save(out, format="PNG")
    out.seek(0)
    await update.effective_message.reply_photo(photo=out, caption="🔳 QR Code آماده شد.")

# ----- Translate -----
async def translate_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    args = context.args
    if not args:
        await update.effective_message.reply_text("مثال:\n/translate سلام خوبی؟")
        return
    text = " ".join(args)
    translator = Translator()
    # تشخیص زبان
    det = translator.detect(text)
    target = "fa" if det.lang != "fa" else "en"
    res = translator.translate(text, dest=target)
    await update.effective_message.reply_text(f"🌐 ترجمه ({det.lang} → {target}):\n{res.text}")

# ----- Random media -----
async def cat_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    # cataas بدون کلید
    url = "https://cataas.com/cat"
    await update.effective_message.reply_photo(photo=url)

async def dog_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    # random.dog
    try:
        j = requests.get("https://random.dog/woof.json", timeout=10).json()
        url = j.get("url")
        if url and url.endswith((".mp4", ".webm")):
            await update.effective_message.reply_text("ویدیوی سگ اومد ولی فعلاً عکس می‌فرستم 😅")
            # fallback به عکس ثابت
            await update.effective_message.reply_photo(photo="https://images.dog.ceo/breeds/hound-english/n02089973_4119.jpg")
        else:
            await update.effective_message.reply_photo(photo=url)
    except Exception:
        await update.effective_message.reply_photo(photo="https://images.dog.ceo/breeds/hound-english/n02089973_4119.jpg")

async def meme_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    try:
        j = requests.get("https://meme-api.com/gimme", timeout=10).json()
        await update.effective_message.reply_photo(photo=j.get("url"), caption=j.get("title", "meme"))
    except Exception:
        await update.effective_message.reply_text("الان میم در دسترس نیست، دوباره امتحان کن.")

# ----- Photo → Sticker -----
async def photo_to_sticker(update: Update, context: ContextTypes.DEFAULT_TYPE):
    msg = update.effective_message
    if not msg.photo:
        return
    # بزرگ‌ترین سایز
    photo = msg.photo[-1]
    file = await context.bot.get_file(photo.file_id)
    # دانلود به حافظه
    bio = io.BytesIO()
    await file.download_to_memory(out=bio)
    bio.seek(0)
    img = Image.open(bio).convert("RGBA")
    # تبدیل به 512x512 با حفظ نسبت
    img.thumbnail((512, 512))
    out = io.BytesIO()
    img.save(out, format="WEBP")
    out.seek(0)
    await msg.reply_sticker(sticker=out)

# ----- Inline button callbacks -----
async def on_menu(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    data = query.data
    await query.answer()
    if data == "menu_tts":
        await query.message.reply_text("دستور نمونه:\n/say من خسته‌ام ولی باحال 😎")
    elif data == "menu_qr":
        await query.message.reply_text("دستور نمونه:\n/qrcode https://google.com")
    elif data == "menu_id":
        await id_cmd(update, context)
    elif data == "menu_about":
        await about_cmd(update, context)
    elif data == "cat":
        await cat_cmd(update, context)
    elif data == "dog":
        await dog_cmd(update, context)
    elif data == "meme":
        await meme_cmd(update, context)

# ----- Admin only -----
async def admin_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = update.effective_user.id
    if not is_admin(uid):
        await update.effective_message.reply_text("این بخش فقط برای ادمینه 🚫")
        return
    await update.effective_message.reply_text("ادمین عزیز خوش اومدی ✨")

# ---------- App Bootstrap ----------

def build_application() -> Application:
    ensure_token()
    app = Application.builder().token(TOKEN).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("help", help_cmd))
    app.add_handler(CommandHandler("id", id_cmd))
    app.add_handler(CommandHandler("about", about_cmd))
    app.add_handler(CommandHandler("say", say_cmd))
    app.add_handler(CommandHandler("qrcode", qrcode_cmd))
    app.add_handler(CommandHandler("translate", translate_cmd))
    app.add_handler(CommandHandler("cat", cat_cmd))
    app.add_handler(CommandHandler("dog", dog_cmd))
    app.add_handler(CommandHandler("meme", meme_cmd))
    app.add_handler(CommandHandler("admin", admin_cmd))

    app.add_handler(CallbackQueryHandler(on_menu))
    app.add_handler(MessageHandler(filters.TEXT & (~filters.COMMAND), smalltalk))
    app.add_handler(MessageHandler(filters.PHOTO, photo_to_sticker))
    return app

if __name__ == "__main__":
    application = build_application()

    # If Render exposes the public URL, configure webhook automatically
    if PUBLIC_URL:
        webhook_url = f"{PUBLIC_URL.rstrip('/')}/{TOKEN}"
        logger.info("Starting webhook on %s", webhook_url)
        application.run_webhook(
            listen="0.0.0.0",
            port=PORT,
            url_path=TOKEN,
            webhook_url=webhook_url,
        )
    else:
        # Fallback: polling (opens no port; suitable for local dev)
        logger.info("PUBLIC_URL not set. Running polling...")
        application.run_polling()
