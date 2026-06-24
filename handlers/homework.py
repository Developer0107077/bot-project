"""
handlers/homework.py — Uy vazifalari bilan ishlash handlerlari.

Bu fayl quyidagi funksiyalarni bajaradi:
- Yangi uy vazifasini qo'shish
- Barcha / bajarilmagan vazifalarni ko'rsatish
- Fanga qarab vazifalarni filtrlash
- Vazifani bajarildi deb belgilash
- Vazifani o'chirish
- Bugun nima o'qishim kerak? so'roviga javob berish

FSM holatlari (States):
  AddHomework:
    subject     → fan nomi tanlash
    title       → vazifa sarlavhasi
    description → qo'shimcha izoh
    deadline    → muddati (sana)
"""

from datetime import date, datetime
from aiogram import Router, F
from aiogram.types import Message, CallbackQuery
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.filters import StateFilter

from keyboards.keyboards import (
    homework_menu, subject_selector, back_button, homework_action_buttons
)
from database.db import (
    add_homework, get_homework, mark_homework_done,
    delete_homework, get_homework_stats, update_streak
)

router = Router()


# ── FSM holatlari ────────────────────────────────────────────────
class AddHomework(StatesGroup):
    """Uy vazifasi qo'shish uchun qadam-ba-qadam holat mashinalari."""
    subject     = State()
    title       = State()
    description = State()
    deadline    = State()


# ════════════════════════════════════════════════════════════════
# ASOSIY MENYU
# ════════════════════════════════════════════════════════════════

@router.message(F.text == "📝 Uy vazifalari")
async def cmd_homework(message: Message):
    """Uy vazifalari menyusini ko'rsatadi."""
    stats = await get_homework_stats(message.from_user.id)
    text = (
        f"📝 <b>Uy vazifalari</b>\n\n"
        f"📊 Jami: {stats['total']} | ✅ Bajarilgan: {stats['done']} | "
        f"⏳ Qolgan: {stats['pending']}"
    )
    if stats["overdue"] > 0:
        text += f"\n⚠️ <b>Muddati o'tgan: {stats['overdue']}</b>"

    await message.answer(text, reply_markup=homework_menu(), parse_mode="HTML")


# ════════════════════════════════════════════════════════════════
# VAZIFA QO'SHISH — FSM ZANJIRI
# ════════════════════════════════════════════════════════════════

@router.callback_query(F.data == "hw_add")
async def start_add_homework(call: CallbackQuery, state: FSMContext):
    """1-qadam: Fan tanlash."""
    await call.message.edit_text(
        "📚 <b>Qaysi fanga vazifa qo'shmoqchisiz?</b>",
        reply_markup=subject_selector("hw_subj"),
        parse_mode="HTML"
    )
    await state.set_state(AddHomework.subject)


@router.callback_query(F.data.startswith("hw_subj_"), StateFilter(AddHomework.subject))
async def got_hw_subject(call: CallbackQuery, state: FSMContext):
    """Fan tanlanganda sarlavha so'rash."""
    subject = call.data.replace("hw_subj_", "")

    if subject == "other":
        await call.message.edit_text("✏️ Fan nomini yozing:")
        return

    await state.update_data(subject=subject)
    await call.message.edit_text(
        f"📚 Fan: <b>{subject}</b>\n\n"
        "📌 Vazifa sarlavhasini yozing (masalan: <i>§15 mashqlar</i>):",
        parse_mode="HTML"
    )
    await state.set_state(AddHomework.title)


@router.message(StateFilter(AddHomework.subject))
async def got_hw_custom_subject(message: Message, state: FSMContext):
    """Foydalanuvchi o'z fan nomini yozganida."""
    await state.update_data(subject=message.text.strip())
    await message.answer(
        f"📚 Fan: <b>{message.text.strip()}</b>\n\n"
        "📌 Vazifa sarlavhasini yozing:",
        parse_mode="HTML"
    )
    await state.set_state(AddHomework.title)


@router.message(StateFilter(AddHomework.title))
async def got_hw_title(message: Message, state: FSMContext):
    """2-qadam: Sarlavha kiritildi, izoh so'rash."""
    await state.update_data(title=message.text.strip())
    await message.answer(
        "📄 Qo'shimcha izoh (ixtiyoriy). Yo'q bo'lsa <code>-</code> yozing:",
        parse_mode="HTML"
    )
    await state.set_state(AddHomework.description)


@router.message(StateFilter(AddHomework.description))
async def got_hw_description(message: Message, state: FSMContext):
    """3-qadam: Izoh kiritildi, muddatni so'rash."""
    desc = message.text.strip()
    if desc == "-":
        desc = ""
    await state.update_data(description=desc)
    await message.answer(
        "📅 Muddat sanasini yozing (masalan: <code>25.12.2024</code>):",
        parse_mode="HTML"
    )
    await state.set_state(AddHomework.deadline)


