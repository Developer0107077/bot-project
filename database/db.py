"""
database/db.py — Ma'lumotlar bazasi bilan ishlash moduli.

Bu fayl:
- SQLite bazasini ishga tushiradi va jadvallarni yaratadi
- Dars jadvali (schedule), uy vazifalari (homework),
  eslatmalar (reminders), streak va pomodoro sessiyalari
  uchun barcha CRUD funksiyalarini o'z ichiga oladi

Jadvallar:
  📅 schedules   — haftalik dars jadvali
  📝 homework    — uy vazifalari
  ⏰ reminders   — eslatmalar
  🔥 streaks     — kunlik streak ma'lumotlari
  ⏱️ pomodoro    — pomodoro sessiyalari tarixi
"""

import aiosqlite
from datetime import date, datetime
from config import DATABASE_PATH


# ════════════════════════════════════════════════════════════════
# BAZANI ISHGA TUSHIRISH
# ════════════════════════════════════════════════════════════════

async def init_db() -> None:
    """
    Barcha jadvallarni yaratadi (agar mavjud bo'lmasa).
    main.py da bir marta chaqiriladi.
    """
    async with aiosqlite.connect(DATABASE_PATH) as db:
        # ── Dars jadvali jadvali ─────────────────────────────────
        await db.execute("""
            CREATE TABLE IF NOT EXISTS schedules (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id     INTEGER NOT NULL,
                weekday     INTEGER NOT NULL,   -- 0=Dushanba, 6=Yakshanba
                subject     TEXT    NOT NULL,
                start_time  TEXT    NOT NULL,   -- "08:00" formatida
                end_time    TEXT    NOT NULL,   -- "09:30" formatida
                room        TEXT    DEFAULT ''  -- auditoriya/xona raqami
            )
        """)

        # ── Uy vazifalari jadvali ────────────────────────────────
        await db.execute("""
            CREATE TABLE IF NOT EXISTS homework (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id     INTEGER NOT NULL,
                subject     TEXT    NOT NULL,
                title       TEXT    NOT NULL,   -- vazifa sarlavhasi
                description TEXT    DEFAULT '',
                deadline    TEXT    NOT NULL,   -- "2024-12-31" formatida
                is_done     INTEGER DEFAULT 0,  -- 0=bajarilmagan, 1=bajarilgan
                created_at  TEXT    DEFAULT (datetime('now'))
            )
        """)

        # ── Eslatmalar jadvali ───────────────────────────────────
        await db.execute("""
            CREATE TABLE IF NOT EXISTS reminders (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id     INTEGER NOT NULL,
                text        TEXT    NOT NULL,
                remind_at   TEXT    NOT NULL,   -- "2024-12-31 14:00" formatida
                is_sent     INTEGER DEFAULT 0   -- 0=yuborilmagan, 1=yuborilgan
            )
        """)

        # ── Streak jadvali ───────────────────────────────────────
        await db.execute("""
            CREATE TABLE IF NOT EXISTS streaks (
                user_id         INTEGER PRIMARY KEY,
                current_streak  INTEGER DEFAULT 0,  -- joriy streak (kun)
                best_streak     INTEGER DEFAULT 0,  -- eng yaxshi streak
                last_active     TEXT    DEFAULT ''  -- oxirgi faol kun
            )
        """)

        # ── Pomodoro sessiyalari ─────────────────────────────────
        await db.execute("""
            CREATE TABLE IF NOT EXISTS pomodoro_sessions (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id     INTEGER NOT NULL,
                subject     TEXT    DEFAULT 'Umumiy',
                duration    INTEGER NOT NULL,   -- daqiqalarda
                completed   INTEGER DEFAULT 1,  -- 1=tugallangan
                created_at  TEXT    DEFAULT (datetime('now'))
            )
        """)

        await db.commit()


# ════════════════════════════════════════════════════════════════
# DARS JADVALI FUNKSIYALARI
# ════════════════════════════════════════════════════════════════

async def add_schedule(user_id: int, weekday: int, subject: str,
                       start_time: str, end_time: str, room: str = "") -> int:
    """Yangi dars jadvaliga yozuv qo'shadi. Yangi yozuv ID sini qaytaradi."""
    async with aiosqlite.connect(DATABASE_PATH) as db:
        cursor = await db.execute(
            """INSERT INTO schedules (user_id, weekday, subject, start_time, end_time, room)
               VALUES (?, ?, ?, ?, ?, ?)""",
            (user_id, weekday, subject, start_time, end_time, room)
        )
        await db.commit()
        return cursor.lastrowid


async def get_schedule(user_id: int, weekday: int | None = None) -> list[dict]:
    """
    Foydalanuvchi dars jadvalini qaytaradi.
    weekday berilsa — faqat o'sha kun, aks holda butun hafta.
    """
    async with aiosqlite.connect(DATABASE_PATH) as db:
        db.row_factory = aiosqlite.Row
        if weekday is not None:
            rows = await db.execute_fetchall(
                """SELECT * FROM schedules
                   WHERE user_id=? AND weekday=?
                   ORDER BY start_time""",
                (user_id, weekday)
            )
        else:
            rows = await db.execute_fetchall(
                """SELECT * FROM schedules
                   WHERE user_id=?
                   ORDER BY weekday, start_time""",
                (user_id,)
            )
        return [dict(r) for r in rows]


