import json
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

import aiosqlite

from .config import get_settings


def _db_path() -> str:
    settings = get_settings()
    p = Path(settings.db_path)
    if not p.is_absolute():
        p = Path(__file__).resolve().parent.parent / p
    return str(p)


async def init_db() -> None:
    async with aiosqlite.connect(_db_path()) as db:
        await db.executescript(
            """
            CREATE TABLE IF NOT EXISTS users (
                telegram_id INTEGER PRIMARY KEY,
                username TEXT DEFAULT '',
                first_name TEXT DEFAULT 'Foydalanuvchi',
                photo_url TEXT DEFAULT '',
                lang TEXT DEFAULT 'uz',
                balance_uzs INTEGER DEFAULT 0,
                coins INTEGER DEFAULT 150,
                total_spent INTEGER DEFAULT 0,
                orders_count INTEGER DEFAULT 0,
                referral_by INTEGER DEFAULT NULL,
                referral_count INTEGER DEFAULT 0,
                referral_earnings INTEGER DEFAULT 0,
                last_daily_pack_at INTEGER DEFAULT 0,
                created_at INTEGER NOT NULL
            );

            CREATE TABLE IF NOT EXISTS products (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                category TEXT NOT NULL,
                slug TEXT UNIQUE NOT NULL,
                title_uz TEXT NOT NULL,
                title_ru TEXT NOT NULL,
                subtitle_uz TEXT DEFAULT '',
                subtitle_ru TEXT DEFAULT '',
                icon TEXT NOT NULL,
                badge_uz TEXT DEFAULT '',
                badge_ru TEXT DEFAULT '',
                discount_pct INTEGER DEFAULT 0,
                old_price_uzs INTEGER NOT NULL,
                price_uzs INTEGER NOT NULL,
                stars_amount INTEGER DEFAULT 0,
                gift_id TEXT DEFAULT '',
                months INTEGER DEFAULT 0,
                is_active INTEGER DEFAULT 1,
                sort_order INTEGER DEFAULT 0
            );

            CREATE TABLE IF NOT EXISTS packs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                slug TEXT UNIQUE NOT NULL,
                tier TEXT NOT NULL,
                title_uz TEXT NOT NULL,
                title_ru TEXT NOT NULL,
                desc_uz TEXT DEFAULT '',
                desc_ru TEXT DEFAULT '',
                icon TEXT NOT NULL,
                accent TEXT DEFAULT '#F5B82E',
                price_uzs INTEGER DEFAULT 0,
                price_coins INTEGER DEFAULT 0,
                rewards_json TEXT NOT NULL,
                sort_order INTEGER DEFAULT 0
            );

            CREATE TABLE IF NOT EXISTS orders (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                daily_number INTEGER NOT NULL,
                order_date TEXT NOT NULL,
                user_id INTEGER NOT NULL,
                product_id INTEGER NOT NULL,
                product_title_uz TEXT NOT NULL,
                product_title_ru TEXT NOT NULL,
                product_icon TEXT NOT NULL,
                category TEXT NOT NULL,
                recipient_username TEXT NOT NULL,
                is_self INTEGER DEFAULT 0,
                gift_message TEXT DEFAULT '',
                amount_uzs INTEGER NOT NULL,
                status TEXT DEFAULT 'processing',
                delivery_seconds INTEGER DEFAULT 1,
                provider_tx_id TEXT DEFAULT '',
                created_at INTEGER NOT NULL,
                completed_at INTEGER DEFAULT 0
            );

            CREATE TABLE IF NOT EXISTS topups (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                amount_uzs INTEGER NOT NULL,
                receipt_path TEXT DEFAULT '',
                receipt_file_id TEXT DEFAULT '',
                status TEXT DEFAULT 'pending',
                admin_note TEXT DEFAULT '',
                created_at INTEGER NOT NULL,
                reviewed_at INTEGER DEFAULT 0
            );

            CREATE TABLE IF NOT EXISTS tasks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                slug TEXT UNIQUE NOT NULL,
                title_uz TEXT NOT NULL,
                title_ru TEXT NOT NULL,
                desc_uz TEXT DEFAULT '',
                desc_ru TEXT DEFAULT '',
                reward_uzs INTEGER DEFAULT 0,
                reward_coins INTEGER DEFAULT 100,
                channel_username TEXT DEFAULT '',
                url TEXT DEFAULT '',
                icon TEXT DEFAULT '📢',
                is_active INTEGER DEFAULT 1
            );

            CREATE TABLE IF NOT EXISTS user_tasks (
                user_id INTEGER NOT NULL,
                task_id INTEGER NOT NULL,
                completed_at INTEGER NOT NULL,
                PRIMARY KEY (user_id, task_id)
            );

            CREATE TABLE IF NOT EXISTS pack_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                pack_slug TEXT NOT NULL,
                reward_type TEXT NOT NULL,
                reward_value INTEGER NOT NULL,
                reward_label_uz TEXT NOT NULL,
                reward_label_ru TEXT NOT NULL,
                reward_icon TEXT NOT NULL,
                created_at INTEGER NOT NULL
            );
            """
        )
        await db.commit()
    await seed_defaults()


