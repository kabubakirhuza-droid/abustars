import logging
from typing import Optional

from aiogram import Bot, Dispatcher, F, Router
from aiogram.filters import Command, CommandObject, CommandStart
from aiogram.types import (
    CallbackQuery,
    FSInputFile,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    Message,
    WebAppInfo,
)

from . import database as db
from .channel_poster import format_uzs
from .config import get_settings

logger = logging.getLogger("abustars.bot")

router = Router()
bot_instance: Optional[Bot] = None


def get_bot() -> Optional[Bot]:
    return bot_instance


def _open_shop_markup(lang: str) -> InlineKeyboardMarkup:
    settings = get_settings()
    btn_text = "🛍 Открыть магазин" if lang == "ru" else "🛍 Do'konni ochish"
    if settings.webapp_url.startswith("https://"):
        btn = InlineKeyboardButton(text=btn_text, web_app=WebAppInfo(url=settings.webapp_url))
    else:
        btn = InlineKeyboardButton(text=btn_text, url=settings.reviews_url or "https://t.me")
    return InlineKeyboardMarkup(inline_keyboard=[[btn]])


@router.message(CommandStart())
async def cmd_start(message: Message, command: CommandObject) -> None:
    user = message.from_user
    if not user:
        return

    ref_by = None
    if command.args and command.args.startswith("ref_"):
        raw = command.args.replace("ref_", "").strip()
        if raw.isdigit():
            ref_by = int(raw)

    u = await db.get_or_create_user(
        telegram_id=user.id,
        username=user.username or "",
        first_name=user.first_name or "Foydalanuvchi",
        referral_by=ref_by,
    )
    lang = u.get("lang", "uz")

    if lang == "ru":
        text = (
            f"⭐ <b>{user.first_name}, добро пожаловать в AbuStars!</b>\n\n"
            f"Telegram Stars, Gifts и Premium — <b>до 17% дешевле</b>, чем в Telegram.\n\n"
            f"⭐ 50 Stars — <b>10 500 сум</b>\n"
            f"⭐ 100 Stars — <b>21 000 сум</b>\n"
            f"🎁 Ежедневный бесплатный пак, кейсы и игры внутри!\n\n"
            f"💳 Удобно: в сумах, с обычной банковской карты.\n"
            f"⚡ Автоматическая доставка за секунды."
        )
    else:
        text = (
            f"⭐ <b>{user.first_name}, xuddi o'sha Stars, faqat arzonroq — AbuStars!</b>\n\n"
            f"Telegram Stars, Gifts va Premium — <b>17% gacha arzon</b>.\n\n"
            f"⭐ 50 Stars — <b>10 500 so'm</b>\n"
            f"⭐ 100 Stars — <b>21 000 so'm</b>\n"
            f"🎁 Kunlik bepul pak, keyslar va o'yinlar ilova ichida!\n\n"
            f"💳 Qulay: so'mda, oddiy bank kartangizdan.\n"
            f"⚡ Bir necha soniyada avtomatik yetkaziladi."
        )

    await message.answer(text, parse_mode="HTML", reply_markup=_open_shop_markup(lang))


@router.message(Command("admin"))
async def cmd_admin(message: Message) -> None:
    settings = get_settings()
    if not message.from_user or message.from_user.id not in settings.admin_id_list:
        return
    stats = await db.get_admin_stats()
    text = (
        "👑 <b>AbuStars Admin Panel</b>\n\n"
        f"👥 Foydalanuvchilar: <b>{stats['users']}</b>\n"
        f"🛍 Bajarilgan xaridlar: <b>{stats['orders']}</b>\n"
        f"💰 Jami tushum: <b>{format_uzs(stats['revenue_uzs'])} so'm</b>\n"
        f"🧾 Kutilayotgan cheklar: <b>{stats['pending_topups']}</b>\n"
        f"⚙️ Yetkazish rejimi: <code>{settings.delivery_mode}</code>"
    )
    await message.answer(text, parse_mode="HTML")


