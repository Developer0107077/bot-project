"""
keyboards/keyboards.py — Telegram inline va reply tugmalar.

Bu fayl barcha ekranlar uchun klaviaturalarni qaytaruvchi
funksiyalarni o'z ichiga oladi. Har bir funksiya
InlineKeyboardMarkup yoki ReplyKeyboardMarkup qaytaradi.
"""

from aiogram.types import (
    InlineKeyboardMarkup, InlineKeyboardButton,
    ReplyKeyboardMarkup, KeyboardButton
)
from config import WEEKDAYS, DEFAULT_SUBJECTS


def main_menu() -> ReplyKeyboardMarkup:
    """
    Asosiy menyu — botni ochganda ko'rinadigan
    pastki tugmalar paneli.
    """
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="📅 Dars jadvali"), KeyboardButton(text="📝 Uy vazifalari")],
            [KeyboardButton(text="⏰ Eslatmalar"),   KeyboardButton(text="📊 Statistika")],
            [KeyboardButton(text="⏱️ Pomodoro"),     KeyboardButton(text="🔥 Streak")],
            [KeyboardButton(text="❓ Yordam")],
        ],
        resize_keyboard=True,
        persistent=True
    )


def schedule_menu() -> InlineKeyboardMarkup:
    """Dars jadvali bo'limi uchun inline tugmalar."""
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="➕ Dars qo'shish",   callback_data="sch_add")],
        [InlineKeyboardButton(text="📋 Bugungi darslar", callback_data="sch_today")],
        [InlineKeyboardButton(text="🗓️ Haftalik jadval", callback_data="sch_week")],
        [InlineKeyboardButton(text="🗑️ Darsni o'chirish", callback_data="sch_delete")],
        [InlineKeyboardButton(text="🔙 Orqaga",          callback_data="back_main")],
    ])


def weekday_selector() -> InlineKeyboardMarkup:
    """Hafta kunlarini tanlash uchun tugmalar (2 ustunli)."""
    buttons = []
    row = []
    for day_num, day_name in WEEKDAYS.items():
        row.append(InlineKeyboardButton(text=day_name, callback_data=f"weekday_{day_num}"))
        if len(row) == 2:
            buttons.append(row)
            row = []
    if row:
        buttons.append(row)
    buttons.append([InlineKeyboardButton(text="🔙 Bekor qilish", callback_data="back_schedule")])
    return InlineKeyboardMarkup(inline_keyboard=buttons)


def subject_selector(callback_prefix: str = "subj") -> InlineKeyboardMarkup:
    """
    Fan tanlash tugmalari.
    callback_prefix — callback_data ning prefiksi (masalan: "hw_subj", "pom_subj")
    """
    buttons = []
    row = []
    for subj in DEFAULT_SUBJECTS:
        row.append(InlineKeyboardButton(text=subj, callback_data=f"{callback_prefix}_{subj}"))
        if len(row) == 2:
            buttons.append(row)
            row = []
    if row:
        buttons.append(row)
    buttons.append([InlineKeyboardButton(text="✏️ Boshqa fan", callback_data=f"{callback_prefix}_other")])
    buttons.append([InlineKeyboardButton(text="🔙 Bekor qilish", callback_data="back_main")])
    return InlineKeyboardMarkup(inline_keyboard=buttons)


def homework_menu() -> InlineKeyboardMarkup:
    """Uy vazifalari bo'limi uchun inline tugmalar."""
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="➕ Vazifa qo'shish",    callback_data="hw_add")],
        [InlineKeyboardButton(text="📋 Barcha vazifalar",   callback_data="hw_list_all")],
        [InlineKeyboardButton(text="⏳ Bajarilmaganlar",    callback_data="hw_list_pending")],
        [InlineKeyboardButton(text="📚 Fanga qarab filtrlash", callback_data="hw_filter")],
        [InlineKeyboardButton(text="✅ Bajarildi deb belgilash", callback_data="hw_done")],
        [InlineKeyboardButton(text="🗑️ Vazifani o'chirish", callback_data="hw_delete")],
        [InlineKeyboardButton(text="🔙 Orqaga",             callback_data="back_main")],
    ])


def homework_action_buttons(hw_id: int, is_done: bool) -> InlineKeyboardMarkup:
    """
    Har bir vazifa uchun amallar tugmalari.
    Agar vazifa bajarilgan bo'lsa — "Bajarildi" tugmasi ko'rinmaydi.
    """
    buttons = []
    if not is_done:
        buttons.append([
            InlineKeyboardButton(text="✅ Bajarildi", callback_data=f"hw_mark_{hw_id}")
        ])
    buttons.append([
        InlineKeyboardButton(text="🗑️ O'chirish", callback_data=f"hw_del_{hw_id}")
    ])
    return InlineKeyboardMarkup(inline_keyboard=buttons)


def reminder_menu() -> InlineKeyboardMarkup:
    """Eslatmalar bo'limi uchun inline tugmalar."""
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="➕ Eslatma qo'shish",  callback_data="rem_add")],
        [InlineKeyboardButton(text="📋 Mening eslatmalarim", callback_data="rem_list")],
        [InlineKeyboardButton(text="🔙 Orqaga",            callback_data="back_main")],
    ])


def pomodoro_menu() -> InlineKeyboardMarkup:
    """Pomodoro bo'limi uchun inline tugmalar."""
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="▶️ Pomodoro boshlash", callback_data="pom_start")],
        [InlineKeyboardButton(text="📊 Mening statistikam", callback_data="pom_stats")],
        [InlineKeyboardButton(text="ℹ️ Pomodoro nima?",    callback_data="pom_info")],
        [InlineKeyboardButton(text="🔙 Orqaga",            callback_data="back_main")],
    ])


def pomodoro_running(session_id: str) -> InlineKeyboardMarkup:
    """Pomodoro ishlayotgan paytdagi tugma (to'xtatish)."""
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="⏹️ To'xtatish", callback_data=f"pom_stop_{session_id}")]
    ])


def confirm_keyboard(yes_data: str, no_data: str) -> InlineKeyboardMarkup:
    """Tasdiqlash dialog oynasi (Ha / Yo'q)."""
    return InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(text="✅ Ha", callback_data=yes_data),
            InlineKeyboardButton(text="❌ Yo'q", callback_data=no_data),
        ]
    ])


def back_button(callback_data: str = "back_main") -> InlineKeyboardMarkup:
    """Oddiy orqaga tugma."""
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🔙 Orqaga", callback_data=callback_data)]
    ])
