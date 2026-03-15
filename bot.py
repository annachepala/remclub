"""
RemClub Telegram Bot
Handles subscription flow, payment simulation, reminders, and channel access.

Usage:
  BOT_TOKEN=<token> CHANNEL_INVITE_LINK=<link> python3 bot.py

For production payment, integrate Telegram Payments (ProviderToken).
For MVP testing, a "demo payment" button is included.
"""
import os
import asyncio
import logging
from datetime import datetime, timedelta

import aiohttp
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from telegram import (
    Update, InlineKeyboardButton, InlineKeyboardMarkup, BotCommand
)
from telegram.ext import (
    Application, CommandHandler, CallbackQueryHandler,
    ContextTypes, MessageHandler, filters
)

logging.basicConfig(
    format="%(asctime)s — %(name)s — %(levelname)s — %(message)s",
    level=logging.INFO
)
logger = logging.getLogger(__name__)

# ── Config ────────────────────────────────────────────────────────────────────
BOT_TOKEN = os.getenv("BOT_TOKEN", "")
API_BASE = os.getenv("API_BASE", "http://localhost:8000")
CHANNEL_INVITE_LINK = os.getenv("CHANNEL_INVITE_LINK", "https://t.me/+XXXXXXXXXXXXXXXXXX")
CHANNEL_ID = os.getenv("CHANNEL_ID", "")  # e.g. -1001234567890
SUBSCRIPTION_PRICE = 500
SUBSCRIPTION_DAYS = 30

# ── Texts ─────────────────────────────────────────────────────────────────────
WELCOME_TEXT = """🏠 *Добро пожаловать в RemClub!*

Закрытый клуб выгодных закупок для ремонта и дома.

Мы собираем лучшие предложения от поставщиков по категориям:
• 🧱 Стройматериалы
• 🎨 Отделочные материалы
• 🚿 Сантехника
• 💡 Освещение
• 🛋️ Мебель
• 🚪 Двери
• 🏠 Бытовая техника
• 🌿 Декор

💰 Подписка: *500 ₽/месяц*

Вы получаете доступ к закрытому каналу с регулярно обновляемыми предложениями. Покупки совершаются напрямую у поставщиков — мы лишь помогаем найти лучшие условия."""

WHAT_INSIDE_TEXT = """📦 *Что внутри RemClub?*

✅ *3–7 новых предложений каждую неделю* по всем категориям ремонта и дома

✅ *Рубрика «Предложение недели»* — самый сильный оффер

✅ *Тематические подборки:*
   — для ванной, кухни, коттеджа
   — для черновой и чистовой отделки
   — для комплектации квартиры

✅ *Экспертная фильтрация* — только проверенные поставщики

✅ *Удобная навигация* по хэштегам и категориям

🔔 *Напоминания о продлении* за 3 и 1 день до окончания

⚠️ *Важно:* Сервис предоставляет информационный доступ к подборке предложений. Покупка товаров совершается *напрямую у поставщиков*. Сервис не является продавцом товара и не несёт ответственности за логистику и возвраты."""

PAYMENT_TEXT = """💳 *Оплата подписки RemClub*

Стоимость: *500 ₽ / 30 дней*

После оплаты вы немедленно получите:
• Ссылку для входа в закрытый канал
• Доступ ко всем актуальным предложениям
• Напоминания о продлении

Нажмите кнопку ниже для оплаты:"""

PAYMENT_DEMO_TEXT = """⚠️ *Демо-режим оплаты*

В тестовом режиме оплата симулируется автоматически.
В продакшене здесь будет реальная оплата через Telegram Payments.

Нажмите «Подтвердить оплату» для активации подписки:"""


# ── API Helpers ───────────────────────────────────────────────────────────────
async def api_register_user(tg_id: str, username: str, first_name: str):
    try:
        async with aiohttp.ClientSession() as s:
            await s.post(f"{API_BASE}/api/user", data={
                "telegram_user_id": tg_id,
                "username": username or "",
                "first_name": first_name or "",
            })
    except Exception as e:
        logger.error(f"api_register_user error: {e}")


async def api_get_status(tg_id: str) -> dict:
    try:
        async with aiohttp.ClientSession() as s:
            r = await s.get(f"{API_BASE}/api/subscription/status/{tg_id}")
            return await r.json()
    except Exception as e:
        logger.error(f"api_get_status error: {e}")
        return {"status": "error", "channel_access": False}


async def api_create_payment(tg_id: str) -> str:
    try:
        async with aiohttp.ClientSession() as s:
            r = await s.post(f"{API_BASE}/api/payment/create", json={
                "telegram_user_id": tg_id,
                "amount_rub": SUBSCRIPTION_PRICE,
                "period_days": SUBSCRIPTION_DAYS,
            })
            data = await r.json()
            return data.get("payment_id", "")
    except Exception as e:
        logger.error(f"api_create_payment error: {e}")
        return ""


