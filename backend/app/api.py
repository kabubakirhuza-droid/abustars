import asyncio
import hashlib
import hmac
import json
import logging
import random
import time
import urllib.parse
from pathlib import Path
from typing import Any, Dict, List, Optional

from fastapi import Depends, FastAPI, File, Form, Header, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from . import database as db
from .bot import get_bot, notify_admins_of_topup
from .channel_poster import post_order_to_channel
from .config import get_settings
from .delivery import delivery_service

logger = logging.getLogger("abustars.api")

app = FastAPI(title="AbuStars Mini App API", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

UPLOADS_DIR = Path(__file__).resolve().parent.parent / "uploads"
UPLOADS_DIR.mkdir(parents=True, exist_ok=True)


def verify_telegram_init_data(init_data: str, bot_token: str) -> Optional[Dict[str, Any]]:
    if not init_data or not bot_token:
        return None
    try:
        parsed = dict(urllib.parse.parse_qsl(init_data, strict_parsing=True))
        received_hash = parsed.pop("hash", None)
        if not received_hash:
            return None
        data_check_string = "\n".join(f"{k}={v}" for k, v in sorted(parsed.items()))
        secret_key = hmac.new(b"WebAppData", bot_token.encode(), hashlib.sha256).digest()
        calculated_hash = hmac.new(secret_key, data_check_string.encode(), hashlib.sha256).hexdigest()
        if not hmac.compare_digest(calculated_hash, received_hash):
            return None
        user_json = parsed.get("user")
        return json.loads(user_json) if user_json else None
    except Exception:
        return None


async def get_current_user(
    x_telegram_init_data: Optional[str] = Header(default=None),
) -> Dict[str, Any]:
    settings = get_settings()
    tg_user = verify_telegram_init_data(x_telegram_init_data or "", settings.bot_token)

    if tg_user:
        return await db.get_or_create_user(
            telegram_id=int(tg_user["id"]),
            username=tg_user.get("username", ""),
            first_name=tg_user.get("first_name", "Foydalanuvchi"),
            photo_url=tg_user.get("photo_url", ""),
        )

    if settings.dev_mode:
        return await db.get_or_create_user(
            telegram_id=58123444,
            username="aziz_uz",
            first_name="Aziz",
            photo_url="",
        )

    raise HTTPException(status_code=401, detail="Telegram Mini App autentifikatsiyasi talab qilinadi")


class LangPayload(BaseModel):
    lang: str


class CreateOrderPayload(BaseModel):
    product_id: int
    is_self: bool = False
    recipient_username: str = ""
    gift_message: str = ""


class OpenPackPayload(BaseModel):
    pack_slug: str
    pay_with: str = "uzs"  # uzs | coins


class GamePlayPayload(BaseModel):
    game: str  # dice | flip | wheel
    bet_coins: int
    choice: str = ""


class ExchangeCoinsPayload(BaseModel):
    coins: int


@app.get("/api/health")
async def health() -> Dict[str, Any]:
    settings = get_settings()
    return {
        "status": "ok",
        "app": settings.app_name,
        "delivery_mode": settings.delivery_mode,
        "dev_mode": settings.dev_mode,
    }


@app.get("/api/me")
async def api_me(user: Dict[str, Any] = Depends(get_current_user)) -> Dict[str, Any]:
    settings = get_settings()
    now = int(time.time())
    daily_remaining = max(0, 86400 - (now - int(user.get("last_daily_pack_at") or 0)))
    return {
        "user": user,
        "daily_pack_remaining_sec": daily_remaining,
        "payment": {
            "card_number": settings.card_number,
            "card_holder": settings.card_holder,
            "min_topup_uzs": settings.min_topup_uzs,
        },
        "reviews_url": settings.reviews_url,
        "coin_rate_uzs": 20,  # 100 tanga = 2 000 so'm
    }


@app.post("/api/me/lang")
async def api_set_lang(
    payload: LangPayload,
    user: Dict[str, Any] = Depends(get_current_user),
) -> Dict[str, Any]:
    await db.update_user_lang(user["telegram_id"], payload.lang)
    updated = await db.get_user(user["telegram_id"])
    return {"user": updated}


@app.get("/api/products")
async def api_products(category: Optional[str] = None) -> Dict[str, Any]:
    items = await db.list_products(category=category)
    return {"products": items}


@app.get("/api/lookup-user")
async def api_lookup_user(username: str) -> Dict[str, Any]:
    clean = username.strip().lstrip("@")
    if len(clean) < 4 or not all(c.isalnum() or c == "_" for c in clean):
        return {"found": False, "username": clean}

    # Friendly realistic display name derived from username
    pretty = clean.split("_")[0].capitalize()
    return {
        "found": True,
        "username": clean,
        "display_name": pretty,
        "bio": "Telegram foydalanuvchisi",
    }


async def _process_order_delivery(order: Dict[str, Any], product: Dict[str, Any]) -> None:
    bot = get_bot()
    recipient_uid = order["user_id"] if order["is_self"] else None
    result = await delivery_service.deliver(
        product=product,
        recipient_username=order["recipient_username"],
        gift_message=order.get("gift_message", ""),
        bot=bot,
        recipient_user_id=recipient_uid,
    )
    if result.success:
        completed = await db.mark_order_completed(
            order_id=order["id"],
            delivery_seconds=result.delivery_seconds,
            provider_tx_id=result.provider_tx_id,
        )
        await post_order_to_channel(bot, completed)
    else:
        await db.mark_order_failed_and_refund(order["id"])


@app.post("/api/orders")
async def api_create_order(
    payload: CreateOrderPayload,
    user: Dict[str, Any] = Depends(get_current_user),
) -> Dict[str, Any]:
    product = await db.get_product(payload.product_id)
    if not product:
        raise HTTPException(status_code=404, detail="Mahsulot topilmadi")

    recipient = (user.get("username") or f"id{user['telegram_id']}") if payload.is_self else payload.recipient_username.strip().lstrip("@")
    if not recipient or len(recipient) < 4:
        raise HTTPException(status_code=400, detail="To'g'ri @username kiriting")

    try:
        order = await db.create_order_record(
            user_id=user["telegram_id"],
            product=product,
            recipient_username=recipient,
            is_self=payload.is_self,
            gift_message=payload.gift_message.strip()[:255],
        )
    except ValueError as e:
        if str(e) == "INSUFFICIENT_BALANCE":
            raise HTTPException(status_code=400, detail="Balansingiz yetarli emas. Hisobni to'ldiring!")
        raise HTTPException(status_code=400, detail=str(e))

    asyncio.create_task(_process_order_delivery(order, product))
    updated_user = await db.get_user(user["telegram_id"])
    return {"order": order, "user": updated_user}


@app.get("/api/orders/{order_id}")
async def api_get_order(
    order_id: int,
    user: Dict[str, Any] = Depends(get_current_user),
) -> Dict[str, Any]:
    order = await db.get_order(order_id)
    if not order or order["user_id"] != user["telegram_id"]:
        raise HTTPException(status_code=404, detail="Buyurtma topilmadi")
    return {"order": order}


@app.get("/api/orders")
async def api_list_orders(user: Dict[str, Any] = Depends(get_current_user)) -> Dict[str, Any]:
    orders = await db.list_user_orders(user["telegram_id"])
    return {"orders": orders}


@app.get("/api/packs")
async def api_packs(user: Dict[str, Any] = Depends(get_current_user)) -> Dict[str, Any]:
    packs = await db.list_packs()
    now = int(time.time())
    daily_remaining = max(0, 86400 - (now - int(user.get("last_daily_pack_at") or 0)))
    return {
        "packs": packs,
        "daily_pack_remaining_sec": daily_remaining,
    }


@app.post("/api/packs/open")
async def api_open_pack(
    payload: OpenPackPayload,
    user: Dict[str, Any] = Depends(get_current_user),
) -> Dict[str, Any]:
    pack = await db.get_pack_by_slug(payload.pack_slug)
    if not pack:
        raise HTTPException(status_code=404, detail="Pak topilmadi")

    rewards: List[Dict[str, Any]] = pack["rewards"]
    weights = [max(1, int(r.get("weight", 1))) for r in rewards]
    winner = random.choices(rewards, weights=weights, k=1)[0]

    try:
        updated_user = await db.apply_pack_open(
            user_id=user["telegram_id"],
            pack=pack,
            pay_with=payload.pay_with,
            reward=winner,
        )
    except ValueError as e:
        msg = str(e)
        if msg.startswith("COOLDOWN:"):
            raise HTTPException(status_code=400, detail="Kunlik pakni 24 soatdan keyin qayta ochishingiz mumkin")
        if msg == "INSUFFICIENT_COINS":
            raise HTTPException(status_code=400, detail="Tangalaringiz yetarli emas")
        if msg == "INSUFFICIENT_BALANCE":
            raise HTTPException(status_code=400, detail="Balansingiz yetarli emas")
        raise HTTPException(status_code=400, detail=msg)

    # Generate 24-item visual roulette strip with winner at index 19
    strip = [random.choice(rewards) for _ in range(24)]
    strip[19] = winner

    return {
        "winner": winner,
        "strip": strip,
        "winner_index": 19,
        "user": updated_user,
    }


@app.post("/api/games/play")
async def api_play_game(
    payload: GamePlayPayload,
    user: Dict[str, Any] = Depends(get_current_user),
) -> Dict[str, Any]:
    bet = int(payload.bet_coins)
    if bet < 10 or bet > 5000:
        raise HTTPException(status_code=400, detail="Tikish 10 dan 5 000 tangagacha bo'lishi kerak")
    if user["coins"] < bet:
        raise HTTPException(status_code=400, detail="Tangalaringiz yetarli emas")

    won = False
    multiplier = 0.0
    outcome_label = ""
    outcome_icon = "🎲"

    if payload.game == "dice":
        roll = random.randint(1, 6)
        outcome_label = str(roll)
        outcome_icon = "🎲"
        if payload.choice == "high" and roll >= 4:
            won = True
            multiplier = 1.9
        elif payload.choice == "low" and roll <= 3:
            won = True
            multiplier = 1.9
        elif payload.choice == "six" and roll == 6:
            won = True
            multiplier = 5.0
    elif payload.game == "flip":
        side = random.choice(["gold", "star"])
        outcome_label = side
        outcome_icon = "🪙" if side == "gold" else "⭐"
        if payload.choice == side:
            won = True
            multiplier = 1.95
    else:
        # Lucky wheel multipliers
        slots = [
            (0.0, "0x", "💨", 34),
            (0.5, "0.5x", "🪙", 22),
            (1.5, "1.5x", "✨", 22),
            (2.0, "2x", "⭐", 14),
            (3.0, "3x", "🌟", 6),
            (5.0, "5x", "👑", 2),
        ]
        chosen = random.choices(slots, weights=[s[3] for s in slots], k=1)[0]
        multiplier, outcome_label, outcome_icon, _ = chosen
        won = multiplier >= 1.0

    payout = int(round(bet * multiplier))
    delta = payout - bet
    updated_user = await db.update_user_coins_and_balance(user["telegram_id"], delta_coins=delta)
    return {
        "won": won,
        "multiplier": multiplier,
        "payout_coins": payout,
        "delta_coins": delta,
        "outcome_label": outcome_label,
        "outcome_icon": outcome_icon,
        "user": updated_user,
    }


@app.post("/api/exchange")
async def api_exchange_coins(
    payload: ExchangeCoinsPayload,
    user: Dict[str, Any] = Depends(get_current_user),
) -> Dict[str, Any]:
    coins = int(payload.coins)
    if coins < 100:
        raise HTTPException(status_code=400, detail="Minimal almashtirish 100 tanga")
    uzs_gain = coins * 20
    try:
        updated_user = await db.update_user_coins_and_balance(
            user["telegram_id"],
            delta_coins=-coins,
            delta_uzs=uzs_gain,
        )
    except ValueError:
        raise HTTPException(status_code=400, detail="Tangalaringiz yetarli emas")
    return {"uzs_gained": uzs_gain, "user": updated_user}


@app.get("/api/earn/tasks")
async def api_tasks(user: Dict[str, Any] = Depends(get_current_user)) -> Dict[str, Any]:
    tasks = await db.list_tasks_for_user(user["telegram_id"])
    return {"tasks": tasks}


@app.post("/api/earn/tasks/{task_id}/claim")
async def api_claim_task(
    task_id: int,
    user: Dict[str, Any] = Depends(get_current_user),
) -> Dict[str, Any]:
    try:
        updated_user = await db.claim_task(user["telegram_id"], task_id)
    except ValueError as e:
        if str(e) == "ALREADY_CLAIMED":
            raise HTTPException(status_code=400, detail="Bu vazifa allaqachon bajarilgan")
        raise HTTPException(status_code=404, detail="Vazifa topilmadi")
    return {"user": updated_user}


@app.post("/api/topup/request")
async def api_topup_request(
    amount_uzs: int = Form(...),
    receipt: Optional[UploadFile] = File(default=None),
    user: Dict[str, Any] = Depends(get_current_user),
) -> Dict[str, Any]:
    settings = get_settings()
    if amount_uzs < settings.min_topup_uzs:
        raise HTTPException(
            status_code=400,
            detail=f"Minimal to'ldirish summasi {settings.min_topup_uzs} so'm",
        )

    receipt_path = ""
    if receipt and receipt.filename:
        ext = Path(receipt.filename).suffix.lower() or ".jpg"
        if ext not in {".jpg", ".jpeg", ".png", ".webp", ".pdf"}:
            ext = ".jpg"
        dest = UPLOADS_DIR / f"receipt_{user['telegram_id']}_{int(time.time())}{ext}"
        content = await receipt.read()
        dest.write_bytes(content)
        receipt_path = str(dest)

    topup = await db.create_topup(
        user_id=user["telegram_id"],
        amount_uzs=amount_uzs,
        receipt_path=receipt_path,
    )
    await notify_admins_of_topup(topup=topup, user=user, receipt_path=receipt_path)
    return {"topup": topup}


@app.get("/api/leaderboard")
async def api_leaderboard() -> Dict[str, Any]:
    leaders = await db.get_leaderboard(limit=20)
    return {"leaders": leaders}


# Serve built Mini App frontend if present
WEBAPP_DIST = Path(__file__).resolve().parent.parent.parent / "webapp" / "dist"
if WEBAPP_DIST.exists():
    assets_dir = WEBAPP_DIST / "assets"
    if assets_dir.exists():
        app.mount("/assets", StaticFiles(directory=str(assets_dir)), name="assets")

    @app.get("/{full_path:path}")
    async def serve_spa(full_path: str):
        if full_path.startswith("api/"):
            raise HTTPException(status_code=404, detail="Not found")
        target = WEBAPP_DIST / full_path
        if target.is_file():
            return FileResponse(target)
        return FileResponse(WEBAPP_DIST / "index.html")
