"""Tashqi API: Open-Meteo — dunyo bo'ylab ob-havo (API kalit shart emas)."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime

import aiohttp

from bot.services.place_cache import CachedPlace

GEOCODING_URL = "https://geocoding-api.open-meteo.com/v1/search"
FORECAST_URL = "https://api.open-meteo.com/v1/forecast"

WEATHER_UZ: dict[int, tuple[str, str]] = {
    0: ("☀️", "Ochiq osmon"),
    1: ("🌤", "Asosan ochiq"),
    2: ("⛅", "Qisman bulutli"),
    3: ("☁️", "Bulutli"),
    45: ("🌫", "Tuman"),
    48: ("🌫", "Qattiq tuman"),
    51: ("🌦", "Yengil yomg'ir"),
    53: ("🌦", "O'rtacha yomg'ir"),
    55: ("🌧", "Kuchli yomg'ir"),
    61: ("🌧", "Yengil yomg'ir"),
    63: ("🌧", "Yomg'ir"),
    65: ("🌧", "Kuchli yomg'ir"),
    71: ("🌨", "Yengil qor"),
    73: ("🌨", "Qor"),
    75: ("❄️", "Kuchli qor"),
    80: ("🌦", "Yengil jala"),
    81: ("🌧", "Jala"),
    82: ("⛈", "Kuchli jala"),
    95: ("⛈", "Momaqaldiroq"),
    96: ("⛈", "Momaqaldiroq va do'l"),
    99: ("⛈", "Kuchli momaqaldiroq va do'l"),
}

WIND_DIRECTIONS_UZ = (
    "Shimol",
    "Shimoli-sharq",
    "Sharq",
    "Janubi-sharq",
    "Janub",
    "Janubi-g'arb",
    "G'arb",
    "Shimoli-g'arb",
)


@dataclass(frozen=True)
class GeoPlace:
    name: str
    admin1: str | None
    country: str
    latitude: float
    longitude: float
    timezone: str
    population: int


@dataclass(frozen=True)
class WeatherReport:
    name: str
    region: str | None
    country: str
    temperature_c: float
    feels_like_c: float
    humidity_percent: int
    wind_kmh: float
    wind_direction_deg: int
    pressure_hpa: float
    precipitation_mm: float
    cloud_cover_percent: int
    weather_code: int
    is_day: bool
    temp_min_c: float
    temp_max_c: float
    observed_at: datetime


class LocationNotFoundError(ValueError):
    pass


class AmbiguousLocationError(Exception):
    def __init__(self, places: list[GeoPlace], query: str) -> None:
        self.places = places
        self.query = query
        super().__init__(query)


def parse_user_query(raw: str) -> tuple[str, str | None]:
    text = " ".join(raw.split())
    if "," in text:
        left, right = text.split(",", 1)
        name = left.strip()
        hint = right.strip() or None
        return name, hint
    return text, None


async def resolve_weather(raw_query: str) -> WeatherReport:
    places = await search_places(raw_query)
    if len(places) == 1:
        return await fetch_weather_for_place(places[0])
    if _should_auto_pick(places):
        return await fetch_weather_for_place(places[0])
    raise AmbiguousLocationError(places[:5], raw_query)


async def fetch_weather_for_place(place: GeoPlace | CachedPlace) -> WeatherReport:
    return await _fetch_forecast(
        latitude=place.latitude,
        longitude=place.longitude,
        name=place.name,
        admin1=getattr(place, "admin1", None),
        country=place.country,
        timezone=place.timezone,
    )


async def search_places(raw_query: str, limit: int = 10) -> list[GeoPlace]:
    name_part, country_hint = parse_user_query(raw_query)
    if len(name_part) < 2:
        raise LocationNotFoundError("Qidiruv juda qisqa")

    params = {
        "name": name_part,
        "count": limit,
        "language": "en",
        "format": "json",
    }
    async with aiohttp.ClientSession() as session:
        async with session.get(GEOCODING_URL, params=params, timeout=30) as resp:
            resp.raise_for_status()
            payload = await resp.json()

    results = payload.get("results") or []
    if not results:
        raise LocationNotFoundError(name_part)

    places = [_to_geo_place(item) for item in results]
    places = _apply_country_hint(places, country_hint)
    places = _apply_country_name_query(places, name_part, country_hint)
    places.sort(key=lambda p: p.population, reverse=True)

    if not places:
        raise LocationNotFoundError(name_part)

    return places


def place_label(place: GeoPlace | CachedPlace) -> str:
    parts = [place.name]
    admin1 = getattr(place, "admin1", None)
    if admin1 and admin1 != place.name:
        parts.append(admin1)
    parts.append(place.country)
    return ", ".join(parts)


def format_weather_message(report: WeatherReport) -> str:
    emoji, description = WEATHER_UZ.get(report.weather_code, ("🌡", "Noma'lum"))
    time_str = report.observed_at.strftime("%d.%m.%Y %H:%M")
    day_night = "Kunduzi" if report.is_day else "Tunda"
    wind_dir = _wind_direction_uz(report.wind_direction_deg)
    location = report.name
    if report.region and report.region != report.name:
        location = f"{report.name}, {report.region}"

    return (
        f"{emoji} <b>{location}</b>\n"
        f"🌍 {report.country}\n\n"
        f"🌡 Harorat: <b>{_fmt_num(report.temperature_c)}°C</b>\n"
        f"🤔 Hiss qilinadi: <b>{_fmt_num(report.feels_like_c)}°C</b>\n"
        f"📉 Bugun min: <b>{_fmt_num(report.temp_min_c)}°C</b>\n"
        f"📈 Bugun max: <b>{_fmt_num(report.temp_max_c)}°C</b>\n"
        f"💧 Namlik: <b>{report.humidity_percent}%</b>\n"
        f"💨 Shamol: <b>{_fmt_num(report.wind_kmh)} km/soat</b> ({wind_dir})\n"
        f"🧭 Bosim: <b>{_fmt_num(report.pressure_hpa)} hPa</b>\n"
        f"🌧 Yog'ingarchilik: <b>{_fmt_num(report.precipitation_mm)} mm</b>\n"
        f"☁️ Bulut: <b>{report.cloud_cover_percent}%</b>\n"
        f"📝 Holat: <b>{description}</b>\n"
        f"🌓 {day_night}\n\n"
        f"🕐 Mahalliy vaqt: {time_str}\n"
        f"<i>Manba: Open-Meteo API</i>"
    )


def _to_geo_place(item: dict) -> GeoPlace:
    return GeoPlace(
        name=str(item.get("name", "?")),
        admin1=item.get("admin1"),
        country=str(item.get("country", "?")),
        latitude=float(item["latitude"]),
        longitude=float(item["longitude"]),
        timezone=str(item.get("timezone", "UTC")),
        population=int(item.get("population") or 0),
    )


def _apply_country_hint(places: list[GeoPlace], hint: str | None) -> list[GeoPlace]:
    if not hint:
        return places
    hint_l = hint.casefold()
    filtered = [
        p
        for p in places
        if hint_l in p.country.casefold() or hint_l in (p.admin1 or "").casefold()
    ]
    return filtered or places


def _apply_country_name_query(
    places: list[GeoPlace], name_part: str, country_hint: str | None
) -> list[GeoPlace]:
    if country_hint:
        return places
    query = name_part.casefold()
    by_country = [p for p in places if p.country.casefold() == query]
    if by_country:
        return by_country
    by_name_country = [
        p for p in places if p.name.casefold() == query and p.population >= 100_000
    ]
    if by_name_country:
        return by_name_country
    return places


def _should_auto_pick(places: list[GeoPlace]) -> bool:
    if len(places) < 2:
        return True
    top, second = places[0], places[1]
    if top.population == 0:
        return True
    if second.population == 0:
        return True
    return top.population >= second.population * 3


async def _fetch_forecast(
    latitude: float,
    longitude: float,
    name: str,
    admin1: str | None,
    country: str,
    timezone: str,
) -> WeatherReport:
    params = {
        "latitude": latitude,
        "longitude": longitude,
        "current": (
            "temperature_2m,relative_humidity_2m,apparent_temperature,"
            "weather_code,wind_speed_10m,wind_direction_10m,surface_pressure,"
            "precipitation,cloud_cover,is_day"
        ),
        "daily": "temperature_2m_max,temperature_2m_min",
        "timezone": timezone,
        "wind_speed_unit": "kmh",
    }
    async with aiohttp.ClientSession() as session:
        async with session.get(FORECAST_URL, params=params, timeout=30) as resp:
            resp.raise_for_status()
            payload = await resp.json()

    current = payload["current"]
    daily = payload["daily"]
    observed = datetime.fromisoformat(current["time"])

    return WeatherReport(
        name=name,
        region=admin1,
        country=country,
        temperature_c=float(current["temperature_2m"]),
        feels_like_c=float(current["apparent_temperature"]),
        humidity_percent=int(current["relative_humidity_2m"]),
        wind_kmh=float(current["wind_speed_10m"]),
        wind_direction_deg=int(current["wind_direction_10m"]),
        pressure_hpa=float(current["surface_pressure"]),
        precipitation_mm=float(current["precipitation"]),
        cloud_cover_percent=int(current["cloud_cover"]),
        weather_code=int(current["weather_code"]),
        is_day=bool(current["is_day"]),
        temp_min_c=float(daily["temperature_2m_min"][0]),
        temp_max_c=float(daily["temperature_2m_max"][0]),
        observed_at=observed,
    )


def _wind_direction_uz(degrees: int) -> str:
    idx = round(degrees / 45) % 8
    return WIND_DIRECTIONS_UZ[idx]


def _fmt_num(value: float) -> str:
    rounded = round(value)
    if abs(value - rounded) < 0.05:
        return str(rounded)
    return f"{value:.1f}"
