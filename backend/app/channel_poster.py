import logging
from typing import Any, Dict, Optional

from aiogram import Bot
from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup, WebAppInfo

from .config import get_settings

logger = logging.getLogger("abustars.channel")


def format_uzs(amount: int) -> str:
    return f"{amount:,}".replace(",", " ")


def mask_user_id(user_id: int) -> str:
    s = str(user_id)
    if len(s) <= 4:
        return f"{s[:1]}***{s[-1:]}"
    return f"{s[:2]}***{s[-2:]}"


def build_channel_post_text(order: Dict[str, Any]) -> str:
    settings = get_settings()
    daily_num = order["daily_number"]
    icon = order["product_icon"]
    title = order["product_title_uz"]
    amount = format_uzs(int(order["amount_uzs"]))
    seconds = max(1, int(order.get("delivery_seconds") or 1))
    masked_id = mask_user_id(int(order["user_id"]))
    reviews_url = settings.reviews_url or "https://t.me/abustars_fikrlar"

    return (
        f"🛍 <b>Bugungi {daily_num}-xarid</b>\n\n"
        f"{icon} {title}\n"
        f"💰 {amount} so'm\n"
        f"⚡ {seconds} soniyada yetkazildi\n"
        f"🆔 <code>{masked_id}</code>\n\n"
        f"💬 <a href=\"{reviews_url}\">Mijozlar fikri</a>"
    )


async def post_order_to_channel(bot: Optional[Bot], order: Dict[str, Any]) -> bool:
    settings = get_settings()
    if not bot or not settings.channel_id:
        logger.info("Channel post skipped (BOT_TOKEN or CHANNEL_ID not configured)")
        return False

    text = build_channel_post_text(order)
    webapp_url = settings.webapp_url

    if webapp_url.startswith("https://"):
        btn = InlineKeyboardButton(text="🛒 Sotib olish", web_app=WebAppInfo(url=webapp_url))
    else:
        btn = InlineKeyboardButton(text="🛒 Sotib olish", url=settings.reviews_url or "https://t.me")

    keyboard = InlineKeyboardMarkup(inline_keyboard=[[btn]])
    try:
        await bot.send_message(
            chat_id=settings.channel_id,
            text=text,
            parse_mode="HTML",
            reply_markup=keyboard,
            disable_web_page_preview=True,
        )
        return True
    except Exception as exc:
        logger.warning("Failed to post order #%s to channel: %s", order["id"], exc)
        return False
