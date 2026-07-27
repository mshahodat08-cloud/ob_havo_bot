"""Joy tanlash (inline) va ob-havo javobi."""

from aiogram import F, Router
from aiogram.types import CallbackQuery, Message

from bot.keyboards.menus import places_inline_keyboard
from bot.services.place_cache import get_place
from bot.services.weather_api import (
    AmbiguousLocationError,
    LocationNotFoundError,
    fetch_weather_for_place,
    format_weather_message,
    resolve_weather,
)

router = Router(name="weather")


async def send_weather_for_query(message: Message, query: str) -> None:
    try:
        report = await resolve_weather(query)
        await message.edit_text(format_weather_message(report))
    except AmbiguousLocationError as err:
        await message.edit_text(
            f"🔎 <b>{query}</b> bo'yicha bir nechta joy topildi.\n"
            "Keraklisini tanlang:",
            reply_markup=places_inline_keyboard(err.places),
        )
    except LocationNotFoundError:
        await message.edit_text(
            f"❌ <b>{query}</b> topilmadi.\n\n"
            "Boshqa nom bilan urinib ko'ring:\n"
            "• <code>Turkey</code> • <code>Istanbul</code>\n"
            "• <code>Canada</code> • <code>Toronto, Canada</code>"
        )
    except Exception:
        await message.edit_text(
            "❌ Ma'lumot olinmadi. Internet yoki API vaqtincha ishlamayotgan bo'lishi mumkin."
        )


@router.callback_query(F.data.startswith("sel:"))
async def on_place_selected(callback: CallbackQuery) -> None:
    parts = (callback.data or "").split(":")
    if len(parts) != 3:
        await callback.answer("Noto'g'ri tanlov", show_alert=True)
        return

    _, token, idx_str = parts
    try:
        index = int(idx_str)
    except ValueError:
        await callback.answer("Noto'g'ri tanlov", show_alert=True)
        return

    place = get_place(token, index)
    if not place:
        await callback.answer("Vaqt tugadi, qayta qidiring", show_alert=True)
        return

    await callback.answer("Yuklanmoqda…")
    if callback.message:
        await callback.message.edit_text(
            f"⏳ {place.name}, {place.country} uchun ob-havo olinmoqda…"
        )

    try:
        report = await fetch_weather_for_place(place)
        text = format_weather_message(report)
    except Exception:
        text = "❌ Ob-havo olinmadi. Qayta urinib ko'ring."

    if callback.message:
        await callback.message.edit_text(text)
