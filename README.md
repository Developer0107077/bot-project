# 📚 Study Helper Bot

Talabalar uchun Telegram yordamchi bot — dars jadvali, uy vazifalari,
eslatmalar, Pomodoro timer va streak tracker bir joyda.

---

## 📁 Loyiha tuzilmasi va har bir faylning vazifasi

```
study_helper_bot/
│
├── main.py                    ← Botni ishga tushirish, dispatcher, scheduler
├── config.py                  ← Barcha sozlamalar va konstantalar
├── requirements.txt           ← Kerakli kutubxonalar ro'yxati
├── .env.example               ← BOT_TOKEN namunasi
│
├── database/
│   └── db.py                  ← SQLite bilan barcha amallar 
│
├── handlers/
│   ├── schedule.py            ← Dars jadvali handlerlari
│   ├── homework.py            ← Uy vazifalari handlerlari
│   ├── reminders.py           ← Eslatmalar handlerlari
│   ├── stats.py               ← Statistika, /start, /help
│   ├── pomodoro.py            ← Pomodoro timer handlerlari
│   └── streak.py              ← Streak tracker handlerlari
│
├── keyboards/
│   └── keyboards.py           ← Barcha Telegram tugmalar
│
└── utils/
    └── scheduler.py           ← Avtomatik xabarlar (APScheduler)
```

---

## 📄 Har bir faylning batafsil tavsifi

### `main.py` — Asosiy kirish nuqtasi

Bot ishga tushganda birinchi o'qiladigan fayl.

**Nima qiladi:**
- `Bot` va `Dispatcher` (aiogram) obyektlarini yaratadi
- Barcha handler router'larini ro'yxatga oladi (`dp.include_router`)
- **APScheduler** ni ishga tushiradi — bu kutubxona belgilangan vaqtda
  funksiyalarni avtomatik chaqiradi:
  - Har kuni **07:30** da ertalabki xabar yuboradi
  - Har **30 daqiqada** eslatmalar tekshiriladi
- `dp.start_polling(bot)` — bot Telegram serverini tinglaydi

```python
# Misol: scheduler qanday sozlanadi
scheduler.add_job(
    send_morning_summary,   # chaqiriladigan funksiya
    trigger="cron",         # kunlik vaqt bo'yicha
    hour=7, minute=30,      # soat 07:30
    args=[bot]              # funksiyaga beriladigan argument
)
```

---

### `config.py` — Sozlamalar va konstantalar

Barcha "sozlanishi mumkin" qiymatlar bir joyda.

**Nima saqlaydi:**
- `BOT_TOKEN` — `.env` fayldan o'qiladi (xavfsiz saqlash)
- `DATABASE_PATH` — SQLite fayl nomi
- Pomodoro vaqtlari: `POMODORO_WORK_MINUTES = 25`, `POMODORO_SHORT_BREAK = 5`
- Hafta kunlari O'zbek tilida: `WEEKDAYS = {0: "Dushanba", ...}`
- Fanlar ro'yxati: `DEFAULT_SUBJECTS = ["Matematika", "Fizika", ...]`

**Nima uchun alohida fayl?**
Bir joydan o'zgartirish butun botga ta'sir qiladi.
Masalan, Pomodoro vaqtini 25 dan 30 ga o'zgartirish uchun
faqat `config.py` ni tahrirlash kifoya.

---

### `database/db.py` — Ma'lumotlar bazasi

SQLite bilan **aiosqlite** (asinxron) orqali ishlash.

**Jadvallar (tables):**

| Jadval | Maqsad |
|--------|--------|
| `schedules` | Haftalik dars jadvali |
| `homework` | Uy vazifalari ro'yxati |
| `reminders` | Eslatmalar va ularning vaqti |
| `streaks` | Har bir foydalanuvchi streak ma'lumoti |
| `pomodoro_sessions` | Har bir sessiya tarixi |

**Asosiy funksiyalar:**

```python
# Ma'lumot qo'shish
await add_schedule(user_id, weekday, subject, start_time, end_time)
await add_homework(user_id, subject, title, description, deadline)
await add_reminder(user_id, text, remind_at)

# Ma'lumot o'qish
await get_schedule(user_id, weekday=2)      # Chorshanba darslari
await get_homework(user_id, only_pending=True)  # Bajarilmaganlar
await get_homework_stats(user_id)           # Statistika

# Streak yangilash (vazifa bajarilganda chaqiriladi)
await update_streak(user_id)  # Avtomatik hisoblaydi
```