async def seed_defaults() -> None:
    products = [
        # Telegram Gifts (matches video aesthetic!)
        ("gifts", "gift_santa_bear", "Qorbobo ayiqcha", "Мишка Санта", "Bayramona sovg'a", "Праздничный подарок", "🧸", "Bayramona", "Праздничный", 16, 12600, 10500, 50, "5170233102089322756", 0, 1),
        ("gifts", "gift_cake", "Tort", "Торт", "Telegram Gift · 50 Stars", "Telegram Gift · 50 Stars", "🎂", "", "", 14, 12600, 10500, 50, "5170145012310081615", 0, 2),
        ("gifts", "gift_bouquet", "Guldasta", "Букет", "Telegram Gift · 50 Stars", "Telegram Gift · 50 Stars", "💐", "", "", 14, 12600, 10500, 50, "5170314324215857265", 0, 3),
        ("gifts", "gift_rocket", "Raketa", "Ракета", "Telegram Gift · 50 Stars", "Telegram Gift · 50 Stars", "🚀", "", "", 14, 12600, 10500, 50, "5170564780938756245", 0, 4),
        ("gifts", "gift_champagne", "Shampan", "Шампанское", "Telegram Gift · 50 Stars", "Telegram Gift · 50 Stars", "🍾", "", "", 14, 12600, 10500, 50, "6028601630662853006", 0, 5),
        ("gifts", "gift_trophy", "Kubok", "Кубок", "Telegram Gift · 100 Stars", "Telegram Gift · 100 Stars", "🏆", "Top", "Хит", 17, 25200, 21000, 100, "5168043875654172773", 0, 6),
        ("gifts", "gift_ring", "Uzuk", "Кольцо", "Telegram Gift · 100 Stars", "Telegram Gift · 100 Stars", "💍", "", "", 17, 25200, 21000, 100, "5170690322832818290", 0, 7),
        ("gifts", "gift_diamond", "Olmos", "Бриллиант", "VIP Telegram Gift · 100 Stars", "VIP Telegram Gift · 100 Stars", "💎", "VIP", "VIP", 17, 25200, 21000, 100, "5170521118301225164", 0, 8),
        # Telegram Stars
        ("stars", "stars_50", "50 Stars", "50 Stars", "Tezkor yetkazish", "Мгновенная доставка", "⭐", "Ommabop", "Популярный", 14, 12200, 10500, 50, "", 0, 10),
        ("stars", "stars_100", "100 Stars", "100 Stars", "Tezkor yetkazish", "Мгновенная доставка", "⭐", "", "", 15, 24700, 21000, 100, "", 0, 11),
        ("stars", "stars_250", "250 Stars", "250 Stars", "Foydali paket", "Выгодный пакет", "🌟", "Foydali", "Выгодно", 16, 62500, 52500, 250, "", 0, 12),
        ("stars", "stars_500", "500 Stars", "500 Stars", "Katta paket", "Большой пакет", "🌟", "", "", 17, 126500, 105000, 500, "", 0, 13),
        ("stars", "stars_1000", "1 000 Stars", "1 000 Stars", "Maksimal foyda", "Максимум выгоды", "💫", "Top", "Хит", 18, 256000, 210000, 1000, "", 0, 14),
        ("stars", "stars_2500", "2 500 Stars", "2 500 Stars", "VIP paket", "VIP пакет", "👑", "VIP", "VIP", 19, 648000, 525000, 2500, "", 0, 15),
        # Telegram Premium
        ("premium", "premium_3m", "Premium 3 oy", "Premium 3 мес", "Rasmiy Telegram Premium", "Официальный Telegram Premium", "💎", "Ommabop", "Популярный", 15, 195000, 165000, 0, "", 3, 20),
        ("premium", "premium_6m", "Premium 6 oy", "Premium 6 мес", "Yarim yillik obuna", "Подписка на полгода", "💎", "Foydali", "Выгодно", 16, 265000, 222000, 0, "", 6, 21),
        ("premium", "premium_12m", "Premium 12 oy", "Premium 12 мес", "Eng arzon yillik narx", "Лучшая годовая цена", "👑", "Eng foydali", "Лучшая цена", 18, 475000, 389000, 0, "", 12, 22),
    ]

    packs = [
        (
            "daily_free",
            "daily",
            "Kunlik bepul pak",
            "Ежедневный бесплатный пак",
            "Har 24 soatda bepul oching va tanga, so'm yoki Stars yutib oling!",
            "Открывайте бесплатно каждые 24 часа и выигрывайте монеты, сумы или Stars!",
            "🎁",
            "#F5B82E",
            0,
            0,
            json.dumps([
                {"type": "coins", "value": 50, "weight": 35, "label_uz": "50 Tanga", "label_ru": "50 Монет", "icon": "🪙"},
                {"type": "coins", "value": 120, "weight": 25, "label_uz": "120 Tanga", "label_ru": "120 Монет", "icon": "🪙"},
                {"type": "uzs", "value": 1500, "weight": 20, "label_uz": "1 500 so'm", "label_ru": "1 500 сум", "icon": "💵"},
                {"type": "uzs", "value": 3000, "weight": 12, "label_uz": "3 000 so'm", "label_ru": "3 000 сум", "icon": "💸"},
                {"type": "uzs", "value": 5000, "weight": 6, "label_uz": "5 000 so'm (Bonus)", "label_ru": "5 000 сум (Бонус)", "icon": "⭐"},
                {"type": "uzs", "value": 10500, "weight": 2, "label_uz": "50 Stars ekv. (10 500 so'm)", "label_ru": "Экв. 50 Stars (10 500 сум)", "icon": "👑"},
            ]),
            1,
        ),
        (
            "pack_common",
            "common",
            "Oddiy Pak",
            "Обычный Пак",
            "Tanga yoki balans yutish uchun boshlang'ich keys",
            "Стартовый кейс с монетами и балансом",
            "📦",
            "#60A5FA",
            5000,
            250,
            json.dumps([
                {"type": "coins", "value": 150, "weight": 35, "label_uz": "150 Tanga", "label_ru": "150 Монет", "icon": "🪙"},
                {"type": "uzs", "value": 3500, "weight": 30, "label_uz": "3 500 so'm", "label_ru": "3 500 сум", "icon": "💵"},
                {"type": "uzs", "value": 6500, "weight": 20, "label_uz": "6 500 so'm", "label_ru": "6 500 сум", "icon": "💸"},
                {"type": "uzs", "value": 10500, "weight": 12, "label_uz": "10 500 so'm (50 Stars)", "label_ru": "10 500 сум (50 Stars)", "icon": "⭐"},
                {"type": "uzs", "value": 21000, "weight": 3, "label_uz": "21 000 so'm (100 Stars)", "label_ru": "21 000 сум (100 Stars)", "icon": "🏆"},
            ]),
            2,
        ),
        (
            "pack_gold",
            "gold",
            "Oltin Pak",
            "Золотой Пак",
            "Katta Stars va Gift mukofotlari bilan",
            "Крупные награды в Stars и подарках",
            "✨",
            "#F5B82E",
            15000,
            750,
            json.dumps([
                {"type": "uzs", "value": 10500, "weight": 35, "label_uz": "10 500 so'm (50 Stars)", "label_ru": "10 500 сум (50 Stars)", "icon": "⭐"},
                {"type": "uzs", "value": 16000, "weight": 28, "label_uz": "16 000 so'm", "label_ru": "16 000 сум", "icon": "💸"},
                {"type": "uzs", "value": 21000, "weight": 22, "label_uz": "21 000 so'm (100 Stars)", "label_ru": "21 000 сум (100 Stars)", "icon": "🧸"},
                {"type": "uzs", "value": 52500, "weight": 12, "label_uz": "52 500 so'm (250 Stars)", "label_ru": "52 500 сум (250 Stars)", "icon": "🌟"},
                {"type": "uzs", "value": 105000, "weight": 3, "label_uz": "105 000 so'm (500 Stars)", "label_ru": "105 000 сум (500 Stars)", "icon": "💎"},
            ]),
            3,
        ),
        (
            "pack_vip",
            "vip",
            "VIP Royal Pak",
            "VIP Royal Пак",
            "Telegram Premium va 1000 Stars yutish imkoniyati!",
            "Шанс выиграть Telegram Premium и 1000 Stars!",
            "👑",
            "#C084FC",
            45000,
            2200,
            json.dumps([
                {"type": "uzs", "value": 25000, "weight": 32, "label_uz": "25 000 so'm", "label_ru": "25 000 сум", "icon": "💸"},
                {"type": "uzs", "value": 52500, "weight": 32, "label_uz": "52 500 so'm (250 Stars)", "label_ru": "52 500 сум (250 Stars)", "icon": "🌟"},
                {"type": "uzs", "value": 105000, "weight": 22, "label_uz": "105 000 so'm (500 Stars)", "label_ru": "105 000 сум (500 Stars)", "icon": "💫"},
                {"type": "uzs", "value": 165000, "weight": 10, "label_uz": "165 000 so'm (Premium 3 oy)", "label_ru": "165 000 сум (Premium 3 мес)", "icon": "💎"},
                {"type": "uzs", "value": 210000, "weight": 4, "label_uz": "210 000 so'm (1000 Stars)", "label_ru": "210 000 сум (1000 Stars)", "icon": "👑"},
            ]),
            4,
        ),
    ]

    tasks = [
        ("sub_main_channel", "AbuStars kanaliga obuna bo'ling", "Подпишитесь на канал AbuStars", "Yangi aksiyalar va xaridlar kanali", "Канал акций и покупок", 1000, 100, "", "https://t.me/abustars_uz", "📢"),
        ("sub_reviews", "Mijozlar fikri kanaliga qo'shiling", "Вступите в канал отзывов", "Haqiqiy mijozlar izohlari", "Реальные отзывы клиентов", 500, 80, "", "https://t.me/abustars_fikrlar", "💬"),
        ("invite_friend", "1 ta do'stingizni taklif qiling", "Пригласите 1 друга", "Har bir do'st uchun bonus + 5% keshbek", "Бонус за друга + 5% кешбэк", 2000, 150, "", "", "🤝"),
    ]

    async with aiosqlite.connect(_db_path()) as db:
        for p in products:
            await db.execute(
                """
                INSERT OR IGNORE INTO products
                (category, slug, title_uz, title_ru, subtitle_uz, subtitle_ru, icon,
                 badge_uz, badge_ru, discount_pct, old_price_uzs, price_uzs, stars_amount,
                 gift_id, months, sort_order)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                p,
            )
        for pk in packs:
            await db.execute(
                """
                INSERT OR IGNORE INTO packs
                (slug, tier, title_uz, title_ru, desc_uz, desc_ru, icon, accent,
                 price_uzs, price_coins, rewards_json, sort_order)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                pk,
            )
        for t in tasks:
            await db.execute(
                """
                INSERT OR IGNORE INTO tasks
                (slug, title_uz, title_ru, desc_uz, desc_ru, reward_uzs, reward_coins,
                 channel_username, url, icon)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                t,
            )
        await db.commit()


async def get_or_create_user(
    telegram_id: int,
    username: str = "",
    first_name: str = "Foydalanuvchi",
    photo_url: str = "",
    referral_by: Optional[int] = None,
) -> Dict[str, Any]:
    now = int(time.time())
    async with aiosqlite.connect(_db_path()) as db:
        db.row_factory = aiosqlite.Row
        cur = await db.execute("SELECT * FROM users WHERE telegram_id = ?", (telegram_id,))
        row = await cur.fetchone()
        if row:
            if username or first_name or photo_url:
                await db.execute(
                    """
                    UPDATE users
                    SET username = CASE WHEN ? != '' THEN ? ELSE username END,
                        first_name = CASE WHEN ? != '' THEN ? ELSE first_name END,
                        photo_url = CASE WHEN ? != '' THEN ? ELSE photo_url END
                    WHERE telegram_id = ?
                    """,
                    (username, username, first_name, first_name, photo_url, photo_url, telegram_id),
                )
                await db.commit()
                cur = await db.execute("SELECT * FROM users WHERE telegram_id = ?", (telegram_id,))
                row = await cur.fetchone()
            return dict(row)

        # New user — give starter bonus in dev mode for easy testing
        settings = get_settings()
        starter_balance = 50000 if settings.dev_mode else 0
        valid_ref = referral_by if (referral_by and referral_by != telegram_id) else None

        await db.execute(
            """
            INSERT INTO users
            (telegram_id, username, first_name, photo_url, balance_uzs, coins, referral_by, created_at)
            VALUES (?, ?, ?, ?, ?, 150, ?, ?)
            """,
            (telegram_id, username, first_name, photo_url, starter_balance, valid_ref, now),
        )
        if valid_ref:
            await db.execute(
                """
                UPDATE users
                SET referral_count = referral_count + 1,
                    balance_uzs = balance_uzs + 1500,
                    coins = coins + 100,
                    referral_earnings = referral_earnings + 1500
                WHERE telegram_id = ?
                """,
                (valid_ref,),
            )
        await db.commit()
        cur = await db.execute("SELECT * FROM users WHERE telegram_id = ?", (telegram_id,))
        row = await cur.fetchone()
        return dict(row)


async def get_user(telegram_id: int) -> Optional[Dict[str, Any]]:
    async with aiosqlite.connect(_db_path()) as db:
        db.row_factory = aiosqlite.Row
        cur = await db.execute("SELECT * FROM users WHERE telegram_id = ?", (telegram_id,))
        row = await cur.fetchone()
        return dict(row) if row else None


async def update_user_lang(telegram_id: int, lang: str) -> None:
    lang = "ru" if lang == "ru" else "uz"
    async with aiosqlite.connect(_db_path()) as db:
        await db.execute("UPDATE users SET lang = ? WHERE telegram_id = ?", (lang, telegram_id))
        await db.commit()


async def list_products(category: Optional[str] = None) -> List[Dict[str, Any]]:
    async with aiosqlite.connect(_db_path()) as db:
        db.row_factory = aiosqlite.Row
        if category:
            cur = await db.execute(
                "SELECT * FROM products WHERE is_active = 1 AND category = ? ORDER BY sort_order ASC",
                (category,),
            )
        else:
            cur = await db.execute(
                "SELECT * FROM products WHERE is_active = 1 ORDER BY sort_order ASC"
            )
        rows = await cur.fetchall()
        return [dict(r) for r in rows]


async def get_product(product_id: int) -> Optional[Dict[str, Any]]:
    async with aiosqlite.connect(_db_path()) as db:
        db.row_factory = aiosqlite.Row
        cur = await db.execute("SELECT * FROM products WHERE id = ? AND is_active = 1", (product_id,))
        row = await cur.fetchone()
        return dict(row) if row else None


async def next_daily_order_number() -> tuple[int, str]:
    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    async with aiosqlite.connect(_db_path()) as db:
        cur = await db.execute("SELECT COUNT(*) FROM orders WHERE order_date = ?", (today,))
        (count,) = await cur.fetchone()
        return count + 1, today


async def create_order_record(
    user_id: int,
    product: Dict[str, Any],
    recipient_username: str,
    is_self: bool,
    gift_message: str,
) -> Dict[str, Any]:
    daily_num, today = await next_daily_order_number()
    now = int(time.time())
    async with aiosqlite.connect(_db_path()) as db:
        db.row_factory = aiosqlite.Row
        # Deduct balance atomically
        cur = await db.execute(
            "SELECT balance_uzs, referral_by FROM users WHERE telegram_id = ?",
            (user_id,),
        )
        user_row = await cur.fetchone()
        if not user_row or user_row["balance_uzs"] < product["price_uzs"]:
            raise ValueError("INSUFFICIENT_BALANCE")

        await db.execute(
            """
            UPDATE users
            SET balance_uzs = balance_uzs - ?,
                total_spent = total_spent + ?,
                orders_count = orders_count + 1
            WHERE telegram_id = ?
            """,
            (product["price_uzs"], product["price_uzs"], user_id),
        )

        # Referral 5% cashback
        if user_row["referral_by"]:
            cashback = max(100, int(product["price_uzs"] * 0.05))
            await db.execute(
                """
                UPDATE users
                SET balance_uzs = balance_uzs + ?,
                    referral_earnings = referral_earnings + ?
                WHERE telegram_id = ?
                """,
                (cashback, cashback, user_row["referral_by"]),
            )

        cur = await db.execute(
            """
            INSERT INTO orders
            (daily_number, order_date, user_id, product_id, product_title_uz, product_title_ru,
             product_icon, category, recipient_username, is_self, gift_message, amount_uzs,
             status, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'processing', ?)
            """,
            (
                daily_num,
                today,
                user_id,
                product["id"],
                product["title_uz"],
                product["title_ru"],
                product["icon"],
                product["category"],
                recipient_username,
                1 if is_self else 0,
                gift_message,
                product["price_uzs"],
                now,
            ),
        )
        order_id = cur.lastrowid
        await db.commit()
        cur = await db.execute("SELECT * FROM orders WHERE id = ?", (order_id,))
        return dict(await cur.fetchone())


async def mark_order_completed(order_id: int, delivery_seconds: int, provider_tx_id: str) -> Dict[str, Any]:
    now = int(time.time())
    async with aiosqlite.connect(_db_path()) as db:
        db.row_factory = aiosqlite.Row
        await db.execute(
            """
            UPDATE orders
            SET status = 'completed',
                delivery_seconds = ?,
                provider_tx_id = ?,
                completed_at = ?
            WHERE id = ?
            """,
            (max(1, delivery_seconds), provider_tx_id, now, order_id),
        )
        await db.commit()
        cur = await db.execute("SELECT * FROM orders WHERE id = ?", (order_id,))
        return dict(await cur.fetchone())


async def mark_order_failed_and_refund(order_id: int) -> None:
    async with aiosqlite.connect(_db_path()) as db:
        db.row_factory = aiosqlite.Row
        cur = await db.execute("SELECT user_id, amount_uzs, status FROM orders WHERE id = ?", (order_id,))
        order = await cur.fetchone()
        if not order or order["status"] == "failed":
            return
        await db.execute("UPDATE orders SET status = 'failed' WHERE id = ?", (order_id,))
        await db.execute(
            "UPDATE users SET balance_uzs = balance_uzs + ? WHERE telegram_id = ?",
            (order["amount_uzs"], order["user_id"]),
        )
        await db.commit()


async def get_order(order_id: int) -> Optional[Dict[str, Any]]:
    async with aiosqlite.connect(_db_path()) as db:
        db.row_factory = aiosqlite.Row
        cur = await db.execute("SELECT * FROM orders WHERE id = ?", (order_id,))
        row = await cur.fetchone()
        return dict(row) if row else None


async def list_user_orders(user_id: int, limit: int = 30) -> List[Dict[str, Any]]:
    async with aiosqlite.connect(_db_path()) as db:
        db.row_factory = aiosqlite.Row
        cur = await db.execute(
            "SELECT * FROM orders WHERE user_id = ? ORDER BY id DESC LIMIT ?",
            (user_id, limit),
        )
        return [dict(r) for r in await cur.fetchall()]


async def list_packs() -> List[Dict[str, Any]]:
    async with aiosqlite.connect(_db_path()) as db:
        db.row_factory = aiosqlite.Row
        cur = await db.execute("SELECT * FROM packs ORDER BY sort_order ASC")
        rows = await cur.fetchall()
        result = []
        for r in rows:
            item = dict(r)
            item["rewards"] = json.loads(item.pop("rewards_json"))
            result.append(item)
        return result


async def get_pack_by_slug(slug: str) -> Optional[Dict[str, Any]]:
    async with aiosqlite.connect(_db_path()) as db:
        db.row_factory = aiosqlite.Row
        cur = await db.execute("SELECT * FROM packs WHERE slug = ?", (slug,))
        row = await cur.fetchone()
        if not row:
            return None
        item = dict(row)
        item["rewards"] = json.loads(item.pop("rewards_json"))
        return item


async def apply_pack_open(
    user_id: int,
    pack: Dict[str, Any],
    pay_with: str,
    reward: Dict[str, Any],
) -> Dict[str, Any]:
    now = int(time.time())
    async with aiosqlite.connect(_db_path()) as db:
        db.row_factory = aiosqlite.Row
        cur = await db.execute("SELECT * FROM users WHERE telegram_id = ?", (user_id,))
        user = await cur.fetchone()
        if not user:
            raise ValueError("USER_NOT_FOUND")

        if pack["tier"] == "daily":
            if now - user["last_daily_pack_at"] < 86400:
                remaining = 86400 - (now - user["last_daily_pack_at"])
                raise ValueError(f"COOLDOWN:{remaining}")
            await db.execute(
                "UPDATE users SET last_daily_pack_at = ? WHERE telegram_id = ?",
                (now, user_id),
            )
        else:
            if pay_with == "coins":
                if user["coins"] < pack["price_coins"]:
                    raise ValueError("INSUFFICIENT_COINS")
                await db.execute(
                    "UPDATE users SET coins = coins - ? WHERE telegram_id = ?",
                    (pack["price_coins"], user_id),
                )
            else:
                if user["balance_uzs"] < pack["price_uzs"]:
                    raise ValueError("INSUFFICIENT_BALANCE")
                await db.execute(
                    "UPDATE users SET balance_uzs = balance_uzs - ? WHERE telegram_id = ?",
                    (pack["price_uzs"], user_id),
                )

        if reward["type"] == "coins":
            await db.execute(
                "UPDATE users SET coins = coins + ? WHERE telegram_id = ?",
                (reward["value"], user_id),
            )
        elif reward["type"] == "uzs":
            await db.execute(
                "UPDATE users SET balance_uzs = balance_uzs + ? WHERE telegram_id = ?",
                (reward["value"], user_id),
            )

        await db.execute(
            """
            INSERT INTO pack_history
            (user_id, pack_slug, reward_type, reward_value, reward_label_uz, reward_label_ru, reward_icon, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                user_id,
                pack["slug"],
                reward["type"],
                reward["value"],
                reward["label_uz"],
                reward["label_ru"],
                reward["icon"],
                now,
            ),
        )
        await db.commit()
        cur = await db.execute("SELECT * FROM users WHERE telegram_id = ?", (user_id,))
        return dict(await cur.fetchone())


