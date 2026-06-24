"""
handlers/schedule.py — Dars jadvali bilan ishlash handlerlari.

Bu fayl quyidagi funksiyalarni bajaradi:
- Yangi dars qo'shish (fan nomi, kun, vaqt, xona)
- Bugungi darslarni ko'rsatish
- Haftalik jadval ko'rsatish
- Darsni o'chirish

FSM holatlari (States):
  AddSchedule:
    subject    → fan nomi kiritiladi
    weekday    → kun tanlanadi (inline)
    start_time → boshlanish vaqti
    end_time   → tugash vaqti
    room       → xona raqami
"""

from datetime import datetime
from aiogram import Router, F
from aiogram.types import Message, CallbackQuery
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.filters import StateFilter

from keyboards.keyboards import (
    schedule_menu, weekday_selector, subject_selector, back_button
)
from database.db import add_schedule, get_schedule, delete_schedule
from config import WEEKDAYS

router = Router()


# ── FSM holatlari ────────────────────────────────────────────────
class AddSchedule(StatesGroup):
    """Dars qo'shish uchun qadam-ba-qadam holat mashinalari."""
    subject    = State()
    weekday    = State()
    start_time = State()
    end_time   = State()
    room       = State()


# ════════════════════════════════════════════════════════════════
# ASOSIY MENYU
# ════════════════════════════════════════════════════════════════

@router.message(F.text == "📅 Dars jadvali")
async def cmd_schedule(message: Message):
    """Dars jadvali menyusini ko'rsatadi."""
    await message.answer(
        "📅 <b>Dars jadvali</b>\n\nNimani qilmoqchisiz?",
        reply_markup=schedule_menu(),
        parse_mode="HTML"
    )


# ════════════════════════════════════════════════════════════════
# DARS QO'SHISH — FSM ZANJIRI
# ════════════════════════════════════════════════════════════════

@router.callback_query(F.data == "sch_add")
async def start_add_schedule(call: CallbackQuery, state: FSMContext):
    """1-qadam: Fan nomi so'rash."""
    await call.message.edit_text(
        "📚 <b>Qaysi fanning darsi?</b>\n\nFan nomini tanlang:",
        reply_markup=subject_selector("sch_subj"),
        parse_mode="HTML"
    )
    await state.set_state(AddSchedule.subject)


@router.callback_query(F.data.startswith("sch_subj_"), StateFilter(AddSchedule.subject))
async def got_subject(call: CallbackQuery, state: FSMContext):
    """Fan tanlanganda saqlab, kun so'rash."""
    subject = call.data.replace("sch_subj_", "")

    if subject == "other":
        await call.message.edit_text(
            "✏️ Fan nomini yozing:",
            reply_markup=back_button("back_schedule")
        )
        # Matn kiritish uchun subject state da qoladi
        return

    await state.update_data(subject=subject)
    await call.message.edit_text(
        f"📚 Fan: <b>{subject}</b>\n\n📆 Qaysi kuni?",
        reply_markup=weekday_selector(),
        parse_mode="HTML"
    )
    await state.set_state(AddSchedule.weekday)


@router.message(StateFilter(AddSchedule.subject))
async def got_custom_subject(message: Message, state: FSMContext):
    """Foydalanuvchi o'z fan nomini yozganida."""
    await state.update_data(subject=message.text.strip())
    await message.answer(
        f"📚 Fan: <b>{message.text.strip()}</b>\n\n📆 Qaysi kuni?",
        reply_markup=weekday_selector(),
        parse_mode="HTML"
    )
    await state.set_state(AddSchedule.weekday)


@router.callback_query(F.data.startswith("weekday_"), StateFilter(AddSchedule.weekday))
async def got_weekday(call: CallbackQuery, state: FSMContext):
    """2-qadam: Kun tanlandi, boshlanish vaqtini so'rash."""
    weekday = int(call.data.replace("weekday_", ""))
    await state.update_data(weekday=weekday)

    await call.message.edit_text(
        f"📆 Kun: <b>{WEEKDAYS[weekday]}</b>\n\n"
        "🕐 Dars qachon boshlanadi? (masalan: <code>08:30</code>)",
        parse_mode="HTML"
    )
    await state.set_state(AddSchedule.start_time)


@router.message(StateFilter(AddSchedule.start_time))
async def got_start_time(message: Message, state: FSMContext):
    """3-qadam: Boshlanish vaqti kiritildi, tugash vaqtini so'rash."""
    time_str = message.text.strip()
    try:
        datetime.strptime(time_str, "%H:%M")
    except ValueError:
        await message.answer("⚠️ Vaqt formati noto'g'ri. Misol: <code>08:30</code>", parse_mode="HTML")
        return

    await state.update_data(start_time=time_str)
    await message.answer(
        f"🕐 Boshlanish: <b>{time_str}</b>\n\n"
        "🕑 Dars qachon tugaydi? (masalan: <code>10:00</code>)",
        parse_mode="HTML"
    )
    await state.set_state(AddSchedule.end_time)