**`aiosqlite` nima uchun?**
Oddiy `sqlite3` bot blokirovka qilishi mumkin. `aiosqlite` asinxron,
ya'ni bir foydalanuvchi uchun kutayotganda boshqalarga xizmat qiladi.

---

### `handlers/schedule.py` — Dars jadvali

**FSM (Finite State Machine) — holat mashinalari:**

Foydalanuvchi dars qo'shishda bir nechta savolga javob beradi.
Aiogram FSM har bir qadamni "holat" sifatida saqlaydi:

```
[Boshlash] → [Fan tanlash] → [Kun tanlash] → [Boshlanish vaqti]
           → [Tugash vaqti] → [Xona] → [Bazaga saqlash] → [Tugadi]
```

```python
class AddSchedule(StatesGroup):
    subject    = State()   # 1-qadam: fan
    weekday    = State()   # 2-qadam: kun
    start_time = State()   # 3-qadam: boshlanish
    end_time   = State()   # 4-qadam: tugash
    room       = State()   # 5-qadam: xona
```

**Asosiy funksiyalar:**
- `show_today()` — bugungi darslar (`datetime.now().weekday()`)
- `show_week()` — haftalik jadval (kunlarga bo'lib chiqadi)
- `show_delete_list()` — o'chirish uchun ro'yxat

---

### `handlers/homework.py` — Uy vazifalari

Bot eng ko'p funksiyaga ega bo'lgan handler.

**Xususiyatlar:**
- **Fan bo'yicha filtrlash** — faqat matematika vazifalarini ko'rish
- **Muddatni hisoblash** — "3 kun qoldi", "Bugun!", "2 kun o'tgan"
- **Streak integratsiya** — vazifa bajarilganda streak avtomatik yangilanadi
- **Progress foizi** — nechta % bajarilganini ko'rsatadi

```python
# "Bugun nima o'qishim kerak?" — maxsus buyruq
@router.message(F.text.lower().contains("bugun nima"))
async def what_to_study_today(message: Message):
    # Bugungi darslar + yaqin 3 kun ichidagi vazifalar
```

---

### `handlers/reminders.py` — Eslatmalar

Foydalanuvchi vaqt va matn belgilaydi, belgilangan vaqtda xabar keladi.

**Vaqt formati:** `DD.MM.YYYY HH:MM` → ichida `YYYY-MM-DD HH:MM` ga o'giriladi

**Qanday ishlaydi:**
1. Foydalanuvchi eslatma qo'shadi → bazaga yoziladi (`is_sent=0`)
2. Scheduler har 30 daqiqada `get_pending_reminders(now)` chaqiradi
3. Vaqti yetgan eslatmalar yuboriladi va `is_sent=1` bo'ladi

---

### `handlers/stats.py` — Statistika va asosiy komandalar

**`/start`** — bot birinchi marta ochilganda salomlash va menyu

**`/stats` va `📊 Statistika` tugmasi:**
- Vazifalar statistikasi (jami / bajarilgan / qolgan / o'tgan)
- Vizual progress bar: `████████░░ 80%`
- Pomodoro: sessiyalar soni, jami o'qish vaqti (soat:daqiqa)
- Streak: joriy va rekord

```python
def _make_progress_bar(percent: int, length: int = 10) -> str:
    filled = round(percent / 100 * length)
    return "█" * filled + "░" * (length - filled)
```

---

### `handlers/pomodoro.py` — Pomodoro Timer

**Pomodoro texnikasi:** 25 daqiqa o'qish → 5 daqiqa dam → 4 sikldan keyin 15 daqiqa

**Texnik amalga oshirish:**
```python
# Har bir foydalanuvchi uchun alohida asyncio.Task yaratiladi
task = asyncio.create_task(
    _run_pomodoro_session(bot, user_id, chat_id, subject)
)
_active_sessions[user_id] = task

# Ichida asyncio.sleep — botni blokirovka qilmaydi
await asyncio.sleep(POMODORO_WORK_MINUTES * 60)

# To'xtatish — task.cancel() chaqiriladi
task.cancel()  # → CancelledError → "To'xtatildi" xabari
```

**Nima uchun `asyncio.Task`?**
Oddiy `sleep` butun botni "uxlatadi". `Task` esa fon rejimida ishlaydi,
boshqa foydalanuvchilar normal ishlay oladi.

---

### `handlers/streak.py` — Streak Tracker

Har kuni kamida 1 vazifa bajarilganda streak o'sadi.

**Hisoblash mantiqi (`database/db.py` → `update_streak`):**
```python
if last_active == yesterday:
    new_streak = current_streak + 1  # davom etadi
else:
    new_streak = 1                   # qayta boshlanadi
```

**Vizual ko'rsatkich:**
```
🟩🟩🟩🟩🟩⬜⬜  — 5 kunlik streak
```

---

### `keyboards/keyboards.py` — Telegram Tugmalar

Ikki tur tugma:

| Tur | Tavsif | Qachon ishlatiladi |
|-----|--------|-------------------|
| `ReplyKeyboardMarkup` | Pastki tugmalar paneli | Asosiy menyu |
| `InlineKeyboardMarkup` | Xabar ichida tugmalar | Amallar, tanlash |

**Callback data tizimi:**
Har bir inline tugma `callback_data` yuboradi:
```python
InlineKeyboardButton(text="➕ Dars qo'shish", callback_data="sch_add")
# Handler bu datani ushlaydi:
@router.callback_query(F.data == "sch_add")
```

---

### `utils/scheduler.py` — Avtomatik Xabarlar

Ikki funksiya, APScheduler tomonidan chaqiriladi:

**`send_daily_reminders(bot)`** — har 30 daqiqada:
```python
now_str = datetime.now().strftime("%Y-%m-%d %H:%M")
reminders = await get_pending_reminders(now_str)
for reminder in reminders:
    await bot.send_message(reminder["user_id"], ...)
    await mark_reminder_sent(reminder["id"])
```

**`send_morning_summary(bot)`** — har kuni 07:30:
- Bazadagi barcha foydalanuvchilar topiladi
- Har biriga bugungi darslar + shoshilinch vazifalar yuboriladi

---

## 🚀 O'rnatish va ishga tushirish

### 1. Kerakli dasturlar
- Python 3.11+
- pip (Python paket menejeri)

### 2. Botni yaratish
1. Telegram'da **@BotFather** ga boring
2. `/newbot` yozing
3. Bot nomi va username bering
4. **Token** ni nusxalab oling

### 3. Loyihani sozlash

```bash
# 1. Papkaga kiring
cd study_helper_bot

# 2. Virtual muhit yarating (ixtiyoriy, lekin tavsiya etiladi)
python -m venv venv
source venv/bin/activate      # Linux/Mac
venv\Scripts\activate.bat     # Windows

# 3. Kutubxonalarni o'rnating
pip install -r requirements.txt

# 4. .env faylini yarating
cp .env.example .env

# 5. .env faylini oching va tokenni qo'ying
# BOT_TOKEN=1234567890:AAF...
```

### 4. Ishga tushirish

```bash
python main.py
```

Konsol chiqishi:
```
2024-01-01 07:30:00 [INFO] Ma'lumotlar bazasi tayyor ✅
2024-01-01 07:30:00 [INFO] Scheduler ishga tushdi ✅
2024-01-01 07:30:00 [INFO] Bot ishga tushmoqda... 🚀
```

---

## 🤖 Qo'shimcha funksiyalar (asosiy ro'yxatdan tashqari)

| Funksiya | Tavsif |
|----------|--------|
| 📊 **Statistika** | Vazifalar foizi, progress bar, pomodoro vaqti |
| ⏱️ **Pomodoro timer** | 25+5 daqiqali sessiya, 4 sikllik to'liq tsikl |
| 🔥 **Streak tracker** | Kunlik o'qish ketma-ketligi, rekord saqlash |
| 📚 **Fan bo'yicha filter** | Faqat bitta fanning vazifalarini ko'rish |
| ☀️ **Ertalabki xabar** | Har kuni 07:30 da bugungi reja |
| 💬 **"Bugun nima o'qishim kerak?"** | Tabiiy til so'rovi, jadval+vazifa birlashgan javob |

---

## 🛠️ Texnologiyalar

| Texnologiya | Versiya | Maqsad |
|-------------|---------|--------|
| Python | 3.11+ | Asosiy til |
| aiogram | 3.13 | Telegram Bot API |
| aiosqlite | 0.20 | Asinxron SQLite |
| APScheduler | 3.10 | Vaqtlashtirilgan vazifalar |
| python-dotenv | 1.0 | Xavfsiz sozlamalar |

---

## 💡 Kod sifatini ta'minlash

- **Type hints** — barcha funksiyalarda `user_id: int`, `-> list[dict]`
- **Docstring** — har bir fayl va funksiyada O'zbek tilida izoh
- **FSM** — holat mashinalari orqali xavfsiz dialog boshqaruvi
- **Error handling** — scheduler'da `try/except` (foydalanuvchi botni bloklaganida ham ishlaydi)
- **Separation of concerns** — har bir fayl faqat o'z vazifasini bajaradi

---
