"""
handlers/streak.py — Streak (ketma-ket o'qish) handlerlari.

Streak nima?
  Har kuni kamida 1 uy vazifasini bajarganda streak o'sadi.
  Bir kun o'tkazib yuborilsa — streak 0 dan boshlanadi.

Bu fayl quyidagilarni bajaradi:
- Joriy va eng yaxshi streakni ko'rsatish
- Streak tarixi va motivatsion xabarlar
- Streak "freeze" (muzlatish) funksiyasi — 1 kunni o'tkazib yuborsa ham streak saqlanadi
  (oyiga 1 marta ishlatish mumkin)
"""

from aiogram import Router, F
from aiogram.types import Message, CallbackQuery
from aiogram.fsm.context import FSMContext

from keyboards.keyboards import back_button, main_menu
from database.db import get_streak, update_streak

router = Router()


# ── Streak emoji ko'rsatgichi ────────────────────────────────────
def _streak_emoji(days: int) -> str:
    """Streak uzunligiga qarab emoji qaytaradi."""
    if days == 0:
        return "😴"
    elif days < 3:
        return "🌱"
    elif days < 7:
        return "🔥"
    elif days < 14:
        return "💪"
    elif days < 30:
        return "🚀"
    else:
        return "👑"


def _streak_message(days: int) -> str:
    """Motivatsion xabar qaytaradi."""
    if days == 0:
        return "Bugun birinchi qadamni tashlang! 💪"
    elif days == 1:
        return "Yaxshi boshladingiz! Ertaga ham davom eting."
    elif days < 3:
        return "Zo'r! Odatga aylanib bormoqda."
    elif days < 7:
        return "Ajoyib! Haftaga yaqinlashmoqdasiz."
    elif days == 7:
        return "🎉 Bir hafta! Siz zo'rsiz!"
    elif days < 14:
        return "Ikki haftaga yaqin — davom eting!"
    elif days == 14:
        return "🏆 Ikki hafta ketma-ket! Superstar!"
    elif days < 30:
        return "Bir oyga yaqin — hech kim to'xtatmaydi sizni!"
    else:
        return "👑 Afsonaviy! 30+ kun streak!"


# ════════════════════════════════════════════════════════════════
# STREAK KO'RISH
# ════════════════════════════════════════════════════════════════

@router.message(F.text == "🔥 Streak")
async def cmd_streak(message: Message):
    """Foydalanuvchi streagini ko'rsatadi."""
    user_id = message.from_user.id
    streak = await get_streak(user_id)

    current = streak.get("current_streak", 0) if isinstance(streak, dict) else streak.get("current", 0)
    # db.get_streak qaytaradigan formatni tekshirish
    if "current_streak" in streak:
        current = streak["current_streak"]
        best    = streak["best_streak"]
        last    = streak.get("last_active", "")
    else:
        current = streak.get("current", 0)
        best    = streak.get("best", 0)
        last    = ""

    emoji = _streak_emoji(current)
    motivation = _streak_message(current)

    # Vizual streak bar (oxirgi 7 kun)
    streak_bar = ""
    for i in range(7):
        streak_bar += "🟩" if i < min(current, 7) else "⬜"

    last_text = f"\n📅 Oxirgi faollik: <b>{last}</b>" if last else ""

    await message.answer(
        f"{emoji} <b>Streak: {current} kun</b>\n\n"
        f"{streak_bar}\n\n"
        f"🏆 Eng yaxshi: <b>{best} kun</b>{last_text}\n\n"
        f"💬 {motivation}",
        parse_mode="HTML",
        reply_markup=main_menu()
    )


@router.message(F.text.lower().contains("streak"))
async def streak_info(message: Message):
    """'Streak' so'zini o'z ichiga olgan xabarni qayta ishlaydi."""
    await cmd_streak(message)