@router.message(StateFilter(AddHomework.deadline))
async def got_hw_deadline(message: Message, state: FSMContext):
    """4-qadam: Muddati kiritildi — bazaga saqlaymiz."""
    deadline_str = message.text.strip()
    try:
        deadline_date = datetime.strptime(deadline_str, "%d.%m.%Y").date()
    except ValueError:
        await message.answer(
            "⚠️ Sana formati noto'g'ri. Misol: <code>25.12.2024</code>",
            parse_mode="HTML"
        )
        return

    data = await state.get_data()
    await state.clear()

    await add_homework(
        user_id=message.from_user.id,
        subject=data["subject"],
        title=data["title"],
        description=data.get("description", ""),
        deadline=deadline_date.isoformat()
    )

    days_left = (deadline_date - date.today()).days
    days_text = f"⏳ {days_left} kun qoldi" if days_left > 0 else "⚠️ Bugun muddati!"

    await message.answer(
        f"✅ <b>Vazifa qo'shildi!</b>\n\n"
        f"📚 {data['subject']}\n"
        f"📌 {data['title']}\n"
        f"📅 {deadline_str} | {days_text}",
        reply_markup=homework_menu(),
        parse_mode="HTML"
    )


# ════════════════════════════════════════════════════════════════
# VAZIFALARNI KO'RISH
# ════════════════════════════════════════════════════════════════

def _format_homework_list(homeworks: list[dict]) -> str:
    """Uy vazifalari ro'yxatini chiroyli matn ko'rinishiga o'tkazadi."""
    if not homeworks:
        return "📋 Vazifalar yo'q."

    today = date.today()
    text = ""
    for hw in homeworks:
        dl = date.fromisoformat(hw["deadline"])
        days_left = (dl - today).days
        status = "✅" if hw["is_done"] else ("🔴" if days_left < 0 else "⏳")

        if days_left < 0:
            time_label = f"⚠️ {abs(days_left)} kun o'tgan"
        elif days_left == 0:
            time_label = "📌 Bugun!"
        else:
            time_label = f"{days_left} kun qoldi"

        desc = f"\n   📄 {hw['description']}" if hw.get("description") else ""
        text += (
            f"\n{status} <b>[{hw['id']}]</b> {hw['subject']} — {hw['title']}"
            f"\n   📅 {hw['deadline']} | {time_label}{desc}\n"
        )
    return text


@router.callback_query(F.data == "hw_list_all")
async def list_all_homework(call: CallbackQuery):
    """Barcha vazifalarni ko'rsatadi."""
    homeworks = await get_homework(call.from_user.id)
    text = "📋 <b>Barcha vazifalar:</b>\n" + _format_homework_list(homeworks)
    await call.message.edit_text(text, reply_markup=homework_menu(), parse_mode="HTML")


@router.callback_query(F.data == "hw_list_pending")
async def list_pending_homework(call: CallbackQuery):
    """Faqat bajarilmagan vazifalarni ko'rsatadi."""
    homeworks = await get_homework(call.from_user.id, only_pending=True)
    text = "⏳ <b>Bajarilmagan vazifalar:</b>\n" + _format_homework_list(homeworks)
    await call.message.edit_text(text, reply_markup=homework_menu(), parse_mode="HTML")


@router.callback_query(F.data == "hw_filter")
async def filter_by_subject(call: CallbackQuery, state: FSMContext):
    """Fan tanlashni so'raydi (filtrlash uchun)."""
    await call.message.edit_text(
        "📚 Qaysi fan bo'yicha ko'rmoqchisiz?",
        reply_markup=subject_selector("hw_filter_subj")
    )


@router.callback_query(F.data.startswith("hw_filter_subj_"))
async def show_filtered_homework(call: CallbackQuery):
    """Tanlangan fan bo'yicha vazifalarni ko'rsatadi."""
    subject = call.data.replace("hw_filter_subj_", "")
    homeworks = await get_homework(call.from_user.id, subject=subject)
    text = f"📚 <b>{subject}</b> bo'yicha vazifalar:\n" + _format_homework_list(homeworks)
    await call.message.edit_text(text, reply_markup=homework_menu(), parse_mode="HTML")


# ════════════════════════════════════════════════════════════════
# VAZIFANI BAJARILDI DEP BELGILASH VA O'CHIRISH
# ════════════════════════════════════════════════════════════════

@router.callback_query(F.data == "hw_done")
async def choose_done_homework(call: CallbackQuery):
    """Bajarilmagan vazifalar ro'yxatini ko'rsatadi (belgilash uchun)."""
    homeworks = await get_homework(call.from_user.id, only_pending=True)
    if not homeworks:
        await call.message.edit_text("🎉 Barcha vazifalar bajarilgan!", reply_markup=homework_menu())
        return

    from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
    buttons = []
    for hw in homeworks[:10]:  # Maksimum 10 ta tugma
        buttons.append([
            InlineKeyboardButton(
                text=f"[{hw['id']}] {hw['subject']}: {hw['title'][:30]}",
                callback_data=f"hw_mark_{hw['id']}"
            )
        ])
    buttons.append([InlineKeyboardButton(text="🔙 Orqaga", callback_data="back_homework")])
    await call.message.edit_text(
        "✅ Qaysi vazifa bajarildi?",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=buttons)
    )