async def update_user_coins_and_balance(
    user_id: int,
    delta_coins: int = 0,
    delta_uzs: int = 0,
) -> Dict[str, Any]:
    async with aiosqlite.connect(_db_path()) as db:
        db.row_factory = aiosqlite.Row
        cur = await db.execute("SELECT coins, balance_uzs FROM users WHERE telegram_id = ?", (user_id,))
        row = await cur.fetchone()
        if not row:
            raise ValueError("USER_NOT_FOUND")
        if row["coins"] + delta_coins < 0:
            raise ValueError("INSUFFICIENT_COINS")
        if row["balance_uzs"] + delta_uzs < 0:
            raise ValueError("INSUFFICIENT_BALANCE")
        await db.execute(
            "UPDATE users SET coins = coins + ?, balance_uzs = balance_uzs + ? WHERE telegram_id = ?",
            (delta_coins, delta_uzs, user_id),
        )
        await db.commit()
        cur = await db.execute("SELECT * FROM users WHERE telegram_id = ?", (user_id,))
        return dict(await cur.fetchone())


async def list_tasks_for_user(user_id: int) -> List[Dict[str, Any]]:
    async with aiosqlite.connect(_db_path()) as db:
        db.row_factory = aiosqlite.Row
        cur = await db.execute(
            """
            SELECT t.*, CASE WHEN ut.user_id IS NOT NULL THEN 1 ELSE 0 END AS completed
            FROM tasks t
            LEFT JOIN user_tasks ut ON ut.task_id = t.id AND ut.user_id = ?
            WHERE t.is_active = 1
            ORDER BY t.id ASC
            """,
            (user_id,),
        )
        return [dict(r) for r in await cur.fetchall()]


