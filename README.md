# AbuStars — Telegram Stars, Gifts & Premium Mini App + Bot

**AbuStars** — Telegram Stars, Gifts, Premium sotish, kunlik bepul pak, keyslar (Oddiy / Oltin / VIP), mini-o'yinlar, ichki pul ishlash va kanalga avtomatik xarid postlarini joylash tizimi (O'zbekcha + Русский).

## Tarkibi
- `backend/` — `FastAPI` REST API + `aiogram 3` Telegram Bot + `SQLite` (`aiosqlite`) + Fragment/TON avtomatik yetkazish moduli + kanalga avto-post.
- `webapp/` — `React + TypeScript + Vite` Telegram Mini App (qora va tillarang dizayn, `Surib to'lang` slider, jonli yetkazish taymeri, pak ruletkasi).

## 1. Sozlash (`.env`)
`backend/.env` faylini ochib quyidagilarni kiriting:
- `BOT_TOKEN` — `@BotFather` dan olingan token
- `ADMIN_IDS` — Admin Telegram ID (masalan: `123456789`)
- `CHANNEL_ID` — Xaridlar avtomatik joylanadigan kanal ID (botni kanalga **Admin** qiling!)
- `WEBAPP_URL` — Mini App joylangan `https://...` domen (Telegram faqat HTTPS qabul qiladi)
- `CARD_NUMBER` va `CARD_HOLDER` — To'lov qabul qiluvchi karta ma'lumotlari
- `DELIVERY_MODE` — Test uchun `demo`, real avtomatik yuborish uchun `fragment` (+ `FRAGMENT_API_URL`, `FRAGMENT_API_KEY`)

## 2. Ishga tushirish
```bash
# 1. Backend kutubxonalarini o'rnatish
cd backend
pip install -r requirements.txt

# 2. Frontendni build qilish (bir marta)
cd ../webapp
npm install
npm run build

# 3. Bot + Mini App serverini ishga tushirish
cd ../backend
python -m app.main
```
Server `http://localhost:8000` da ochiladi (Mini App ham shu manzildan to'g'ridan-to'g'ri xizmat qiladi).
