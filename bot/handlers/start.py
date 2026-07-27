"""Foydalanuvchi buyruqlari va global qidiruv."""

from aiogram import F, Router
from aiogram.filters import Command, CommandStart
from aiogram.types import Message

from bot.handlers.weather import send_weather_for_query
from bot.keyboards.menus import main_menu_keyboard

router = Router(name="start")

MENU_TEXTS = frozenset({"ℹ️ Yordam"})


@router.message(CommandStart())
async def cmd_start(message: Message) -> None:
    await message.answer(
        "Assalomu alaykum!\n\n"
        "Men <b>Ob-havo</b> botiman. Istagan <b>davlat</b>, <b>shahar</b> yoki "
        "<b>joy</b> nomini yozing — o'sha yerning hozirgi ob-havosini beraman.\n\n"
        "<b>Misollar:</b>\n"
        "• <code>Germaniya</code> yoki <code>Germany</code>\n"
        "• <code>Parij</code> yoki <code>Paris, France</code>\n"
        "• <code>Tokio</code> • <code>New York</code> • <code>Dubai</code>\n\n"
        "Buyruq: /help",
        reply_markup=main_menu_keyboard(),
    )


@router.message(Command("help"))
@router.message(F.text == "ℹ️ Yordam")
async def cmd_help(message: Message) -> None:
    await message.answer(
        "<b>Qanday ishlaydi?</b>\n\n"
        "1. Siz joy nomini yuborasiz (ingliz yoki mahalliy lotincha).\n"
        "2. Bot <b>Open-Meteo Geocoding</b> orqali joyni topadi.\n"
        "3. Agar bir nechta variant bo'lsa — ro'yxatdan tanlaysiz.\n"
        "4. Ob-havo: harorat, namlik, shamol, bosim, yog'in, bulut va boshqalar.\n\n"
        "<b>Maslahat:</b> aniqroq yozing — "
        "<code>London, UK</code>, <code>Samarqand, Uzbekistan</code>.\n\n"
        "<b>Texnologiya:</b> Python, Aiogram 3, asyncio, REST API."
    )


@router.message(F.text & ~F.text.in_(MENU_TEXTS) & ~F.text.startswith("/"))
async def weather_by_text(message: Message) -> None:
    query = (message.text or "").strip()
    if len(query) < 2:
        await message.answer("Kamida 2 ta belgi yozing (masalan: <code>France</code>).")
        return
    if len(query) > 80:
        await message.answer("Juda uzun. Qisqaroq joy nomi yuboring.")
        return

    wait = await message.answer(f"⏳ <b>{query}</b> qidirilmoqda…")
    await send_weather_for_query(wait, query)
