import asyncio
import logging

import uvicorn

from .api import app
from .bot import create_bot_and_dispatcher
from .config import get_settings
from .database import init_db

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)
logger = logging.getLogger("abustars.main")


async def run_all() -> None:
    await init_db()
    settings = get_settings()
    bot, dp = create_bot_and_dispatcher()

    config = uvicorn.Config(
        app=app,
        host=settings.host,
        port=settings.port,
        log_level="info",
    )
    server = uvicorn.Server(config)

    if bot and dp:
        logger.info("Starting AbuStars API + Telegram Bot...")
        bot_task = asyncio.create_task(dp.start_polling(bot))
        try:
            await server.serve()
        finally:
            bot_task.cancel()
            await bot.session.close()
    else:
        logger.info("Starting AbuStars API on http://%s:%s", settings.host, settings.port)
        await server.serve()


if __name__ == "__main__":
    asyncio.run(run_all())
