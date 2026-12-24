import asyncio
import logging
import os

from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode

from bot.config import config
from bot.database import Database
from bot.handlers.admin import admin_router
from bot.handlers.user import user_router


async def health_check_server(
    reader: asyncio.StreamReader, writer: asyncio.StreamWriter
) -> None:
    await reader.readline()
    writer.write(b"HTTP/1.1 200 OK\r\nContent-Length: 2\r\nConnection: close\r\n\r\nOK")
    await writer.drain()
    writer.close()
    await writer.wait_closed()


async def main() -> None:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
    )

    db = Database(config.database_url)
    bot: Bot | None = None
    health_server: asyncio.Server | None = None
    try:
        await db.init()
        bot = Bot(
            token=config.bot_token,
            default=DefaultBotProperties(parse_mode=ParseMode.HTML),
        )
        dp = Dispatcher()
        dp["db"] = db

        dp.include_router(admin_router)
        dp.include_router(user_router)

        port = int(os.getenv("PORT", "10000"))
        health_server = await asyncio.start_server(
            health_check_server,
            host="0.0.0.0",
            port=port,
        )

        await bot.delete_webhook(drop_pending_updates=True)
        await dp.start_polling(bot, close_bot_session=False)
    finally:
        if health_server is not None:
            health_server.close()
            await health_server.wait_closed()
        if bot is not None:
            await bot.session.close()
        await db.close()


if __name__ == "__main__":
    asyncio.run(main())