async def notify_admins_of_topup(
    topup: dict,
    user: dict,
    receipt_path: str = "",
    receipt_file_id: str = "",
) -> None:
    settings = get_settings()
    bot = get_bot()
    if not bot or not settings.admin_id_list:
        return

    caption = (
        f"💳 <b>Yangi balans to'ldirish so'rovi #{topup['id']}</b>\n\n"
        f"👤 Foydalanuvchi: {user.get('first_name')} (@{user.get('username') or 'yoq'})\n"
        f"🆔 ID: <code>{user['telegram_id']}</code>\n"
        f"💰 Summa: <b>{format_uzs(int(topup['amount_uzs']))} so'm</b>\n\n"
        f"Chekni tekshirib tasdiqlang:"
    )
    kb = InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text="✅ Tasdiqlash",
                    callback_data=f"topup:approve:{topup['id']}",
                ),
                InlineKeyboardButton(
                    text="❌ Rad etish",
                    callback_data=f"topup:reject:{topup['id']}",
                ),
            ]
        ]
    )

    for admin_id in settings.admin_id_list:
        try:
            if receipt_file_id:
                await bot.send_photo(admin_id, photo=receipt_file_id, caption=caption, parse_mode="HTML", reply_markup=kb)
            elif receipt_path:
                await bot.send_photo(admin_id, photo=FSInputFile(receipt_path), caption=caption, parse_mode="HTML", reply_markup=kb)
            else:
                await bot.send_message(admin_id, text=caption, parse_mode="HTML", reply_markup=kb)
        except Exception as exc:
            logger.warning("Could not notify admin %s: %s", admin_id, exc)


@router.callback_query(F.data.startswith("topup:"))
async def handle_topup_review(callback: CallbackQuery) -> None:
    settings = get_settings()
    if not callback.from_user or callback.from_user.id not in settings.admin_id_list:
        await callback.answer("Ruxsat yo'q", show_alert=True)
        return

    _, action, raw_id = callback.data.split(":")
    topup_id = int(raw_id)
    approve = action == "approve"
    updated = await db.review_topup(topup_id, approve=approve)
    if not updated:
        await callback.answer("Bu so'rov allaqachon ko'rib chiqilgan.", show_alert=True)
        return

    status_label = "✅ TASDIQLANDI" if approve else "❌ RAD ETILDI"
    try:
        if callback.message and callback.message.caption:
            await callback.message.edit_caption(
                caption=f"{callback.message.caption}\n\n<b>Holat: {status_label}</b>",
                parse_mode="HTML",
            )
        elif callback.message:
            await callback.message.edit_text(
                text=f"{callback.message.text}\n\n<b>Holat: {status_label}</b>",
                parse_mode="HTML",
            )
    except Exception:
        pass

    bot = get_bot()
    if bot:
        user = await db.get_user(updated["user_id"])
        lang = (user or {}).get("lang", "uz")
        amt = format_uzs(int(updated["amount_uzs"]))
        if approve:
            msg = (
                f"✅ Ваш баланс пополнен на <b>{amt} сум</b>!"
                if lang == "ru"
                else f"✅ Hisobingiz <b>{amt} so'm</b> ga to'ldirildi!"
            )
        else:
            msg = (
                f"❌ Заявка на пополнение <b>{amt} сум</b> отклонена. Свяжитесь с поддержкой."
                if lang == "ru"
                else f"❌ <b>{amt} so'm</b> to'ldirish so'rovingiz rad etildi. Yordam bilan bog'laning."
            )
        try:
            await bot.send_message(updated["user_id"], msg, parse_mode="HTML")
        except Exception:
            pass

    await callback.answer(status_label)


def create_bot_and_dispatcher() -> tuple[Optional[Bot], Optional[Dispatcher]]:
    global bot_instance
    settings = get_settings()
    if not settings.bot_token.strip():
        logger.warning("BOT_TOKEN bo'sh — bot polling o'chirilgan, faqat Mini App API ishlaydi.")
        return None, None
    bot_instance = Bot(token=settings.bot_token.strip())
    dp = Dispatcher()
    dp.include_router(router)
    return bot_instance, dp