async def claim_task(user_id: int, task_id: int) -> Dict[str, Any]:
    now = int(time.time())
    async with aiosqlite.connect(_db_path()) as db:
        db.row_factory = aiosqlite.Row
        cur = await db.execute("SELECT * FROM tasks WHERE id = ? AND is_active = 1", (task_id,))
        task = await cur.fetchone()
        if not task:
            raise ValueError("TASK_NOT_FOUND")

        cur = await db.execute(
            "SELECT 1 FROM user_tasks WHERE user_id = ? AND task_id = ?",
            (user_id, task_id),
        )
        if await cur.fetchone():
            raise ValueError("ALREADY_CLAIMED")

        await db.execute(
            "INSERT INTO user_tasks (user_id, task_id, completed_at) VALUES (?, ?, ?)",
            (user_id, task_id, now),
        )
        await db.execute(
            "UPDATE users SET balance_uzs = balance_uzs + ?, coins = coins + ? WHERE telegram_id = ?",
            (task["reward_uzs"], task["reward_coins"], user_id),
        )
        await db.commit()
        cur = await db.execute("SELECT * FROM users WHERE telegram_id = ?", (user_id,))
        return dict(await cur.fetchone())


async def create_topup(
    user_id: int,
    amount_uzs: int,
    receipt_path: str = "",
    receipt_file_id: str = "",
) -> Dict[str, Any]:
    now = int(time.time())
    async with aiosqlite.connect(_db_path()) as db:
        db.row_factory = aiosqlite.Row
        cur = await db.execute(
            """
            INSERT INTO topups (user_id, amount_uzs, receipt_path, receipt_file_id, status, created_at)
            VALUES (?, ?, ?, ?, 'pending', ?)
            """,
            (user_id, amount_uzs, receipt_path, receipt_file_id, now),
        )
        topup_id = cur.lastrowid
        await db.commit()
        cur = await db.execute("SELECT * FROM topups WHERE id = ?", (topup_id,))
        return dict(await cur.fetchone())


