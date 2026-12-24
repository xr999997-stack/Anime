# O‘zbekcha Anime Telegram Bot (aiogram 3 + PostgreSQL)

Python 3.11+, `aiogram 3` va `PostgreSQL` (`asyncpg`) yordamida yaratilgan, to‘liq o‘zbek tilidagi tugmali anime katalog va tomosha boti.

## Asosiy imkoniyatlar

- Doimiy asosiy menyu (`🔎 Anime qidirish`, `📚 Katalog`, `⭐ Sevimlilar`, `▶️ Davom etish`).
- Anime nomi va muqobil nomi bo‘yicha qidiruv.
- Poster, janr, yil, tavsif va fasllarni ko‘rsatuvchi anime sahifasi.
- Qismlar uchun 3 ustunli raqamli tugmalar va sahifalash (`◀️ Oldingi` / `Keyingi ▶️`).
- Rasmiy platforma havolasini ochish yoki ruxsat etilgan Telegram videosini chatga yuborish.
- Oxirgi tanlangan qismni eslab qolish (havola ochilishini tomosha qilingan deb hisoblamaydi).
- Tugmali Admin panel (`➕ Qo'shish`, `✏️ Tahrirlash`, `🗑 O'chirish`) va o‘chirishda tasdiqlash bosqichi.

## 1. O‘rnatish

1. Python 3.11 yoki undan yuqori versiya o‘rnatilganligini tekshiring:
   ```bash
   python --version
   ```
2. Virtual muhit yarating va faollashtiring:
   ```bash
   python -m venv venv
   # Windows:
   venv\Scripts\activate
   # Linux / macOS:
   source venv/bin/activate
   ```
3. Kutubxonalarni o‘rnating:
   ```bash
   pip install -r requirements.txt
   ```
4. `.env.example` faylidan nusxa olib `.env` faylini yarating va o‘z ma’lumotlaringizni kiriting:
   ```bash
   cp .env.example .env
   ```
   - `BOT_TOKEN` — `@BotFather` orqali olingan token.
   - `ADMIN_IDS` — o‘zingizning Telegram ID raqamingiz (uni `@userinfobot` orqali bilishingiz mumkin).
   - `DATABASE_URL` — PostgreSQL ulanish manzili. `.env.example` ichida sirli qiymat yo‘q; `.env` Git tomonidan e’tiborsiz qoldiriladi.

## 2. Botni ishga tushirish

```bash
python main.py
```

Ishga tushirish uchun PostgreSQL serveri mavjud bo‘lishi va `DATABASE_URL` muhit o‘zgaruvchisi sozlanishi kerak.

## 3. Render’da ishga tushirish

Bot Telegram polling’dan foydalangani uchun Render’da **Background Worker** sifatida ishga tushiring; **Web Service** port kutadi va bot uchun mos emas.

`render.yaml` bilan Blueprint yarating yoki Background Worker’ni qo‘lda sozlang:

- Build command: `pip install -r requirements.txt`
- Start command: `python main.py`
- Environment variables: `BOT_TOKEN` (BotFather tokeni), `ADMIN_IDS` (Telegram ID’lar, vergul bilan ajratiladi) va `DATABASE_URL` (Render PostgreSQL ulanish manzili)

Render PostgreSQL bazasini yarating va uning `DATABASE_URL` qiymatini service Environment sozlamasiga kiriting. Bot PostgreSQL’ga ulanganidan so‘ng ma’lumotlar qayta deploy qilinganda ham saqlanadi.

## 4. Katalogga birinchi animeni qo‘shish tartibi

1. Telegram’da botingizni oching va `/start` buyrug‘ini bosing.
2. ID raqamingiz `.env` faylidagi `ADMIN_IDS` ichida bo‘lsa, asosiy menyuda **⚙️ Admin panel** tugmasi ko‘rinadi — uni bosing.
3. **➕ Qo'shish** → **🎬 Anime qo'shish** tugmasini bosing.
4. Bot so‘ragan ma’lumotlarni ketma-ket kiriting:
   - Anime nomi (masalan: `Naruto`)
   - Muqobil nomi (masalan: `Наруто` yoki `O'tkazib yuborish`)
   - Janri (masalan: `Ekshen, Sarguzasht`)
   - Chiqarilgan yili (masalan: `2002`)
   - Qisqa tavsifi
   - Poster rasmi (rasm yuboring yoki `O'tkazib yuborish`)
5. **Fasl qo‘shish:** **⚙️ Admin panel** → **➕ Qo'shish** → **📂 Fasl qo'shish** → animeni tanlang → fasl raqamini (`1`) va nomini kiriting.
6. **Qism qo‘shish:** **⚙️ Admin panel** → **➕ Qo'shish** → **🎞 Qism qo'shish** → anime va faslni tanlang → qism raqamini (`1`), nomini, rasmiy tomosha havolasini (`https://...`) va ixtiyoriy ruxsat etilgan Telegram videosini kiriting.