@router.message(StateFilter(AddSchedule.end_time))
async def got_end_time(message: Message, state: FSMContext):
    """4-qadam: Tugash vaqti kiritildi, xona so'rash."""
    time_str = message.text.strip()
    try:
        datetime.strptime(time_str, "%H:%M")
    except ValueError:
        await message.answer("⚠️ Vaqt formati noto'g'ri. Misol: <code>10:00</code>", parse_mode="HTML")
        return

    await state.update_data(end_time=time_str)
    await message.answer(
        "🏫 Qaysi xona/auditoriya? (bilmasangiz <code>-</code> yozing)",
        parse_mode="HTML"
    )
    await state.set_state(AddSchedule.room)


@router.message(StateFilter(AddSchedule.room))
async def got_room(message: Message, state: FSMContext):
    """5-qadam: Xona kiritildi — bazaga saqlaymiz."""
    room = message.text.strip()
    if room == "-":
        room = ""

    data = await state.get_data()
    await state.clear()

    hw_id = await add_schedule(
        user_id=message.from_user.id,
        weekday=data["weekday"],
        subject=data["subject"],
        start_time=data["start_time"],
        end_time=data["end_time"],
        room=room
    )

    room_text = f" | 🏫 {room}" if room else ""
    await message.answer(
        f"✅ <b>Dars qo'shildi!</b>\n\n"
        f"📚 {data['subject']}\n"
        f"📆 {WEEKDAYS[data['weekday']]}\n"
        f"🕐 {data['start_time']} – {data['end_time']}{room_text}",
        reply_markup=schedule_menu(),
        parse_mode="HTML"
    )


# ════════════════════════════════════════════════════════════════
# JADVAL KO'RISH
# ════════════════════════════════════════════════════════════════

@router.callback_query(F.data == "sch_today")
async def show_today(call: CallbackQuery):
    """Bugungi darslarni ko'rsatadi."""
    today_num = datetime.now().weekday()  # 0=Dushanba
    lessons = await get_schedule(call.from_user.id, weekday=today_num)

    if not lessons:
        text = f"📅 <b>{WEEKDAYS[today_num]}</b>\n\n😴 Bugun darslar yo'q!"
    else:
        text = f"📅 <b>Bugun — {WEEKDAYS[today_num]}</b>\n\n"
        for les in lessons:
            room = f" | 🏫 {les['room']}" if les["room"] else ""
            text += f"🕐 {les['start_time']}–{les['end_time']}  📚 {les['subject']}{room}\n"

    await call.message.edit_text(text, reply_markup=schedule_menu(), parse_mode="HTML")


@router.callback_query(F.data == "sch_week")
async def show_week(call: CallbackQuery):
    """Haftalik dars jadvalini ko'rsatadi."""
    lessons = await get_schedule(call.from_user.id)

    if not lessons:
        await call.message.edit_text(
            "📋 Dars jadvali bo'sh.\n➕ Dars qo'shish tugmasini bosing.",
            reply_markup=schedule_menu()
        )
        return

    text = "🗓️ <b>Haftalik dars jadvali</b>\n\n"
    current_day = -1

    for les in lessons:
        if les["weekday"] != current_day:
            current_day = les["weekday"]
            text += f"\n<b>📆 {WEEKDAYS[current_day]}</b>\n"
        room = f" | 🏫 {les['room']}" if les["room"] else ""
        text += f"  {les['start_time']}–{les['end_time']}  {les['subject']}{room}\n"

    await call.message.edit_text(text, reply_markup=schedule_menu(), parse_mode="HTML")


@router.callback_query(F.data == "sch_delete")
async def show_delete_list(call: CallbackQuery):
    """O'chirish uchun darslar ro'yxatini ko'rsatadi."""
    lessons = await get_schedule(call.from_user.id)
    if not lessons:
        await call.message.edit_text("📋 Jadval bo'sh.", reply_markup=schedule_menu())
        return

    from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
    buttons = []
    for les in lessons:
        label = f"{WEEKDAYS[les['weekday']]} | {les['subject']} {les['start_time']}"
        buttons.append([InlineKeyboardButton(text=label, callback_data=f"sch_del_{les['id']}")])
    buttons.append([InlineKeyboardButton(text="🔙 Orqaga", callback_data="back_schedule")])

    await call.message.edit_text(
        "🗑️ Qaysi darsni o'chirmoqchisiz?",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=buttons)
    )


@router.callback_query(F.data.startswith("sch_del_"))
async def confirm_delete_schedule(call: CallbackQuery):
    """Darsni o'chirishni tasdiqlash."""
    schedule_id = int(call.data.replace("sch_del_", ""))
    deleted = await delete_schedule(call.from_user.id, schedule_id)

    if deleted:
        await call.message.edit_text("✅ Dars o'chirildi.", reply_markup=schedule_menu())
    else:
        await call.message.edit_text("❌ Dars topilmadi.", reply_markup=schedule_menu())


# ── Orqaga tugmalar ──────────────────────────────────────────────
@router.callback_query(F.data == "back_schedule")
async def back_to_schedule(call: CallbackQuery, state: FSMContext):
    await state.clear()
    await call.message.edit_text("📅 Dars jadvali:", reply_markup=schedule_menu())