async def delete_schedule(user_id: int, schedule_id: int) -> bool:
    """Dars jadvalidan yozuvni o'chiradi. Muvaffaqiyatli bo'lsa True qaytaradi."""
    async with aiosqlite.connect(DATABASE_PATH) as db:
        cursor = await db.execute(
            "DELETE FROM schedules WHERE id=? AND user_id=?",
            (schedule_id, user_id)
        )
        await db.commit()
        return cursor.rowcount > 0


# ════════════════════════════════════════════════════════════════
# UY VAZIFALARI FUNKSIYALARI
# ════════════════════════════════════════════════════════════════

async def add_homework(user_id: int, subject: str, title: str,
                       description: str, deadline: str) -> int:
    """Yangi uy vazifasini qo'shadi. Yangi yozuv ID sini qaytaradi."""
    async with aiosqlite.connect(DATABASE_PATH) as db:
        cursor = await db.execute(
            """INSERT INTO homework (user_id, subject, title, description, deadline)
               VALUES (?, ?, ?, ?, ?)""",
            (user_id, subject, title, description, deadline)
        )
        await db.commit()
        return cursor.lastrowid


async def get_homework(user_id: int, subject: str | None = None,
                       only_pending: bool = False) -> list[dict]:
    """
    Uy vazifalarini qaytaradi.
    subject berilsa — faqat o'sha fanga oid.
    only_pending=True bo'lsa — faqat bajarilmaganlar.
    """
    async with aiosqlite.connect(DATABASE_PATH) as db:
        db.row_factory = aiosqlite.Row
        query = "SELECT * FROM homework WHERE user_id=?"
        params: list = [user_id]

        if subject:
            query += " AND subject=?"
            params.append(subject)
        if only_pending:
            query += " AND is_done=0"

        query += " ORDER BY deadline ASC"
        rows = await db.execute_fetchall(query, params)
        return [dict(r) for r in rows]


async def mark_homework_done(user_id: int, hw_id: int) -> bool:
    """Uy vazifasini bajarilgan deb belgilaydi."""
    async with aiosqlite.connect(DATABASE_PATH) as db:
        cursor = await db.execute(
            "UPDATE homework SET is_done=1 WHERE id=? AND user_id=?",
            (hw_id, user_id)
        )
        await db.commit()
        return cursor.rowcount > 0


async def delete_homework(user_id: int, hw_id: int) -> bool:
    """Uy vazifasini o'chiradi."""
    async with aiosqlite.connect(DATABASE_PATH) as db:
        cursor = await db.execute(
            "DELETE FROM homework WHERE id=? AND user_id=?",
            (hw_id, user_id)
        )
        await db.commit()
        return cursor.rowcount > 0


async def get_homework_stats(user_id: int) -> dict:
    """
    Vazifalar statistikasini qaytaradi:
    jami, bajarilgan, bajarilmagan, muddati o'tgan.
    """
    async with aiosqlite.connect(DATABASE_PATH) as db:
        db.row_factory = aiosqlite.Row
        today = date.today().isoformat()

        total = (await db.execute_fetchall(
            "SELECT COUNT(*) as c FROM homework WHERE user_id=?", (user_id,)))[0]["c"]
        done = (await db.execute_fetchall(
            "SELECT COUNT(*) as c FROM homework WHERE user_id=? AND is_done=1", (user_id,)))[0]["c"]
        overdue = (await db.execute_fetchall(
            "SELECT COUNT(*) as c FROM homework WHERE user_id=? AND is_done=0 AND deadline<?",
            (user_id, today)))[0]["c"]

        return {
            "total": total,
            "done": done,
            "pending": total - done,
            "overdue": overdue,
        }


# ════════════════════════════════════════════════════════════════
# ESLATMALAR FUNKSIYALARI
# ════════════════════════════════════════════════════════════════

async def add_reminder(user_id: int, text: str, remind_at: str) -> int:
    """Yangi eslatma qo'shadi."""
    async with aiosqlite.connect(DATABASE_PATH) as db:
        cursor = await db.execute(
            "INSERT INTO reminders (user_id, text, remind_at) VALUES (?, ?, ?)",
            (user_id, text, remind_at)
        )
        await db.commit()
        return cursor.lastrowid


async def get_pending_reminders(now: str) -> list[dict]:
    """
    Hali yuborilmagan va vaqti kelgan eslatmalarni qaytaradi.
    Scheduler har 30 daqiqada bu funksiyani chaqiradi.
    """
    async with aiosqlite.connect(DATABASE_PATH) as db:
        db.row_factory = aiosqlite.Row
        rows = await db.execute_fetchall(
            "SELECT * FROM reminders WHERE is_sent=0 AND remind_at<=?", (now,)
        )
        return [dict(r) for r in rows]


