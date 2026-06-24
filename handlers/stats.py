"""
handlers/stats.py — Statistika va umumiy ma'lumotlar handleri.

Bu fayl quyidagilarni ko'rsatadi:
- Jami / bajarilgan / bajarilmagan / muddati o'tgan vazifalar
- Fanga qarab vazifalar taqsimoti
- Pomodoro statistikasi (jami sessiyalar, vaqt)
- Streak ma'lumotlari
- /start va /help komandalarini ham bu yerda boshqaramiz
"""

from aiogram import Router, F
from aiogram.types import Message, CallbackQuery
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext

from keyboards.keyboards import main_menu, back_button
from database.db import (
    get_homework_stats, get_pomodoro_stats, get_streak
)

router = Router()


# ════════════════════════════════════════════════════════════════
# /start VA /help KOMANDALAR
# ════════════════════════════════════════════════════════════════

@router.message(Command("start"))
async def cmd_start(message: Message, state: FSMContext):
    """
    Bot birinchi marta ishga tushganda yoki /start bosilganda.
    Foydalanuvchini salomlaydi va asosiy menyuni ko'rsatadi.
    """
    await state.clear()
    name = message.from_user.first_name or "Talaba"
    await message.answer(
        f"👋 Salom, <b>{name}</b>!\n\n"
        "📚 <b>Study Helper Bot</b> ga xush kelibsiz!\n\n"
        "Men sizga quyidagilarda yordam beraman:\n"
        "📅 Dars jadvalini boshqarish\n"
        "📝 Uy vazifalarini kuzatish\n"
        "⏰ Eslatmalar o'rnatish\n"
        "⏱️ Pomodoro texnikasi bilan o'qish\n"
        "🔥 O'qish streaklaringizni saqlash\n\n"
        "Pastdagi tugmalardan foydalaning 👇",
        reply_markup=main_menu(),
        parse_mode="HTML"
    )


@router.message(Command("help"))
async def cmd_help(message: Message):
    """Bot buyruqlari va funksiyalari haqida ma'lumot."""
    await message.answer(
        "❓ <b>Yordam</b>\n\n"
        "<b>Asosiy tugmalar:</b>\n"
        "📅 <b>Dars jadvali</b> — haftalik darslarni boshqarish\n"
        "📝 <b>Uy vazifalari</b> — vazifalarni qo'shish va kuzatish\n"
        "⏰ <b>Eslatmalar</b> — vaqtinchalik eslatmalar o'rnatish\n"
        "📊 <b>Statistika</b> — umumiy natijalar ko'rish\n"
        "⏱️ <b>Pomodoro</b> — 25+5 daqiqalik o'qish sessiyasi\n"
        "🔥 <b>Streak</b> — ketma-ket o'qish kunlarini kuzatish\n\n"
        "<b>Maxsus buyruqlar:</b>\n"
        "• <i>Bugun nima o'qishim kerak?</i> — bugungi dars va vazifalar\n"
        "• /stats — tezkor statistika\n"
        "• /start — bosh sahifa\n\n"
        "💡 <b>Maslahat:</b> Har kuni kamida 1 vazifa bajaring — streakingiz o'sadi! 🔥",
        parse_mode="HTML"
    )


# ════════════════════════════════════════════════════════════════
# STATISTIKA
# ════════════════════════════════════════════════════════════════

@router.message(F.text == "📊 Statistika")
@router.message(Command("stats"))
async def cmd_stats(message: Message):
    """
    Foydalanuvchining umumiy statistikasini ko'rsatadi:
    - Vazifalar holati
    - Pomodoro sessiyalari
    - Streak
    """
    user_id = message.from_user.id

    hw_stats    = await get_homework_stats(user_id)
    pom_stats   = await get_pomodoro_stats(user_id)
    streak_data = await get_streak(user_id)

    # Foiz hisoblash
    if hw_stats["total"] > 0:
        pct = round(hw_stats["done"] / hw_stats["total"] * 100)
        progress_bar = _make_progress_bar(pct)
    else:
        pct = 0
        progress_bar = "──────────"

    # Pomodoro: daqiqani soat va daqiqaga o'tkazish
    total_min = pom_stats["total_minutes"]
    pom_hours = total_min // 60
    pom_mins  = total_min % 60

    text = (
        "📊 <b>Mening statistikam</b>\n\n"

        "📝 <b>Uy vazifalari:</b>\n"
        f"  Jami: {hw_stats['total']} ta\n"
        f"  ✅ Bajarilgan: {hw_stats['done']} ta\n"
        f"  ⏳ Qolgan: {hw_stats['pending']} ta\n"
        f"  🔴 Muddati o'tgan: {hw_stats['overdue']} ta\n"
        f"  {progress_bar} {pct}%\n\n"

        "⏱️ <b>Pomodoro sessiyalari:</b>\n"
        f"  Jami: {pom_stats['total_sessions']} sessiya\n"
        f"  Bugun: {pom_stats['today_sessions']} sessiya\n"
        f"  Jami o'qish vaqti: {pom_hours}h {pom_mins}m\n\n"

        "🔥 <b>Streak:</b>\n"
        f"  Joriy: {streak_data['current']} kun\n"
        f"  Eng yaxshi: {streak_data['best']} kun"
    )

    if streak_data["current"] >= 7:
        text += "\n\n🏆 <b>Zo'r! Haftadan ortiq streak!</b>"
    elif streak_data["current"] >= 3:
        text += "\n\n💪 Davom eting, yaxshi ketmoqda!"

    await message.answer(text, parse_mode="HTML", reply_markup=main_menu())


def _make_progress_bar(percent: int, length: int = 10) -> str:
    """
    Foizdan matnli progress bar yasaydi.
    Masalan: ████████░░ 80%
    """
    filled = round(percent / 100 * length)
    return "█" * filled + "░" * (length - filled)


# ── Asosiy menyuga qaytish ────────────────────────────────────────
@router.callback_query(F.data == "back_main")
async def back_to_main(call: CallbackQuery, state: FSMContext):
    """Inline menyudan asosiy menyuga qaytish."""
    await state.clear()
    await call.message.delete()
    await call.message.answer("🏠 Asosiy menyu:", reply_markup=main_menu())