async def api_confirm_payment(payment_id: str, tg_id: str) -> dict:
    try:
        async with aiohttp.ClientSession() as s:
            r = await s.post(f"{API_BASE}/api/payment/confirm", json={
                "payment_id": payment_id,
                "telegram_user_id": tg_id,
            })
            return await r.json()
    except Exception as e:
        logger.error(f"api_confirm_payment error: {e}")
        return {"status": "error"}


async def api_get_reminders() -> dict:
    try:
        async with aiohttp.ClientSession() as s:
            r = await s.get(f"{API_BASE}/api/reminders/due")
            return await r.json()
    except Exception as e:
        logger.error(f"api_get_reminders error: {e}")
        return {}


async def api_mark_reminder(tg_id: str, days: int):
    try:
        async with aiohttp.ClientSession() as s:
            await s.post(f"{API_BASE}/api/reminders/mark_sent", data={
                "telegram_user_id": tg_id,
                "days": str(days),
            })
    except Exception as e:
        logger.error(f"api_mark_reminder error: {e}")


async def api_check_expired() -> list:
    try:
        async with aiohttp.ClientSession() as s:
            r = await s.get(f"{API_BASE}/api/expired/check")
            data = await r.json()
            return data.get("expired", [])
    except Exception as e:
        logger.error(f"api_check_expired error: {e}")
        return []


# ── Keyboards ─────────────────────────────────────────────────────────────────
def kb_main(has_access: bool = False):
    buttons = [
        [InlineKeyboardButton("💳 Получить доступ", callback_data="pay")],
        [InlineKeyboardButton("📦 Что внутри?", callback_data="what_inside")],
    ]
    if has_access:
        buttons.insert(0, [InlineKeyboardButton("🔗 Войти в канал", callback_data="channel")])
        buttons.insert(1, [InlineKeyboardButton("📊 Мой статус", callback_data="status")])
    else:
        buttons.append([InlineKeyboardButton("📊 Мой статус", callback_data="status")])
    return InlineKeyboardMarkup(buttons)


def kb_payment(payment_id: str):
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("✅ Подтвердить оплату (демо)", callback_data=f"confirm_pay:{payment_id}")],
        [InlineKeyboardButton("❌ Отмена", callback_data="cancel")],
    ])


def kb_after_payment():
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("🔗 Войти в закрытый канал", callback_data="channel")],
        [InlineKeyboardButton("📊 Мой статус", callback_data="status")],
    ])


def kb_renew():
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("🔄 Продлить подписку", callback_data="pay")],
        [InlineKeyboardButton("📊 Мой статус", callback_data="status")],
    ])


