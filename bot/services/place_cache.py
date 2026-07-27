"""Vaqtinchalik joylar ro'yxati (inline tanlash uchun)."""

from __future__ import annotations

import secrets
from dataclasses import dataclass


@dataclass(frozen=True)
class CachedPlace:
    name: str
    admin1: str | None
    country: str
    latitude: float
    longitude: float
    timezone: str


_cache: dict[str, list[CachedPlace]] = {}
_MAX_ENTRIES = 500


def store_places(places: list[CachedPlace]) -> str:
    if len(_cache) >= _MAX_ENTRIES:
        _cache.clear()
    token = secrets.token_hex(4)
    _cache[token] = places
    return token


def get_place(token: str, index: int) -> CachedPlace | None:
    places = _cache.get(token)
    if not places or index < 0 or index >= len(places):
        return None
    return places[index]
