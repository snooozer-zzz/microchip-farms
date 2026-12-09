"""Weather data from Open-Meteo (free, no API key) plus farm warning rules."""
import requests

GEO_URL = "https://geocoding-api.open-meteo.com/v1/search"
FORECAST_URL = "https://api.open-meteo.com/v1/forecast"

WMO = {0: "Clear", 1: "Mostly clear", 2: "Partly cloudy", 3: "Overcast", 45: "Fog", 48: "Rime fog",
       51: "Light drizzle", 53: "Drizzle", 55: "Heavy drizzle", 61: "Light rain", 63: "Rain",
       65: "Heavy rain", 71: "Light snow", 73: "Snow", 75: "Heavy snow", 80: "Rain showers",
       81: "Heavy showers", 82: "Violent showers", 95: "Thunderstorm", 96: "Thunderstorm, hail",
       99: "Thunderstorm, heavy hail"}

# Thresholds a farmer may want to change.
FROST_C = 2
HEAT_C = 35
HEAVY_RAIN_MM = 25
WIND_KMH = 50
DRY_SPELL_DAYS = 5


def geocode(place: str) -> dict:
    r = requests.get(GEO_URL, params={"name": place, "count": 1}, timeout=10)
    r.raise_for_status()
    results = r.json().get("results")
    if not results:
        raise ValueError(f"Location not found: {place}")
    g = results[0]
    return {"name": f"{g['name']}, {g.get('country', '')}".strip(", "),
            "lat": g["latitude"], "lon": g["longitude"]}


def get_forecast(lat: float, lon: float) -> dict:
    r = requests.get(FORECAST_URL, params={
        "latitude": lat, "longitude": lon, "timezone": "auto", "forecast_days": 7,
        "current": "temperature_2m,relative_humidity_2m,wind_speed_10m,weather_code",
        "daily": "weather_code,temperature_2m_max,temperature_2m_min,precipitation_sum,"
                 "precipitation_probability_max,wind_speed_10m_max",
    }, timeout=10)
    r.raise_for_status()
    return r.json()


def daily_rows(data: dict) -> list[dict]:
    d = data["daily"]
    return [{
        "date": d["time"][i],
        "conditions": WMO.get(d["weather_code"][i], f"Code {d['weather_code'][i]}"),
        "min_c": d["temperature_2m_min"][i],
        "max_c": d["temperature_2m_max"][i],
        "rain_mm": d["precipitation_sum"][i],
        "rain_chance_%": d["precipitation_probability_max"][i],
        "wind_kmh": d["wind_speed_10m_max"][i],
    } for i in range(len(d["time"]))]


WARNING_TEXT_EN = {
    "frost": "Frost risk on {date}: low of {value}°C",
    "heat": "Heat stress on {date}: high of {value}°C",
    "rain": "Heavy rain on {date}: {value} mm (flooding/runoff risk)",
    "wind": "Strong wind on {date}: up to {value} km/h",
    "dry": "Dry spell: little or no rain for the last {value} forecast days",
}


def warning_items(rows: list[dict]) -> list[dict]:
    """Warnings as data: [{"kind", "date", "value"}]. The app translates them."""
    out = []
    dry_run = 0
    for r in rows:
        day = r["date"]
        if r["min_c"] is not None and r["min_c"] <= FROST_C:
            out.append({"kind": "frost", "date": day, "value": r["min_c"]})
        if r["max_c"] is not None and r["max_c"] >= HEAT_C:
            out.append({"kind": "heat", "date": day, "value": r["max_c"]})
        if (r["rain_mm"] or 0) >= HEAVY_RAIN_MM:
            out.append({"kind": "rain", "date": day, "value": r["rain_mm"]})
        if (r["wind_kmh"] or 0) >= WIND_KMH:
            out.append({"kind": "wind", "date": day, "value": r["wind_kmh"]})
        dry_run = dry_run + 1 if (r["rain_mm"] or 0) < 1 else 0
    if dry_run >= DRY_SPELL_DAYS:
        out.append({"kind": "dry", "date": "", "value": dry_run})
    return out


def find_warnings(rows: list[dict]) -> list[str]:
    """Warnings as English sentences (used in AI prompts)."""
    return [WARNING_TEXT_EN[w["kind"]].format(**w) for w in warning_items(rows)]


def summarize(rows: list[dict]) -> str:
    return "\n".join(
        f"{r['date']}: {r['conditions']}, {r['min_c']}-{r['max_c']}°C, "
        f"rain {r['rain_mm']} mm ({r['rain_chance_%']}%), wind {r['wind_kmh']} km/h" for r in rows)
