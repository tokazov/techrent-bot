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

    if text == "/mybookings":
        # Get active bookings for this owner via API
        try:
            async with httpx.AsyncClient(timeout=10) as client:
                # First find user by telegram_id
                resp = await client.get(
                    f"{API_INTERNAL}/api/v1/bookings/by-telegram/{chat_id}",
                    headers={"X-Bot-Secret": BOT_INTERNAL_SECRET},
                )
            if resp.status_code == 200:
                bookings = resp.json()
                if not bookings:
                    reply = "📋 Активных заявок нет\n\nДобавьте технику в каталог чтобы получать заявки."
                else:
                    lines = ["📋 *Ваши активные заявки:*\n"]
                    for b in bookings[:10]:
                        status_map = {"pending": "⏳", "confirmed": "✅", "paid": "💳", "active": "🟢"}
                        icon = status_map.get(b.get("status", ""), "•")
                        lines.append(
                            f"{icon} `{b.get('booking_number')}` — "
                            f"{b.get('date_start','')[:10]} → {b.get('date_end','')[:10]}\n"
                            f"   ${b.get('owner_payout', 0):.0f}"
                        )
                    reply = "\n".join(lines)
            else:
                reply = "⚠️ Не удалось загрузить заявки. Проверьте привязку аккаунта."
        except Exception as e:
            reply = f"⚠️ Ошибка сервера: {e}"
        await send_message(chat_id, reply)
        return

    elif text == "/stats":
        try:
            async with httpx.AsyncClient(timeout=10) as client:
                resp = await client.get(
                    f"{API_INTERNAL}/api/v1/bookings/stats-by-telegram/{chat_id}",
                    headers={"X-Bot-Secret": BOT_INTERNAL_SECRET},
                )
            if resp.status_code == 200:
                d = resp.json()
                reply = (
                    f"📊 *Статистика за месяц*\n\n"
                    f"📋 Заявок всего: {d.get('total_bookings', 0)}\n"
                    f"✅ Завершено: {d.get('completed', 0)}\n"
                    f"⏳ Ожидают: {d.get('pending', 0)}\n"
                    f"💰 Доход: *${d.get('revenue', 0):.0f}*\n"
                    f"🏗 Техники: {d.get('equipment_count', 0)}"
                )
            else:
                reply = "⚠️ Не удалось загрузить статистику."
        except:
            reply = "⚠️ Ошибка сервера."
        await send_message(chat_id, reply)
        return

    elif text == "/help":
        reply = (
            "📖 *Команды TechRent.ge бота:*\n\n"
            "/mybookings — активные заявки\n"
            "/stats — статистика за месяц\n"
            "/start — привязка аккаунта и ID\n\n"
            "🌐 techrent.pages.dev"
        )
        await send_message(chat_id, reply)
        return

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


API_INTERNAL = "https://techrent-api-production.up.railway.app"
BOT_INTERNAL_SECRET = "techrent-bot-secret-2026"


async def answer_callback(callback_id: str, text: str):
    """Answer callback query to remove loading spinner."""
    async with httpx.AsyncClient() as client:
        await client.post(
            f"{BASE_URL}/answerCallbackQuery",
            json={"callback_query_id": callback_id, "text": text, "show_alert": False},
            timeout=5,
        )


async def edit_message_text(chat_id, message_id: int, text: str):
    """Edit bot message after button press."""
    async with httpx.AsyncClient() as client:
        await client.post(
            f"{BASE_URL}/editMessageText",
            json={"chat_id": chat_id, "message_id": message_id, "text": text, "parse_mode": "Markdown"},
            timeout=5,
        )


async def handle_callback(query: dict):
    """Handle inline button presses: confirm_{id} / decline_{id}"""
    callback_id = query["id"]
    data = query.get("data", "")
    chat_id = query["from"]["id"]
    message_id = query.get("message", {}).get("message_id")

    # Get token from Telegram user — need to look up by telegram_id
    # We call the API with internal secret to perform the action
    if data.startswith("confirm_") or data.startswith("decline_"):
        action = "confirm" if data.startswith("confirm_") else "cancel"
        booking_id = data.split("_")[1]

        try:
            async with httpx.AsyncClient(timeout=10) as client:
                resp = await client.post(
                    f"{API_INTERNAL}/api/v1/bookings/{booking_id}/{action}-by-telegram",
                    json={"telegram_id": str(chat_id), "secret": BOT_INTERNAL_SECRET},
                )

            if resp.status_code == 200:
                if action == "confirm":
                    await answer_callback(callback_id, "✅ Заявка подтверждена!")
                    if message_id:
                        await edit_message_text(chat_id, message_id,
                            f"✅ *Заявка подтверждена*\n\nАрендатор получил уведомление и может оплатить.")
                else:
                    await answer_callback(callback_id, "❌ Заявка отклонена")
                    if message_id:
                        await edit_message_text(chat_id, message_id,
                            f"❌ *Заявка отклонена*\n\nАрендатор получил уведомление.")
            else:
                detail = resp.json().get("detail", "Ошибка")
                await answer_callback(callback_id, f"⚠️ {detail}")
        except Exception as e:
            logger.error(f"Callback action error: {e}")
            await answer_callback(callback_id, "⚠️ Ошибка сервера")
    else:
        await answer_callback(callback_id, "")


async def poll_updates():
    offset = 0
    logger.info("TechRent OTP Bot started (long-polling)")
    async with httpx.AsyncClient(timeout=35) as client:
        while True:
            try:
                resp = await client.get(
                    f"{BASE_URL}/getUpdates",
                    params={"offset": offset, "timeout": 30, "allowed_updates": ["message", "callback_query"]},
                )
                data = resp.json()
                if not data.get("ok"):
                    logger.error(f"Telegram error: {data}")
                    await asyncio.sleep(5)
                    continue

                for update in data.get("result", []):
                    offset = update["update_id"] + 1
                    if "callback_query" in update:
                        asyncio.create_task(handle_callback(update["callback_query"]))
                    elif "message" in update or "edited_message" in update:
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