async def mark_reminder_sent(reminder_id: int) -> None:
    """Eslatmani yuborilgan deb belgilaydi."""
    async with aiosqlite.connect(DATABASE_PATH) as db:
        await db.execute("UPDATE reminders SET is_sent=1 WHERE id=?", (reminder_id,))
        await db.commit()


async def get_user_reminders(user_id: int) -> list[dict]:
    """Foydalanuvchining barcha aktiv eslatmalarini qaytaradi."""
    async with aiosqlite.connect(DATABASE_PATH) as db:
        db.row_factory = aiosqlite.Row
        rows = await db.execute_fetchall(
            "SELECT * FROM reminders WHERE user_id=? AND is_sent=0 ORDER BY remind_at",
            (user_id,)
        )
        return [dict(r) for r in rows]


# ════════════════════════════════════════════════════════════════
# STREAK FUNKSIYALARI
# ════════════════════════════════════════════════════════════════

async def update_streak(user_id: int) -> dict:
    """
    Foydalanuvchi streakini yangilaydi.
    Har kuni kamida 1 vazifa bajarilganda chaqirilishi kerak.
    Joriy va eng yaxshi streakni qaytaradi.
    """
    async with aiosqlite.connect(DATABASE_PATH) as db:
        db.row_factory = aiosqlite.Row
        today = date.today().isoformat()

        row = await db.execute_fetchall(
            "SELECT * FROM streaks WHERE user_id=?", (user_id,)
        )

        if not row:
            # Birinchi marta — streak yaratish
            await db.execute(
                "INSERT INTO streaks (user_id, current_streak, best_streak, last_active) VALUES (?,1,1,?)",
                (user_id, today)
            )
            await db.commit()
            return {"current": 1, "best": 1}

        streak = dict(row[0])
        last = streak["last_active"]

        if last == today:
            # Bugun allaqachon hisoblangan
            return {"current": streak["current_streak"], "best": streak["best_streak"]}

        from datetime import timedelta
        yesterday = (date.today() - timedelta(days=1)).isoformat()

        if last == yesterday:
            # Kecha ham aktiv edi — streak davom etadi
            new_streak = streak["current_streak"] + 1
        else:
            # Bir kun o'tkazib yuborildi — streak qayta boshlanadi
            new_streak = 1

        new_best = max(streak["best_streak"], new_streak)

        await db.execute(
            "UPDATE streaks SET current_streak=?, best_streak=?, last_active=? WHERE user_id=?",
            (new_streak, new_best, today, user_id)
        )
        await db.commit()
        return {"current": new_streak, "best": new_best}


async def get_streak(user_id: int) -> dict:
    """Foydalanuvchi streak ma'lumotlarini qaytaradi."""
    async with aiosqlite.connect(DATABASE_PATH) as db:
        db.row_factory = aiosqlite.Row
        rows = await db.execute_fetchall(
            "SELECT * FROM streaks WHERE user_id=?", (user_id,)
        )
        if not rows:
            return {"current": 0, "best": 0, "last_active": ""}
        return dict(rows[0])


# ════════════════════════════════════════════════════════════════
# POMODORO FUNKSIYALARI
# ════════════════════════════════════════════════════════════════

async def save_pomodoro_session(user_id: int, subject: str, duration: int) -> None:
    """Tugallangan pomodoro sessiyasini saqlaydi."""
    async with aiosqlite.connect(DATABASE_PATH) as db:
        await db.execute(
            "INSERT INTO pomodoro_sessions (user_id, subject, duration) VALUES (?,?,?)",
            (user_id, subject, duration)
        )
        await db.commit()


async def get_pomodoro_stats(user_id: int) -> dict:
    """
    Pomodoro statistikasini qaytaradi:
    jami sessiyalar, jami o'qish vaqti (daqiqada), bugungi sessiyalar.
    """
    async with aiosqlite.connect(DATABASE_PATH) as db:
        db.row_factory = aiosqlite.Row
        today = date.today().isoformat()

        total_sessions = (await db.execute_fetchall(
            "SELECT COUNT(*) as c FROM pomodoro_sessions WHERE user_id=?", (user_id,)))[0]["c"]

        total_minutes = (await db.execute_fetchall(
            "SELECT SUM(duration) as s FROM pomodoro_sessions WHERE user_id=?", (user_id,)))[0]["s"] or 0

        today_sessions = (await db.execute_fetchall(
            "SELECT COUNT(*) as c FROM pomodoro_sessions WHERE user_id=? AND created_at LIKE ?",
            (user_id, f"{today}%")))[0]["c"]

        return {
            "total_sessions": total_sessions,
            "total_minutes": total_minutes,
            "today_sessions": today_sessions,
        }


async def get_all_user_ids() -> list[int]:
    """Barcha foydalanuvchi ID larini qaytaradi (ertalabki xabar uchun)."""
    async with aiosqlite.connect(DATABASE_PATH) as db:
        rows = await db.execute_fetchall("SELECT DISTINCT user_id FROM schedules")
        return [r[0] for r in rows]
