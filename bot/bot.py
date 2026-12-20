"""Quiz Battle UZ boti.

Botda faqat asosiy narsalar bor. Yangi funksiyalar, premium va admin panel — ilovada,
shuning uchun bot foydalanuvchini ilovani ochishga/yuklab olishga yo'naltiradi.

Muhit o'zgaruvchilari: BOT_TOKEN, APP_DOWNLOAD_URL (APK, HTTPS), BACKEND_URL, BOT_INTERNAL_SECRET.
Telegram Stars to'lovi: pre_checkout va successful_payment backendga yuboriladi (backend tekshiradi).
"""
import asyncio
import logging
import os

import httpx
from aiogram import Bot, Dispatcher, F
from aiogram.filters import Command, CommandObject
from aiogram.types import (CallbackQuery, InlineKeyboardButton, InlineKeyboardMarkup, Message,
                           PreCheckoutQuery)
from dotenv import load_dotenv

load_dotenv()
BOT_TOKEN = os.getenv("BOT_TOKEN")
APP_URL = os.getenv("APP_DOWNLOAD_URL", "").strip()
BACKEND_URL = os.getenv("BACKEND_URL", "http://backend:8000").rstrip("/")
SECRET = os.getenv("BOT_INTERNAL_SECRET", "")

if not BOT_TOKEN:
    raise SystemExit("BOT_TOKEN topilmadi (.env)")
if not APP_URL.startswith("https://"):
    raise SystemExit("APP_DOWNLOAD_URL https:// bilan boshlanishi kerak (APK havolasi)")

dp = Dispatcher()
log = logging.getLogger("quizbot")


def main_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="Ilovani yuklab olish", url=APP_URL)],
        [InlineKeyboardButton(text="Ilova haqida", callback_data="app")],
        [InlineKeyboardButton(text="Premium", callback_data="premium")],
    ])


def app_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="APK yuklab olish", url=APP_URL)],
        [InlineKeyboardButton(text="Orqaga", callback_data="home")],
    ])


async def backend(path: str, payload: dict) -> dict | None:
    try:
        async with httpx.AsyncClient(timeout=10) as c:
            r = await c.post(f"{BACKEND_URL}/api/v1/internal/bot/{path}",
                             json=payload, headers={"X-Bot-Secret": SECRET})
        return r.json() if r.status_code == 200 else None
    except httpx.HTTPError:
        log.warning("backend %s ishlamadi", path)
        return None


@dp.message(Command("start"))
async def start(message: Message, command: CommandObject) -> None:
    arg = (command.args or "").strip()
    if arg.startswith("login_") and message.from_user:
        u = message.from_user
        ok = await backend("login-confirm", {"code": arg[6:], "telegram_id": u.id,
                                             "first_name": u.first_name or "Player",
                                             "language_code": u.language_code})
        await message.answer(
            "Kirish tasdiqlandi. Ilovaga qaytishingiz mumkin." if ok
            else "Kirish kodi eskirgan. Ilovada qaytadan «Telegram orqali kirish» tugmasini bosing."
        )
        return
    await message.answer(
        "Quiz Battle UZ — maktab fanlari bo'yicha mashq qiling, duelda raqiblar bilan bellashing va reytingda ko'tariling.\n\n"
        "Yangi funksiyalar, duellar va Premium faqat ilovada. Ilovani yuklab oling, so'ng ilovada «Telegram orqali kirish» ni bosing.",
        reply_markup=main_kb(),
    )


@dp.message(Command("app"))
async def app_cmd(message: Message) -> None:
    await message.answer(
        "Ilovani telefoningizga o'rnating: bosh ekranda alohida ilova sifatida ochiladi, "
        "yangi funksiyalar birinchi bo'lib shu yerda chiqadi.",
        reply_markup=app_kb(),
    )


@dp.message(Command("help"))
async def help_(message: Message) -> None:
    await message.answer("Boshlash: /start\nIlova: /app\nPremium: /premium", reply_markup=main_kb())


@dp.callback_query(F.data == "home")
async def cb_home(cb: CallbackQuery) -> None:
    if cb.message:
        await cb.message.edit_text("Asosiy menyu", reply_markup=main_kb())
    await cb.answer()


@dp.callback_query(F.data == "app")
async def cb_app(cb: CallbackQuery) -> None:
    if cb.message:
        await cb.message.edit_text(
            "Ilovani telefoningizga o'rnating. Yangi funksiyalar faqat ilovada chiqadi.", reply_markup=app_kb())
    await cb.answer()


@dp.message(Command("premium"))
async def premium_cmd(message: Message) -> None:
    await message.answer("Premium: reklamasiz va cheksiz mashq. Tariflar va to'lov ilovada.",
                         reply_markup=app_kb())


@dp.callback_query(F.data == "premium")
async def cb_premium(cb: CallbackQuery) -> None:
    if cb.message:
        await cb.message.edit_text(
            "Premium: reklamasiz va cheksiz mashq. Tariflar va to'lov ilovada.",
            reply_markup=app_kb())
    await cb.answer()


# ---------- Telegram Stars to'lovi ----------
@dp.pre_checkout_query()
async def pre_checkout(q: PreCheckoutQuery) -> None:
    res = await backend("payment-check", {"payload": q.invoice_payload, "telegram_id": q.from_user.id,
                                          "charge_id": "pre", "amount": q.total_amount})
    ok = bool(res and res.get("ok"))
    await q.answer(ok=ok, error_message=None if ok else "To'lov topilmadi yoki allaqachon to'langan")


@dp.message(F.successful_payment)
async def paid(message: Message) -> None:
    sp = message.successful_payment
    res = await backend("payment-done", {"payload": sp.invoice_payload, "telegram_id": message.from_user.id,
                                         "charge_id": sp.telegram_payment_charge_id, "amount": sp.total_amount})
    await message.answer("Premium faollashdi. Rahmat!" if res else
                         "To'lov qabul qilindi, lekin faollashtirishda kechikish bor. Birozdan so'ng ilovani oching; "
                         "agar Premium chiqmasa, qo'llab-quvvatlashga yozing.")


@dp.message(F.text)
async def fallback(message: Message) -> None:
    await message.answer("Menyudan tanlang", reply_markup=main_kb())


async def main() -> None:
    logging.basicConfig(level=logging.INFO)
    await dp.start_polling(Bot(BOT_TOKEN))


if __name__ == "__main__":
    asyncio.run(main())