async def review_topup(topup_id: int, approve: bool) -> Optional[Dict[str, Any]]:
    now = int(time.time())
    async with aiosqlite.connect(_db_path()) as db:
        db.row_factory = aiosqlite.Row
        cur = await db.execute("SELECT * FROM topups WHERE id = ?", (topup_id,))
        topup = await cur.fetchone()
        if not topup or topup["status"] != "pending":
            return None

        new_status = "approved" if approve else "rejected"
        await db.execute(
            "UPDATE topups SET status = ?, reviewed_at = ? WHERE id = ?",
            (new_status, now, topup_id),
        )
        if approve:
            await db.execute(
                "UPDATE users SET balance_uzs = balance_uzs + ? WHERE telegram_id = ?",
                (topup["amount_uzs"], topup["user_id"]),
            )
        await db.commit()
        cur = await db.execute("SELECT * FROM topups WHERE id = ?", (topup_id,))
        return dict(await cur.fetchone())


async def get_leaderboard(limit: int = 20) -> List[Dict[str, Any]]:
    async with aiosqlite.connect(_db_path()) as db:
        db.row_factory = aiosqlite.Row
        cur = await db.execute(
            """
            SELECT telegram_id, username, first_name, total_spent, orders_count, coins
            FROM users
            ORDER BY total_spent DESC, coins DESC
            LIMIT ?
            """,
            (limit,),
        )
        return [dict(r) for r in await cur.fetchall()]


async def get_admin_stats() -> Dict[str, Any]:
    async with aiosqlite.connect(_db_path()) as db:
        (users_cnt,) = await (await db.execute("SELECT COUNT(*) FROM users")).fetchone()
        (orders_cnt,) = await (await db.execute("SELECT COUNT(*) FROM orders WHERE status = 'completed'")).fetchone()
        (revenue,) = await (await db.execute("SELECT COALESCE(SUM(amount_uzs), 0) FROM orders WHERE status = 'completed'")).fetchone()
        (pending_topups,) = await (await db.execute("SELECT COUNT(*) FROM topups WHERE status = 'pending'")).fetchone()
        return {
            "users": users_cnt,
            "orders": orders_cnt,
            "revenue_uzs": revenue,
            "pending_topups": pending_topups,
        }
