

import asyncio
from datetime import datetime
from aiogram import Router, F, Bot
from aiogram.types import Message, CallbackQuery
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.filters import StateFilter

from keyboards.keyboards import pomodoro_menu, subject_selector, back_button
from database.db import save_pomodoro_session, get_pomodoro_stats
from config import (
    POMODORO_WORK_MINUTES, POMODORO_SHORT_BREAK,
    POMODORO_LONG_BREAK, POMODORO_CYCLES_BEFORE_LONG
)

router = Router()

# Faol sessiyalarni saqlash: {user_id: task}
# Task bekor qilinsa sessiya to'xtatiladi
_active_sessions: dict[int, asyncio.Task] = {}


# ── FSM holatlari ────────────────────────────────────────────────
class PomodoroState(StatesGroup):
    choosing_subject = State()


# ════════════════════════════════════════════════════════════════
# ASOSIY MENYU
# ════════════════════════════════════════════════════════════════

@router.message(F.text == "⏱️ Pomodoro")
async def cmd_pomodoro(message: Message):
    """Pomodoro menyusini ko'rsatadi."""
    active = message.from_user.id in _active_sessions
    status = "🟢 Sessiya faol" if active else "⭕ Sessiya yo'q"

    await message.answer(
        f"⏱️ <b>Pomodoro Timer</b>\n\n"
        f"Holat: {status}\n\n"
        f"🍅 O'qish: <b>{POMODORO_WORK_MINUTES} daqiqa</b>\n"
        f"☕ Qisqa tanaffus: <b>{POMODORO_SHORT_BREAK} daqiqa</b>\n"
        f"🛌 Uzun tanaffus: <b>{POMODORO_LONG_BREAK} daqiqa</b>",
        reply_markup=pomodoro_menu(),
        parse_mode="HTML"
    )


@router.callback_query(F.data == "pom_info")
async def pomodoro_info(call: CallbackQuery):
    """Pomodoro texnikasi haqida ma'lumot."""
    await call.message.edit_text(
        "🍅 <b>Pomodoro texnikasi nima?</b>\n\n"
        "Bu 1980-yillarda Francesco Cirillo tomonidan ixtiro qilingan "
        "vaqtni boshqarish usuli.\n\n"
        "<b>Qoidalari:</b>\n"
        "1️⃣ Bitta vazifa tanlang\n"
        f"2️⃣ {POMODORO_WORK_MINUTES} daqiqa diqqat bilan o'qing\n"
        f"3️⃣ {POMODORO_SHORT_BREAK} daqiqa dam oling\n"
        f"4️⃣ Har {POMODORO_CYCLES_BEFORE_LONG} sikldan keyin "
        f"{POMODORO_LONG_BREAK} daqiqa uzun tanaffus\n\n"
        "✨ <b>Nima uchun ishlaydi?</b>\n"
        "• Kichik vaqt bloklari ko'rinadi, shuning uchun kechiktirmaysiz\n"
        "• Dam olish miyani yangilaydi\n"
        "• Natijalarni ko'rib motivatsiya oshadi",
        reply_markup=back_button("back_pomodoro"),
        parse_mode="HTML"
    )


# ════════════════════════════════════════════════════════════════
# SESSIYA BOSHLASH
# ════════════════════════════════════════════════════════════════

@router.callback_query(F.data == "pom_start")
async def start_pomodoro(call: CallbackQuery, state: FSMContext):
    """Sessiya boshlashdan oldin fan tanlashni so'raydi."""
    user_id = call.from_user.id

    if user_id in _active_sessions:
        await call.answer("⚠️ Sessiya allaqachon faol!", show_alert=True)
        return

    await call.message.edit_text(
        "📚 Qaysi fan uchun o'qimoqchisiz?",
        reply_markup=subject_selector("pom_subj")
    )
    await state.set_state(PomodoroState.choosing_subject)


@router.callback_query(F.data.startswith("pom_subj_"), StateFilter(PomodoroState.choosing_subject))
async def subject_chosen(call: CallbackQuery, state: FSMContext, bot: Bot):
    """Fan tanlandi — Pomodoro sessiyasini boshlash."""
    subject = call.data.replace("pom_subj_", "")
    if subject == "other":
        subject = "Umumiy"

    await state.clear()
    user_id = call.from_user.id

    await call.message.edit_text(
        f"🍅 <b>{subject}</b> uchun Pomodoro boshlandi!\n\n"
        f"⏱️ {POMODORO_WORK_MINUTES} daqiqa o'qing.\n"
        "Sessiya tugaganda xabar keladi.",
        parse_mode="HTML"
    )

    # Alohida asyncio task yaratish — foydalanuvchi boshqa ishlarni bajarishi mumkin
    task = asyncio.create_task(
        _run_pomodoro_session(bot, user_id, call.message.chat.id, subject)
    )
    _active_sessions[user_id] = task