@router.callback_query(F.data.startswith("hw_mark_"))
async def mark_done(call: CallbackQuery):
    """Vazifani bajarildi deb belgilaydi va streakni yangilaydi."""
    hw_id = int(call.data.replace("hw_mark_", ""))
    success = await mark_homework_done(call.from_user.id, hw_id)

    if success:
        # Streak yangilash — vazifa bajarildi
        streak = await update_streak(call.from_user.id)
        streak_text = f"\n🔥 Streak: <b>{streak['current']} kun</b>" if streak["current"] > 1 else ""
        await call.message.edit_text(
            f"✅ Vazifa bajarildi!{streak_text}",
            reply_markup=homework_menu(),
            parse_mode="HTML"
        )
    else:
        await call.message.edit_text("❌ Xatolik yuz berdi.", reply_markup=homework_menu())


@router.callback_query(F.data == "hw_delete")
async def choose_delete_homework(call: CallbackQuery):
    """O'chirish uchun vazifalar ro'yxatini ko'rsatadi."""
    homeworks = await get_homework(call.from_user.id)
    if not homeworks:
        await call.message.edit_text("📋 Vazifalar yo'q.", reply_markup=homework_menu())
        return

    from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
    buttons = []
    for hw in homeworks[:10]:
        status = "✅" if hw["is_done"] else "⏳"
        buttons.append([
            InlineKeyboardButton(
                text=f"{status} [{hw['id']}] {hw['subject']}: {hw['title'][:25]}",
                callback_data=f"hw_del_{hw['id']}"
            )
        ])
    buttons.append([InlineKeyboardButton(text="🔙 Orqaga", callback_data="back_homework")])
    await call.message.edit_text(
        "🗑️ Qaysi vazifani o'chirmoqchisiz?",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=buttons)
    )


@router.callback_query(F.data.startswith("hw_del_"))
async def delete_hw(call: CallbackQuery):
    """Vazifani bazadan o'chiradi."""
    hw_id = int(call.data.replace("hw_del_", ""))
    deleted = await delete_homework(call.from_user.id, hw_id)
    if deleted:
        await call.message.edit_text("✅ Vazifa o'chirildi.", reply_markup=homework_menu())
    else:
        await call.message.edit_text("❌ Vazifa topilmadi.", reply_markup=homework_menu())


# ════════════════════════════════════════════════════════════════
# "BUGUN NIMA O'QISHIM KERAK?" BUYRUG'I
# ════════════════════════════════════════════════════════════════

@router.message(F.text.lower().contains("bugun nima"))
async def what_to_study_today(message: Message):
    """
    Foydalanuvchi "Bugun nima o'qishim kerak?" deb so'raganida
    bugungi darslar va yaqin muddatli vazifalarni ko'rsatadi.
    """
    from database.db import get_schedule
    from config import WEEKDAYS
    from datetime import datetime

    today_num = datetime.now().weekday()
    today = date.today().isoformat()

    # Bugungi darslar
    lessons = await get_schedule(message.from_user.id, weekday=today_num)
    # Yaqin 3 kun ichida muddati yetadigan vazifalar
    homeworks = await get_homework(message.from_user.id, only_pending=True)
    urgent = [hw for hw in homeworks if (
        date.fromisoformat(hw["deadline"]) - date.today()
    ).days <= 3]

    text = f"📚 <b>Bugun — {WEEKDAYS[today_num]}</b>\n\n"

    if lessons:
        text += "🏫 <b>Bugungi darslar:</b>\n"
        for les in lessons:
            text += f"  {les['start_time']}–{les['end_time']} — {les['subject']}\n"
    else:
        text += "🏫 Bugun darslar yo'q.\n"

    text += "\n"

    if urgent:
        text += "⚠️ <b>Shoshilinch vazifalar (3 kun ichida):</b>\n"
        for hw in urgent:
            dl = date.fromisoformat(hw["deadline"])
            days = (dl - date.today()).days
            label = "Bugun!" if days == 0 else f"{days} kun qoldi"
            text += f"  📌 {hw['subject']}: {hw['title']} — {label}\n"
    else:
        text += "✅ Shoshilinch vazifalar yo'q.\n"

    await message.answer(text, parse_mode="HTML")


# ── Orqaga tugma ─────────────────────────────────────────────────
@router.callback_query(F.data == "back_homework")
async def back_to_homework(call: CallbackQuery, state: FSMContext):
    await state.clear()
    await call.message.edit_text("📝 Uy vazifalari:", reply_markup=homework_menu())
