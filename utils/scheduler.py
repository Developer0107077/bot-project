"""
utils/scheduler.py — Avtomatik xabarlar va eslatmalar uchun funksiyalar.

Bu fayl APScheduler tomonidan chaqiriladigan funksiyalarni o'z ichiga oladi:

1. send_daily_reminders() — har 30 daqiqada ishga tushadi.
   Vaqti yetgan eslatmalarni topib, foydalanuvchilarga yuboradi.

2. send_morning_summary() — har kuni 07:30 da ishga tushadi.
   Barcha foydalanuvchilarga bugungi darslar va shoshilinch
   vazifalar haqida xabar yuboradi.
"""

from datetime import datetime, date
from aiogram import Bot

from database.db import (
    get_pending_reminders, mark_reminder_sent,
    get_all_user_ids, get_schedule, get_homework
)
from config import WEEKDAYS


async def send_daily_reminders(bot: Bot) -> None:
    """
    Har 30 daqiqada tekshiriladi.
    Vaqti yetgan barcha eslatmalarni foydalanuvchilarga yuboradi
    va yuborilgan deb belgilaydi.
    """
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M")
    reminders = await get_pending_reminders(now_str)

    for reminder in reminders:
        try:
            await bot.send_message(
                chat_id=reminder["user_id"],
                text=(
                    f"⏰ <b>Eslatma!</b>\n\n"
                    f"📝 {reminder['text']}"
                ),
                parse_mode="HTML"
            )
            await mark_reminder_sent(reminder["id"])
        except Exception as e:
            # Foydalanuvchi botni bloklagan bo'lishi mumkin — xatolikni o'tkazamiz
            print(f"[Reminder] Xatolik user {reminder['user_id']}: {e}")


async def send_morning_summary(bot: Bot) -> None:
    """
    Har kuni 07:30 da (Toshkent vaqti) chaqiriladi.
    Barcha foydalanuvchilarga bugungi darslar va yaqin
    muddatli vazifalar haqida xabar yuboradi.
    """
    today_num = datetime.now().weekday()  # 0=Dushanba
    today     = date.today().isoformat()

    user_ids = await get_all_user_ids()

    for user_id in user_ids:
        try:
            # Bugungi darslar
            lessons   = await get_schedule(user_id, weekday=today_num)
            # Muddati 3 kun ichida yetadigan vazifalar
            all_hw    = await get_homework(user_id, only_pending=True)
            urgent_hw = [
                hw for hw in all_hw
                if 0 <= (date.fromisoformat(hw["deadline"]) - date.today()).days <= 3
            ]

            text = f"☀️ <b>Xayrli tong! Bugun — {WEEKDAYS[today_num]}</b>\n\n"

            if lessons:
                text += "📚 <b>Bugungi darslar:</b>\n"
                for les in lessons:
                    room = f" | 🏫 {les['room']}" if les.get("room") else ""
                    text += f"  🕐 {les['start_time']}–{les['end_time']}  {les['subject']}{room}\n"
            else:
                text += "📚 Bugun darslar yo'q — dam oluuung yoki o'tgan mavzularni takrorlang!\n"

            if urgent_hw:
                text += "\n⚠️ <b>Shoshilinch vazifalar:</b>\n"
                for hw in urgent_hw:
                    days = (date.fromisoformat(hw["deadline"]) - date.today()).days
                    label = "Bugun!" if days == 0 else f"{days} kun qoldi"
                    text += f"  📌 {hw['subject']}: {hw['title']} — {label}\n"

            text += "\n💪 Omad! O'qishdan to'xtamang!"

            await bot.send_message(
                chat_id=user_id,
                text=text,
                parse_mode="HTML"
            )
        except Exception as e:
            print(f"[Morning summary] Xatolik user {user_id}: {e}")
