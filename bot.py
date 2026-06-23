"""
TechRent OTP Bot — pure httpx, no python-telegram-bot dependency
"""
import os
import asyncio
import json
import logging
import httpx

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
logger = logging.getLogger(__name__)

BOT_TOKEN = os.environ.get("TECHRENT_BOT_TOKEN", "")
BASE_URL = f"https://api.telegram.org/bot{BOT_TOKEN}"


async def send_message(chat_id: int | str, text: str, parse_mode: str = "Markdown", reply_markup=None):
    payload = {"chat_id": chat_id, "text": text, "parse_mode": parse_mode}
    if reply_markup:
        payload["reply_markup"] = json.dumps(reply_markup)
    async with httpx.AsyncClient() as client:
        await client.post(f"{BASE_URL}/sendMessage", json=payload, timeout=10)


async def handle_update(update: dict):
    message = update.get("message") or update.get("edited_message")
    if not message:
        return

    chat_id = message["chat"]["id"]
    text = message.get("text", "")
    user = message.get("from", {})
    name = user.get("first_name", "друг")

    if text.startswith("/start"):
        param = text[7:].strip()  # text after "/start "
        
        if param.startswith("link_"):
            # Telegram account linking flow
            token = param[5:]
            try:
                async with httpx.AsyncClient(timeout=10) as client:
                    resp = await client.post(
                        f"{API_URL}/api/v1/auth/telegram-link-confirm",
                        json={"token": token, "telegram_id": str(chat_id), "secret": "techrent-bot-secret-2026"},
                    )
                if resp.status_code == 200:
                    data = resp.json()
                    reply = (
                        f"✅ *Telegram привязан!*\n\n"
                        f"Аккаунт {data.get('user_name', '')} подключён.\n"
                        f"Теперь вы будете получать уведомления о новых заявках прямо в Telegram."
                    )
                    keyboard = {
                        "inline_keyboard": [[
                            {"text": "🏗️ Мой кабинет", "url": "https://techrent.pages.dev/dashboard/owner/"}
                        ]]
                    }
                else:
                    reply = "❌ Ссылка недействительна или истекла. Получите новую в личном кабинете."
                    keyboard = None
            except Exception as e:
                reply = f"⚠️ Ошибка подключения к серверу. Попробуйте позже."
                keyboard = None
            await send_message(chat_id, reply, reply_markup=keyboard)
        else:
            # Regular /start
            reply = (
                f"👋 Привет, {name}!\n\n"
                f"Я бот *TechRent.ge* — платформы аренды строительной техники в Грузии.\n\n"
                f"🆔 Твой Telegram ID:\n"
                f"`{chat_id}`\n\n"
                f"Используй этот ID для верификации аккаунта на сайте."
            )
            keyboard = {
                "inline_keyboard": [[
                    {"text": "🌐 Открыть TechRent.ge", "url": "https://techrent.pages.dev/auth/"}
                ]]
            }
            await send_message(chat_id, reply, reply_markup=keyboard)
    else:
        await send_message(
            chat_id,
            f"🆔 Твой Telegram ID: `{chat_id}`\n\nДля инструкций напиши /start",
        )


async def poll_updates():
    offset = 0
    logger.info("TechRent OTP Bot started (long-polling)")
    async with httpx.AsyncClient(timeout=35) as client:
        while True:
            try:
                resp = await client.get(
                    f"{BASE_URL}/getUpdates",
                    params={"offset": offset, "timeout": 30, "allowed_updates": ["message"]},
                )
                data = resp.json()
                if not data.get("ok"):
                    logger.error(f"Telegram error: {data}")
                    await asyncio.sleep(5)
                    continue

                for update in data.get("result", []):
                    offset = update["update_id"] + 1
                    asyncio.create_task(handle_update(update))

            except httpx.ReadTimeout:
                pass
            except Exception as e:
                logger.error(f"Poll error: {e}")
                await asyncio.sleep(5)


if __name__ == "__main__":
    if not BOT_TOKEN:
        raise ValueError("TECHRENT_BOT_TOKEN not set")
    asyncio.run(poll_updates())
