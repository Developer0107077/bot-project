"""
main.py — Botning asosiy ishga tushirish fayli.

Bu fayl:
- Aiogram dispatcher va bot obyektini sozlaydi
- Barcha handler'larni ro'yxatga oladi
- APScheduler orqali kunlik eslatmalarni ishga tushiradi
- Botni polling rejimida ishga tushiradi
"""

import asyncio
import logging
from aiogram import Bot, Dispatcher
from aiogram.fsm.storage.memory import MemoryStorage
from apscheduler.schedulers.asyncio import AsyncIOScheduler

from config import BOT_TOKEN
from database.db import init_db
from handlers import streak
from handlers import homework
from handlers import pomodoro
from handlers import reminders
from handlers import schedule
from handlers import stats
from utils.scheduler import send_daily_reminders, send_morning_summary

# Logging sozlamalari — xatolarni konsolda ko'rish uchun
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s"
)
logger = logging.getLogger(__name__)


async def main():
    """Botni ishga tushiruvchi asosiy funksiya."""

    # Ma'lumotlar bazasini ishga tushirish (jadvallar yaratiladi)
    await init_db()
    logger.info("Ma'lumotlar bazasi tayyor ✅")

    # Bot va Dispatcher obyektlarini yaratish
    bot = Bot(token=BOT_TOKEN)
    dp = Dispatcher(storage=MemoryStorage())

    # ── Handler'larni ro'yxatga olish ──────────────────────────────
    dp.include_router(schedule.router)    # Dars jadvali
    dp.include_router(homework.router)    # Uy vazifalari
    dp.include_router(reminders.router)   # Eslatmalar
    dp.include_router(stats.router)       # Statistika
    dp.include_router(pomodoro.router)    # Pomodoro timer
    dp.include_router(streak.router)      # Streak tracker

    # ── APScheduler — avtomatik eslatmalar ─────────────────────────
    scheduler = AsyncIOScheduler(timezone="Asia/Tashkent")

    # Har kuni ertalab 07:30 da "Bugungi darslar" xabarini yuborish
    scheduler.add_job(
        send_morning_summary,
        trigger="cron",
        hour=7, minute=30,
        args=[bot]
    )

    # Har 30 daqiqada eslatmalar tekshiriladi
    scheduler.add_job(
        send_daily_reminders,
        trigger="interval",
        minutes=30,
        args=[bot]
    )

    scheduler.start()
    logger.info("Scheduler ishga tushdi ✅")

    # ── Botni polling rejimida ishga tushirish ──────────────────────
    logger.info("Bot ishga tushmoqda... 🚀")
    try:
        await dp.start_polling(bot)
    finally:
        await bot.session.close()


if __name__ == "__main__":
    asyncio.run(main())