async def _run_pomodoro_session(bot: Bot, user_id: int, chat_id: int, subject: str):
    """
    Pomodoro sessiyasini boshqaruvchi asosiy funksiya.
    4 sikl o'tkazadi: har sikldan keyin qisqa tanaffus,
    4-sikldan keyin uzun tanaffus.
    """
    try:
        for cycle in range(1, POMODORO_CYCLES_BEFORE_LONG + 1):
            # O'qish vaqti (daqiqa → soniya)
            await asyncio.sleep(POMODORO_WORK_MINUTES * 60)

            # Sessiyani bazaga saqlash
            await save_pomodoro_session(user_id, subject, POMODORO_WORK_MINUTES)

            if cycle < POMODORO_CYCLES_BEFORE_LONG:
                # Qisqa tanaffus
                await bot.send_message(
                    chat_id,
                    f"✅ <b>{cycle}-sikl tugadi!</b>\n\n"
                    f"☕ {POMODORO_SHORT_BREAK} daqiqa dam oling.\n"
                    f"Keyin {POMODORO_CYCLES_BEFORE_LONG - cycle} sikl qoldi.",
                    parse_mode="HTML"
                )
                await asyncio.sleep(POMODORO_SHORT_BREAK * 60)
                await bot.send_message(
                    chat_id,
                    f"🍅 Tanaffus tugadi! {cycle + 1}-sikl boshlanadi...",
                )
            else:
                # Barcha sikl tugadi
                await bot.send_message(
                    chat_id,
                    f"🎉 <b>4 ta Pomodoro tugadi!</b>\n\n"
                    f"📚 Fan: {subject}\n"
                    f"⏱️ Jami o'qish: {POMODORO_WORK_MINUTES * POMODORO_CYCLES_BEFORE_LONG} daqiqa\n\n"
                    f"🛌 {POMODORO_LONG_BREAK} daqiqa yaxshilab dam oling!",
                    parse_mode="HTML",
                    reply_markup=pomodoro_menu()
                )

    except asyncio.CancelledError:
        # Foydalanuvchi to'xtatdi
        await bot.send_message(
            chat_id,
            "⏹️ Pomodoro sessiyasi to'xtatildi.",
            reply_markup=pomodoro_menu()
        )
    finally:
        # Sessiyani faol ro'yxatdan o'chirish
        _active_sessions.pop(user_id, None)


@router.callback_query(F.data.startswith("pom_stop"))
async def stop_pomodoro(call: CallbackQuery):
    """Faol Pomodoro sessiyasini to'xtatadi."""
    user_id = call.from_user.id
    task = _active_sessions.get(user_id)

    if task and not task.done():
        task.cancel()
        await call.answer("⏹️ Sessiya to'xtatilmoqda...", show_alert=False)
    else:
        await call.answer("Faol sessiya topilmadi.", show_alert=True)


# ════════════════════════════════════════════════════════════════
# STATISTIKA
# ════════════════════════════════════════════════════════════════

@router.callback_query(F.data == "pom_stats")
async def show_pomodoro_stats(call: CallbackQuery):
    """Pomodoro statistikasini ko'rsatadi."""
    stats = await get_pomodoro_stats(call.from_user.id)

    total_h = stats["total_minutes"] // 60
    total_m = stats["total_minutes"] % 60

    await call.message.edit_text(
        f"📊 <b>Pomodoro statistikasi</b>\n\n"
        f"🍅 Jami sessiyalar: <b>{stats['total_sessions']}</b>\n"
        f"📅 Bugun: <b>{stats['today_sessions']}</b> sessiya\n"
        f"⏱️ Jami o'qish vaqti: <b>{total_h}h {total_m}m</b>",
        reply_markup=back_button("back_pomodoro"),
        parse_mode="HTML"
    )


# ── Orqaga tugma ─────────────────────────────────────────────────
@router.callback_query(F.data == "back_pomodoro")
async def back_to_pomodoro(call: CallbackQuery, state: FSMContext):
    await state.clear()
    active = call.from_user.id in _active_sessions
    status = "🟢 Sessiya faol" if active else "⭕ Sessiya yo'q"
    await call.message.edit_text(
        f"⏱️ <b>Pomodoro</b> | {status}",
        reply_markup=pomodoro_menu(),
        parse_mode="HTML"
    )