# ── Handlers ──────────────────────────────────────────────────────────────────
async def cmd_start(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    tg_id = str(user.id)
    await api_register_user(tg_id, user.username or "", user.first_name or "")
    status = await api_get_status(tg_id)
    has_access = status.get("channel_access", False)
    await update.message.reply_text(
        WELCOME_TEXT,
        parse_mode="Markdown",
        reply_markup=kb_main(has_access),
    )


async def cmd_status(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    tg_id = str(update.effective_user.id)
    status = await api_get_status(tg_id)
    await _send_status(update.message.reply_text, tg_id, status)


async def _send_status(reply_fn, tg_id: str, status: dict):
    sub_status = status.get("status", "not_found")
    end_at = status.get("subscription_end_at")
    days_left = status.get("days_left")

    if sub_status == "active":
        end_str = ""
        if end_at:
            try:
                dt = datetime.fromisoformat(end_at.replace("Z", "+00:00"))
                end_str = dt.strftime("%d.%m.%Y")
            except Exception:
                end_str = end_at
        text = (
            f"✅ *Подписка активна*\n\n"
            f"📅 Действует до: *{end_str}*\n"
            f"⏳ Осталось: *{days_left} дн.*\n\n"
            f"Нажмите кнопку ниже, чтобы войти в канал."
        )
        kb = kb_after_payment()
    elif sub_status in ("expired", "inactive"):
        text = (
            "⏰ *Подписка истекла*\n\n"
            "Ваш доступ к закрытому каналу приостановлен.\n"
            "Продлите подписку, чтобы снова получить доступ к актуальным предложениям."
        )
        kb = kb_renew()
    else:
        text = (
            "ℹ️ *Подписка не оформлена*\n\n"
            "Оформите подписку RemClub за 500 ₽/мес и получите доступ к закрытому каналу с выгодными предложениями."
        )
        kb = kb_main(False)

    await reply_fn(text, parse_mode="Markdown", reply_markup=kb)


async def callback_handler(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    tg_id = str(query.from_user.id)
    data = query.data

    if data == "what_inside":
        await query.edit_message_text(
            WHAT_INSIDE_TEXT,
            parse_mode="Markdown",
            reply_markup=InlineKeyboardMarkup([
                [InlineKeyboardButton("💳 Получить доступ", callback_data="pay")],
                [InlineKeyboardButton("← Назад", callback_data="back_main")],
            ]),
        )

    elif data == "pay":
        status = await api_get_status(tg_id)
        if status.get("channel_access"):
            # Already has access — offer renewal
            end_at = status.get("subscription_end_at", "")
            end_str = ""
            if end_at:
                try:
                    dt = datetime.fromisoformat(end_at.replace("Z", "+00:00"))
                    end_str = dt.strftime("%d.%m.%Y")
                except Exception:
                    end_str = end_at
            await query.edit_message_text(
                f"✅ У вас уже есть активная подписка до *{end_str}*.\n\n"
                f"Хотите продлить её ещё на 30 дней?",
                parse_mode="Markdown",
                reply_markup=InlineKeyboardMarkup([
                    [InlineKeyboardButton("🔄 Продлить (+30 дней)", callback_data="pay_new")],
                    [InlineKeyboardButton("← Назад", callback_data="back_main")],
                ]),
            )
        else:
            payment_id = await api_create_payment(tg_id)
            if not payment_id:
                await query.edit_message_text(
                    "❌ Ошибка создания платежа. Попробуйте позже.",
                    reply_markup=InlineKeyboardMarkup([[
                        InlineKeyboardButton("← Назад", callback_data="back_main")
                    ]]),
                )
                return
            ctx.user_data["pending_payment_id"] = payment_id
            await query.edit_message_text(
                PAYMENT_DEMO_TEXT,
                parse_mode="Markdown",
                reply_markup=kb_payment(payment_id),
            )

    elif data == "pay_new":
        payment_id = await api_create_payment(tg_id)
        if not payment_id:
            await query.edit_message_text("❌ Ошибка. Попробуйте позже.")
            return
        ctx.user_data["pending_payment_id"] = payment_id
        await query.edit_message_text(
            PAYMENT_DEMO_TEXT,
            parse_mode="Markdown",
            reply_markup=kb_payment(payment_id),
        )

    elif data.startswith("confirm_pay:"):
        payment_id = data.split(":", 1)[1]
        await query.edit_message_text("⏳ Обрабатываем оплату...", parse_mode="Markdown")
        result = await api_confirm_payment(payment_id, tg_id)
        if result.get("status") == "paid":
            end_at = result.get("subscription_end_at", "")
            end_str = ""
            if end_at:
                try:
                    dt = datetime.fromisoformat(end_at.replace("Z", "+00:00"))
                    end_str = dt.strftime("%d.%m.%Y")
                except Exception:
                    end_str = end_at
            await query.edit_message_text(
                f"🎉 *Оплата прошла успешно!*\n\n"
                f"✅ Подписка активна до *{end_str}*\n\n"
                f"Нажмите кнопку ниже, чтобы войти в закрытый канал RemClub:",
                parse_mode="Markdown",
                reply_markup=kb_after_payment(),
            )
        else:
            await query.edit_message_text(
                "❌ *Не удалось подтвердить оплату.*\n\nПопробуйте ещё раз или обратитесь в поддержку.",
                parse_mode="Markdown",
                reply_markup=InlineKeyboardMarkup([[
                    InlineKeyboardButton("🔄 Попробовать снова", callback_data="pay"),
                ]]),
            )

    elif data == "channel":
        status = await api_get_status(tg_id)
        if status.get("channel_access"):
            await query.edit_message_text(
                f"🔗 *Ваша ссылка для входа в канал:*\n\n{CHANNEL_INVITE_LINK}\n\n"
                f"⚠️ Ссылка персональная. Не передавайте её другим людям.",
                parse_mode="Markdown",
                reply_markup=InlineKeyboardMarkup([
                    [InlineKeyboardButton("📊 Мой статус", callback_data="status")],
                    [InlineKeyboardButton("← Главное меню", callback_data="back_main")],
                ]),
            )
        else:
            await query.edit_message_text(
                "❌ *Доступ к каналу недоступен.*\n\nОформите или продлите подписку.",
                parse_mode="Markdown",
                reply_markup=kb_main(False),
            )

    elif data == "status":
        status = await api_get_status(tg_id)
        await _send_status(query.edit_message_text, tg_id, status)

    elif data == "back_main":
        status = await api_get_status(tg_id)
        has_access = status.get("channel_access", False)
        await query.edit_message_text(
            WELCOME_TEXT,
            parse_mode="Markdown",
            reply_markup=kb_main(has_access),
        )

    elif data == "cancel":
        await query.edit_message_text(
            "Операция отменена.",
            reply_markup=InlineKeyboardMarkup([[
                InlineKeyboardButton("← Главное меню", callback_data="back_main")
            ]]),
        )


async def cmd_help(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "📋 *Команды RemClub:*\n\n"
        "/start — Главное меню\n"
        "/status — Статус подписки\n"
        "/help — Справка\n\n"
        "По вопросам пишите администратору.",
        parse_mode="Markdown",
    )


# ── Scheduler Jobs ─────────────────────────────────────────────────────────────
async def job_send_reminders(app: Application):
    """Send renewal reminders to users expiring in 3 and 1 day."""
    data = await api_get_reminders()
    bot = app.bot

    for item in data.get("remind_3_days", []):
        tg_id = item["telegram_user_id"]
        end_at = item.get("end_at", "")
        end_str = ""
        if end_at:
            try:
                dt = datetime.fromisoformat(end_at.replace("Z", "+00:00"))
                end_str = dt.strftime("%d.%m.%Y")
            except Exception:
                end_str = end_at
        try:
            await bot.send_message(
                chat_id=int(tg_id),
                text=(
                    f"🔔 *Напоминание RemClub*\n\n"
                    f"Ваша подписка истекает *{end_str}* (через 3 дня).\n\n"
                    f"Продлите доступ, чтобы не пропустить новые предложения!"
                ),
                parse_mode="Markdown",
                reply_markup=kb_renew(),
            )
            await api_mark_reminder(tg_id, 3)
            logger.info(f"Sent 3-day reminder to {tg_id}")
        except Exception as e:
            logger.error(f"Failed to send reminder to {tg_id}: {e}")

    for item in data.get("remind_1_day", []):
        tg_id = item["telegram_user_id"]
        end_at = item.get("end_at", "")
        end_str = ""
        if end_at:
            try:
                dt = datetime.fromisoformat(end_at.replace("Z", "+00:00"))
                end_str = dt.strftime("%d.%m.%Y")
            except Exception:
                end_str = end_at
        try:
            await bot.send_message(
                chat_id=int(tg_id),
                text=(
                    f"⚠️ *Последнее напоминание RemClub*\n\n"
                    f"Ваша подписка истекает *завра ({end_str})*.\n\n"
                    f"Продлите сейчас, чтобы сохранить доступ к закрытому каналу!"
                ),
                parse_mode="Markdown",
                reply_markup=kb_renew(),
            )
            await api_mark_reminder(tg_id, 1)
            logger.info(f"Sent 1-day reminder to {tg_id}")
        except Exception as e:
            logger.error(f"Failed to send 1-day reminder to {tg_id}: {e}")


async def job_check_expired(app: Application):
    """Notify users whose subscription has just expired."""
    expired = await api_check_expired()
    bot = app.bot
    for tg_id in expired:
        try:
            await bot.send_message(
                chat_id=int(tg_id),
                text=(
                    "⏰ *Ваша подписка RemClub истекла*\n\n"
                    "Доступ к закрытому каналу приостановлен.\n\n"
                    "За этот месяц в канале появилось много новых предложений — не пропустите!\n\n"
                    "Продлите подписку за 500 ₽/мес:"
                ),
                parse_mode="Markdown",
                reply_markup=kb_renew(),
            )
            logger.info(f"Sent expiry notice to {tg_id}")
        except Exception as e:
            logger.error(f"Failed to send expiry notice to {tg_id}: {e}")


# ── Main ──────────────────────────────────────────────────────────────────────
def main():
    if not BOT_TOKEN:
        logger.error("BOT_TOKEN is not set! Set it via environment variable.")
        return

    app = Application.builder().token(BOT_TOKEN).build()

    # Commands
    app.add_handler(CommandHandler("start", cmd_start))
    app.add_handler(CommandHandler("status", cmd_status))
    app.add_handler(CommandHandler("help", cmd_help))
    app.add_handler(CallbackQueryHandler(callback_handler))

    # Scheduler
    scheduler = AsyncIOScheduler()
    scheduler.add_job(
        job_send_reminders, "interval", hours=6,
        args=[app], id="reminders",
    )
    scheduler.add_job(
        job_check_expired, "interval", hours=12,
        args=[app], id="expired_check",
    )
    scheduler.start()

    logger.info("RemClub Bot started. Polling...")
    app.run_polling(allowed_updates=Update.ALL_TYPES)


if __name__ == "__main__":
    main()
