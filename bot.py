"""
TechRent OTP Bot
Пользователь пишет /start → бот присылает его chat_id
Пользователь вводит chat_id в форму регистрации → API шлёт код через бота
"""
import os
import logging
from telegram import Update, InlineKeyboardMarkup, InlineKeyboardButton
from telegram.ext import ApplicationBuilder, CommandHandler, MessageHandler, ContextTypes, filters

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

BOT_TOKEN = os.environ.get("TECHRENT_BOT_TOKEN", "")
API_URL = os.environ.get("API_URL", "https://techrent-api-production.up.railway.app")


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat_id = str(update.effective_chat.id)
    user = update.effective_user
    name = user.first_name or "друг"

    text = (
        f"👋 Привет, {name}!\n\n"
        f"Я OTP-бот *TechRent.ge* — платформы аренды строительной техники.\n\n"
        f"Твой Telegram ID:\n"
        f"`{chat_id}`\n\n"
        f"Скопируй этот ID и вставь в форму регистрации на сайте — "
        f"я пришлю тебе код подтверждения прямо сюда 🔐"
    )

    keyboard = InlineKeyboardMarkup([
        [InlineKeyboardButton("🌐 Открыть TechRent.ge", url="https://techrent.pages.dev/auth")]
    ])

    await update.message.reply_text(text, parse_mode="Markdown", reply_markup=keyboard)


async def help_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "Напиши /start чтобы получить свой Telegram ID для регистрации на TechRent.ge",
        parse_mode="Markdown"
    )


async def fallback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat_id = str(update.effective_chat.id)
    await update.message.reply_text(
        f"Твой Telegram ID: `{chat_id}`\n\nИспользуй /start для инструкций.",
        parse_mode="Markdown"
    )


def main():
    if not BOT_TOKEN:
        raise ValueError("TECHRENT_BOT_TOKEN не задан")

    app = ApplicationBuilder().token(BOT_TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("help", help_cmd))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, fallback))

    logger.info("TechRent OTP Bot started")
    app.run_polling(drop_pending_updates=True)


if __name__ == "__main__":
    main()
