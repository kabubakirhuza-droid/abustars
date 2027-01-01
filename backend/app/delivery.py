import asyncio
import logging
import time
import uuid
from dataclasses import dataclass
from typing import Any, Dict, Optional

import httpx

from .config import get_settings

logger = logging.getLogger("abustars.delivery")


@dataclass
class DeliveryResult:
    success: bool
    provider_tx_id: str
    delivery_seconds: int
    error: str = ""


class DeliveryService:
    """
    Modular automatic delivery service for Telegram Stars, Premium, and Gifts.

    Modes:
    - demo: simulates realistic 1-3s automatic delivery for local/sandbox testing.
    - fragment: calls your Fragment/TON provider API for Stars & Premium,
                and Telegram Bot API `sendGift` (or provider API) for Telegram Gifts.
    """

    async def deliver(
        self,
        product: Dict[str, Any],
        recipient_username: str,
        gift_message: str = "",
        bot: Any = None,
        recipient_user_id: Optional[int] = None,
    ) -> DeliveryResult:
        settings = get_settings()
        started = time.monotonic()

        if settings.delivery_mode != "fragment":
            await asyncio.sleep(2.2)
            elapsed = max(1, int(round(time.monotonic() - started)))
            return DeliveryResult(
                success=True,
                provider_tx_id=f"demo_{uuid.uuid4().hex[:10]}",
                delivery_seconds=elapsed,
            )

        category = product["category"]
        try:
            if category == "stars":
                tx_id = await self._send_stars_via_fragment(
                    recipient_username=recipient_username,
                    stars_amount=int(product["stars_amount"]),
                )
            elif category == "premium":
                tx_id = await self._send_premium_via_fragment(
                    recipient_username=recipient_username,
                    months=int(product["months"]),
                )
            elif category == "gifts":
                tx_id = await self._send_gift(
                    product=product,
                    recipient_username=recipient_username,
                    recipient_user_id=recipient_user_id,
                    gift_message=gift_message,
                    bot=bot,
                )
            else:
                raise ValueError(f"Unsupported category: {category}")

            elapsed = max(1, int(round(time.monotonic() - started)))
            return DeliveryResult(
                success=True,
                provider_tx_id=tx_id,
                delivery_seconds=elapsed,
            )
        except Exception as exc:
            logger.exception("Delivery failed for @%s: %s", recipient_username, exc)
            elapsed = max(1, int(round(time.monotonic() - started)))
            return DeliveryResult(
                success=False,
                provider_tx_id="",
                delivery_seconds=elapsed,
                error=str(exc),
            )

    async def _send_stars_via_fragment(self, recipient_username: str, stars_amount: int) -> str:
        settings = get_settings()
        if not settings.fragment_api_url or not settings.fragment_api_key:
            raise RuntimeError("FRAGMENT_API_URL yoki FRAGMENT_API_KEY .env faylida sozlanmagan")

        payload = {
            "username": recipient_username.lstrip("@"),
            "quantity": stars_amount,
        }
        headers = {"Authorization": f"Bearer {settings.fragment_api_key}"}
        async with httpx.AsyncClient(timeout=30.0) as client:
            resp = await client.post(
                f"{settings.fragment_api_url.rstrip('/')}/stars/buy",
                json=payload,
                headers=headers,
            )
            resp.raise_for_status()
            data = resp.json()
            return str(data.get("tx_id") or data.get("id") or uuid.uuid4().hex[:10])

    async def _send_premium_via_fragment(self, recipient_username: str, months: int) -> str:
        settings = get_settings()
        if not settings.fragment_api_url or not settings.fragment_api_key:
            raise RuntimeError("FRAGMENT_API_URL yoki FRAGMENT_API_KEY .env faylida sozlanmagan")

        payload = {
            "username": recipient_username.lstrip("@"),
            "months": months,
        }
        headers = {"Authorization": f"Bearer {settings.fragment_api_key}"}
        async with httpx.AsyncClient(timeout=30.0) as client:
            resp = await client.post(
                f"{settings.fragment_api_url.rstrip('/')}/premium/buy",
                json=payload,
                headers=headers,
            )
            resp.raise_for_status()
            data = resp.json()
            return str(data.get("tx_id") or data.get("id") or uuid.uuid4().hex[:10])

    async def _send_gift(
        self,
        product: Dict[str, Any],
        recipient_username: str,
        recipient_user_id: Optional[int],
        gift_message: str,
        bot: Any,
    ) -> str:
        settings = get_settings()
        # 1) If bot + recipient_user_id + gift_id available, use native Telegram Bot API sendGift
        if bot and recipient_user_id and product.get("gift_id"):
            await bot.send_gift(
                user_id=recipient_user_id,
                gift_id=str(product["gift_id"]),
                text=gift_message[:255] if gift_message else None,
            )
            return f"tg_gift_{uuid.uuid4().hex[:8]}"

        # 2) Otherwise delegate to configured Fragment/Gift provider API
        if not settings.fragment_api_url or not settings.fragment_api_key:
            raise RuntimeError("Gift yuborish uchun Bot Stars balansi yoki FRAGMENT_API_KEY kerak")

        payload = {
            "username": recipient_username.lstrip("@"),
            "gift_id": product.get("gift_id", ""),
            "slug": product["slug"],
            "text": gift_message[:255],
        }
        headers = {"Authorization": f"Bearer {settings.fragment_api_key}"}
        async with httpx.AsyncClient(timeout=30.0) as client:
            resp = await client.post(
                f"{settings.fragment_api_url.rstrip('/')}/gifts/send",
                json=payload,
                headers=headers,
            )
            resp.raise_for_status()
            data = resp.json()
            return str(data.get("tx_id") or data.get("id") or uuid.uuid4().hex[:10])


delivery_service = DeliveryService()
