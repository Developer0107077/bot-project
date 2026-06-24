"""
handlers/reminders.py — Eslatmalar bilan ishlash handlerlari.

Bu fayl quyidagi funksiyalarni bajaradi:
- Yangi eslatma qo'shish (matn va vaqt)
- Foydalanuvchi eslatmalarini ko'rsatish

Eslatmalar scheduler tomonidan tekshiriladi (utils/scheduler.py).
Vaqt formati: DD.MM.YYYY HH:MM (masalan: 25.12.2024 14:30)

FSM holatlari:
  AddReminder:
    text       → eslatma matni
    remind_at  → eslatma vaqti
"""

from datetime import datetime
from aiogram import Router, F
from aiogram.types import Message, CallbackQuery
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.filters import StateFilter

from keyboards.keyboards import reminder_menu, back_button
from database.db import add_reminder, get_user_reminders

router = Router()


# ── FSM holatlari ────────────────────────────────────────────────
class AddReminder(StatesGroup):
    text      = State()
    remind_at = State()


# ════════════════════════════════════════════════════════════════
# ASOSIY MENYU
# ════════════════════════════════════════════════════════════════

@router.message(F.text == "⏰ Eslatmalar")
async def cmd_reminders(message: Message):
    """Eslatmalar menyusini ko'rsatadi."""
    await message.answer(
        "⏰ <b>Eslatmalar</b>\n\nO'rnatilgan eslatmalar kerakli vaqtda yuboriladi.",
        reply_markup=reminder_menu(),
        parse_mode="HTML"
    )


# ════════════════════════════════════════════════════════════════
# ESLATMA QO'SHISH
# ════════════════════════════════════════════════════════════════

@router.callback_query(F.data == "rem_add")
async def start_add_reminder(call: CallbackQuery, state: FSMContext):
    """1-qadam: Eslatma matnini so'rash."""
    await call.message.edit_text(
        "📝 Eslatma matnini yozing:\n\n"
        "Misol: <i>Matematika testiga tayyorlan</i>",
        parse_mode="HTML"
    )
    await state.set_state(AddReminder.text)


@router.message(StateFilter(AddReminder.text))
async def got_reminder_text(message: Message, state: FSMContext):
    """2-qadam: Matn kiritildi, vaqtni so'rash."""
    await state.update_data(text=message.text.strip())
    await message.answer(
        "🕐 Qachon eslatish kerak?\n\n"
        "Format: <code>DD.MM.YYYY HH:MM</code>\n"
        "Misol: <code>25.12.2024 14:30</code>",
        parse_mode="HTML"
    )
    await state.set_state(AddReminder.remind_at)


@router.message(StateFilter(AddReminder.remind_at))
async def got_reminder_time(message: Message, state: FSMContext):
    """3-qadam: Vaqt kiritildi — eslatmani saqlaymiz."""
    time_str = message.text.strip()
    try:
        remind_dt = datetime.strptime(time_str, "%d.%m.%Y %H:%M")
    except ValueError:
        await message.answer(
            "⚠️ Format noto'g'ri. Misol: <code>25.12.2024 14:30</code>",
            parse_mode="HTML"
        )
        return

    if remind_dt <= datetime.now():
        await message.answer("⚠️ Vaqt o'tib ketgan! Kelajak vaqtini kiriting.")
        return

    data = await state.get_data()
    await state.clear()

    # SQLite uchun format: "YYYY-MM-DD HH:MM"
    remind_at_iso = remind_dt.strftime("%Y-%m-%d %H:%M")
    await add_reminder(
        user_id=message.from_user.id,
        text=data["text"],
        remind_at=remind_at_iso
    )

    await message.answer(
        f"✅ <b>Eslatma o'rnatildi!</b>\n\n"
        f"📝 {data['text']}\n"
        f"🕐 {time_str} da eslatiladi",
        reply_markup=reminder_menu(),
        parse_mode="HTML"
    )


# ════════════════════════════════════════════════════════════════
# ESLATMALARNI KO'RISH
# ════════════════════════════════════════════════════════════════

@router.callback_query(F.data == "rem_list")
async def list_reminders(call: CallbackQuery):
    """Foydalanuvchining aktiv eslatmalarini ko'rsatadi."""
    reminders = await get_user_reminders(call.from_user.id)

    if not reminders:
        await call.message.edit_text(
            "📋 Aktiv eslatmalar yo'q.\n"
            "➕ Yangi eslatma qo'shing!",
            reply_markup=reminder_menu()
        )
        return

    text = "⏰ <b>Sizning eslatmalaringiz:</b>\n\n"
    for rem in reminders:
        # "2024-12-25 14:30" → "25.12.2024 14:30"
        try:
            dt = datetime.strptime(rem["remind_at"], "%Y-%m-%d %H:%M")
            time_display = dt.strftime("%d.%m.%Y %H:%M")
        except Exception:
            time_display = rem["remind_at"]

        text += f"🕐 <b>{time_display}</b>\n📝 {rem['text']}\n\n"

    await call.message.edit_text(text, reply_markup=reminder_menu(), parse_mode="HTML")


# ── Orqaga tugma ─────────────────────────────────────────────────
@router.callback_query(F.data.startswith("back_reminder"))
async def back_to_reminder(call: CallbackQuery, state: FSMContext):
    await state.clear()
    await call.message.edit_text("⏰ Eslatmalar:", reply_markup=reminder_menu())
