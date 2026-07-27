"""Klaviaturalar."""

from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup, KeyboardButton, ReplyKeyboardMarkup

from bot.services.place_cache import CachedPlace, store_places
from bot.services.weather_api import GeoPlace, place_label


def main_menu_keyboard() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[[KeyboardButton(text="ℹ️ Yordam")]],
        resize_keyboard=True,
        input_field_placeholder="Davlat, shahar yoki joy nomini yozing…",
    )


def places_inline_keyboard(places: list[GeoPlace]) -> InlineKeyboardMarkup:
    cached = [
        CachedPlace(
            name=p.name,
            admin1=p.admin1,
            country=p.country,
            latitude=p.latitude,
            longitude=p.longitude,
            timezone=p.timezone,
        )
        for p in places
    ]
    token = store_places(cached)

    rows = [
        [
            InlineKeyboardButton(
                text=place_label(p)[:60],
                callback_data=f"sel:{token}:{idx}",
            )
        ]
        for idx, p in enumerate(places)
    ]
    return InlineKeyboardMarkup(inline_keyboard=rows)
