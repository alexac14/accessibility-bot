# main.py
# Точка входа — отсюда запускается бот

import asyncio
import logging
from aiogram import Bot, Dispatcher
from aiogram.enums import ParseMode
from aiogram.fsm.storage.memory import MemoryStorage
from dotenv import load_dotenv
import os

from bot.handlers import router

# Загружаем переменные из .env
load_dotenv()
BOT_TOKEN = os.getenv("BOT_TOKEN")

# Настройка логирования — будем видеть что происходит в терминале
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s"
)
logger = logging.getLogger(__name__)


async def main():
    if not BOT_TOKEN:
        raise ValueError("BOT_TOKEN не найден в .env файле!")

    # Создаём бота и диспетчер
    bot = Bot(token=BOT_TOKEN, parse_mode=ParseMode.HTML)
    dp = Dispatcher(storage=MemoryStorage())

    # Подключаем роутер с обработчиками
    dp.include_router(router)

    logger.info("🤖 Бот запускается...")

    # Удаляем старые вебхуки если были
    await bot.delete_webhook(drop_pending_updates=True)

    # Запускаем бота в режиме polling
    # (бот сам опрашивает Telegram каждые несколько секунд)
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())