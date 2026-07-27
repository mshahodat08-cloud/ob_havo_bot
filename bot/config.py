"""Ob-havo Telegram boti — konfiguratsiya."""

import os
from dataclasses import dataclass

from dotenv import load_dotenv

load_dotenv()


@dataclass(frozen=True)
class Settings:
    bot_token: str


def get_settings() -> Settings:
    token = os.getenv("BOT_TOKEN", "").strip()
    if not token:
        raise RuntimeError(
            "BOT_TOKEN topilmadi. .env fayl yarating (.env.example dan nusxa oling)."
        )
    return Settings(bot_token=token)
