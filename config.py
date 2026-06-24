"""
config.py — Bot sozlamalari va muhit o'zgaruvchilari.

Bu faylda:
- Telegram bot tokeni (.env dan o'qiladi)
- SQLite ma'lumotlar bazasi yo'li
- Pomodoro vaqt sozlamalari
- Streak va eslatma default qiymatlari
"""

import os
from dotenv import load_dotenv

# .env faylini yuklash
load_dotenv()

# ── Asosiy sozlamalar ────────────────────────────────────────────
BOT_TOKEN: str = os.getenv("BOT_TOKEN", "")
if not BOT_TOKEN:
    raise ValueError("❌ BOT_TOKEN topilmadi! .env faylini tekshiring.")

# SQLite fayl yo'li — loyiha papkasida saqlanadi
DATABASE_PATH: str = os.getenv("DATABASE_PATH", "study_helper.db")

# ── Pomodoro sozlamalari (daqiqalarda) ──────────────────────────
POMODORO_WORK_MINUTES: int = 25       # O'qish vaqti
POMODORO_SHORT_BREAK: int = 5         # Qisqa tanaffus
POMODORO_LONG_BREAK: int = 15         # Uzun tanaffus (4 sikldan keyin)
POMODORO_CYCLES_BEFORE_LONG: int = 4  # Uzun tanaffusgacha nechta sikl

# ── Streak sozlamalari ───────────────────────────────────────────
STREAK_RESET_HOUR: int = 23           # Soat 23:00 da streak tekshiriladi
MIN_TASKS_FOR_STREAK: int = 1         # Streak uchun kamida 1 vazifa bajarilishi kerak

# ── Hafta kunlari (O'zbek tilida) ───────────────────────────────
WEEKDAYS: dict[int, str] = {
    0: "Dushanba",
    1: "Seshanba",
    2: "Chorshanba",
    3: "Payshanba",
    4: "Juma",
    5: "Shanba",
    6: "Yakshanba",
}

# ── Fanlar ro'yxati (foydalanuvchi o'zgartira oladi) ────────────
DEFAULT_SUBJECTS: list[str] = [
    "Matematika",
    "Fizika",
    "Kimyo",
    "Biologiya",
    "Ingliz tili",
    "Tarix",
    "Adabiyot",
    "Informatika",
]
