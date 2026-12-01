"""
Deterministic Vedic Astronomical & Panchangam Engine.

Strictly handles all planetary math using Swiss Ephemeris (pyswisseph) with
Sidereal Zodiac (Lahiri Ayanamsa) and Whole Sign houses. The LLM layer NEVER
performs astronomical calculations; it only translates the structured facts
computed here into plain-language guidance.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from datetime import date, datetime, time, timedelta, timezone
from functools import lru_cache
from typing import Any
from zoneinfo import ZoneInfo

import swisseph as swe
from geopy.exc import GeocoderServiceError, GeocoderTimedOut
from geopy.geocoders import Nominatim
from timezonefinder import TimezoneFinder

# Configure Sidereal Zodiac: Lahiri (Chitrapaksha) Ayanamsa
swe.set_sid_mode(swe.SIDM_LAHIRI)

RASHIS = [
    ("Mesha", "Aries"),
    ("Vrishabha", "Taurus"),
    ("Mithuna", "Gemini"),
    ("Karka", "Cancer"),
    ("Simha", "Leo"),
    ("Kanya", "Virgo"),
    ("Tula", "Libra"),
    ("Vrishchika", "Scorpio"),
    ("Dhanu", "Sagittarius"),
    ("Makara", "Capricorn"),
    ("Kumbha", "Aquarius"),
    ("Meena", "Pisces"),
]

NAKSHATRAS = [
    "Ashwini",
    "Bharani",
    "Krittika",
    "Rohini",
    "Mrigashira",
    "Ardra",
    "Punarvasu",
    "Pushya",
    "Ashlesha",
    "Magha",
    "Purva Phalguni",
    "Uttara Phalguni",
    "Hasta",
    "Chitra",
    "Swati",
    "Vishakha",
    "Anuradha",
    "Jyeshtha",
    "Mula",
    "Purva Ashadha",
    "Uttara Ashadha",
    "Shravana",
    "Dhanishta",
    "Shatabhisha",
    "Purva Bhadrapada",
    "Uttara Bhadrapada",
    "Revati",
]

TITHI_NAMES = [
    "Pratipada",
    "Dwitiya",
    "Tritiya",
    "Chaturthi",
    "Panchami",
    "Shashthi",
    "Saptami",
    "Ashtami",
    "Navami",
    "Dashami",
    "Ekadashi",
    "Dwadashi",
    "Trayodashi",
    "Chaturdashi",
    "Purnima",
]

# Daytime 8-part indices (0-based, Mon=0 .. Sun=6)
RAHU_KALAM_PART = {0: 1, 1: 6, 2: 4, 3: 5, 4: 3, 5: 2, 6: 7}
YAMAGANDAM_PART = {0: 3, 1: 2, 2: 1, 3: 0, 4: 6, 5: 5, 6: 4}
GULIKA_KALAM_PART = {0: 5, 1: 4, 2: 3, 3: 2, 4: 1, 5: 0, 6: 6}

# Classical favorable Nakshatras by common everyday goal
GOAL_FAVORABLE_NAKSHATRAS: dict[str, set[str]] = {
    "vehicle": {
        "Ashwini", "Rohini", "Punarvasu", "Pushya", "Hasta",
        "Chitra", "Swati", "Shravana", "Dhanishta", "Shatabhisha", "Revati",
    },
    "housewarming": {
        "Rohini", "Mrigashira", "Uttara Phalguni", "Chitra", "Anuradha",
        "Uttara Ashadha", "Dhanishta", "Uttara Bhadrapada", "Revati",
    },
    "contract": {
        "Ashwini", "Rohini", "Mrigashira", "Punarvasu", "Pushya",
        "Uttara Phalguni", "Hasta", "Chitra", "Swati", "Anuradha",
        "Uttara Ashadha", "Shravana", "Uttara Bhadrapada", "Revati",
    },
    "project": {
        "Ashwini", "Rohini", "Mrigashira", "Punarvasu", "Pushya",
        "Hasta", "Swati", "Anuradha", "Shravana", "Dhanishta", "Revati",
    },
    "career": {
        "Ashwini", "Rohini", "Punarvasu", "Pushya", "Uttara Phalguni",
        "Hasta", "Swati", "Anuradha", "Uttara Ashadha", "Shravana", "Revati",
    },
}

AUSPICIOUS_TITHIS = {2, 3, 5, 7, 10, 11, 12, 13}
RIKTA_TITHIS = {4, 9, 14}

# Instant offline lookup for common cities (also avoids Nominatim rate-limits)
KNOWN_CITIES: dict[str, tuple[str, float, float, str]] = {
    "hyderabad": ("Hyderabad, India", 17.3850, 78.4867, "Asia/Kolkata"),
    "bengaluru": ("Bengaluru, India", 12.9716, 77.5946, "Asia/Kolkata"),
    "bangalore": ("Bengaluru, India", 12.9716, 77.5946, "Asia/Kolkata"),
    "chennai": ("Chennai, India", 13.0827, 80.2707, "Asia/Kolkata"),
    "mumbai": ("Mumbai, India", 19.0760, 72.8777, "Asia/Kolkata"),
    "delhi": ("New Delhi, India", 28.6139, 77.2090, "Asia/Kolkata"),
    "new delhi": ("New Delhi, India", 28.6139, 77.2090, "Asia/Kolkata"),
    "kolkata": ("Kolkata, India", 22.5726, 88.3639, "Asia/Kolkata"),
    "pune": ("Pune, India", 18.5204, 73.8567, "Asia/Kolkata"),
    "ahmedabad": ("Ahmedabad, India", 23.0225, 72.5714, "Asia/Kolkata"),
    "vijayawada": ("Vijayawada, India", 16.5062, 80.6480, "Asia/Kolkata"),
    "visakhapatnam": ("Visakhapatnam, India", 17.6868, 83.2185, "Asia/Kolkata"),
    "tirupati": ("Tirupati, India", 13.6288, 79.4192, "Asia/Kolkata"),
    "kochi": ("Kochi, India", 9.9312, 76.2673, "Asia/Kolkata"),
    "thiruvananthapuram": ("Thiruvananthapuram, India", 8.5241, 76.9366, "Asia/Kolkata"),
    "mysuru": ("Mysuru, India", 12.2958, 76.6394, "Asia/Kolkata"),
    "mysore": ("Mysuru, India", 12.2958, 76.6394, "Asia/Kolkata"),
    "coimbatore": ("Coimbatore, India", 11.0168, 76.9558, "Asia/Kolkata"),
    "madurai": ("Madurai, India", 9.9252, 78.1198, "Asia/Kolkata"),
    "jaipur": ("Jaipur, India", 26.9124, 75.7873, "Asia/Kolkata"),
    "dallas": ("Dallas, TX, USA", 32.7767, -96.7970, "America/Chicago"),
    "austin": ("Austin, TX, USA", 30.2672, -97.7431, "America/Chicago"),
    "houston": ("Houston, TX, USA", 29.7604, -95.3698, "America/Chicago"),
    "chicago": ("Chicago, IL, USA", 41.8781, -87.6298, "America/Chicago"),
    "new york": ("New York, NY, USA", 40.7128, -74.0060, "America/New_York"),
    "san francisco": ("San Francisco, CA, USA", 37.7749, -122.4194, "America/Los_Angeles"),
    "san jose": ("San Jose, CA, USA", 37.3382, -121.8863, "America/Los_Angeles"),
    "seattle": ("Seattle, WA, USA", 47.6062, -122.3321, "America/Los_Angeles"),
    "los angeles": ("Los Angeles, CA, USA", 34.0522, -118.2437, "America/Los_Angeles"),
    "london": ("London, UK", 51.5072, -0.1276, "Europe/London"),
    "toronto": ("Toronto, Canada", 43.6532, -79.3832, "America/Toronto"),
    "dubai": ("Dubai, UAE", 25.2048, 55.2708, "Asia/Dubai"),
    "singapore": ("Singapore", 1.3521, 103.8198, "Asia/Singapore"),
    "sydney": ("Sydney, Australia", -33.8688, 151.2093, "Australia/Sydney"),
}

_tf = TimezoneFinder()
_geocoder = Nominatim(user_agent="vedic-astrology-plain-language-guide/1.0")


@dataclass(frozen=True)
class GeoLocation:
    display_name: str
    latitude: float
    longitude: float
    timezone_name: str


@lru_cache(maxsize=256)
def resolve_city(city_name: str) -> GeoLocation:
    """Resolve a city string into latitude, longitude, and IANA timezone."""
    cleaned = city_name.strip()
    if not cleaned:
        raise ValueError("Please provide a valid city name.")

    key = cleaned.lower().split(",")[0].strip()
    if cleaned.lower() in KNOWN_CITIES:
        name, lat, lon, tz = KNOWN_CITIES[cleaned.lower()]
        return GeoLocation(name, lat, lon, tz)
    if key in KNOWN_CITIES:
        name, lat, lon, tz = KNOWN_CITIES[key]
        return GeoLocation(name, lat, lon, tz)

    try:
        loc = _geocoder.geocode(cleaned, timeout=6)
    except (GeocoderTimedOut, GeocoderServiceError) as exc:
        raise ValueError(
            f"Could not look up '{cleaned}' right now. Try a major nearby city (e.g., Hyderabad, Bengaluru, Dallas)."
        ) from exc

    if loc is None:
        raise ValueError(
            f"City '{cleaned}' was not found. Please check the spelling or include the country (e.g., 'Austin, USA')."
        )

    tz_name = _tf.timezone_at(lng=loc.longitude, lat=loc.latitude) or "UTC"
    return GeoLocation(
        display_name=loc.address.split(",")[0].strip() or cleaned,
        latitude=float(loc.latitude),
        longitude=float(loc.longitude),
        timezone_name=tz_name,
    )


def _datetime_to_jd_ut(dt: datetime) -> float:
    """Convert an aware datetime to Julian Day in Universal Time."""
    dt_utc = dt.astimezone(timezone.utc)
    hour_float = (
        dt_utc.hour
        + dt_utc.minute / 60.0
        + dt_utc.second / 3600.0
        + dt_utc.microsecond / 3_600_000_000.0
    )
    return float(swe.julday(dt_utc.year, dt_utc.month, dt_utc.day, hour_float))


def _jd_ut_to_local_dt(jd_ut: float, tz: ZoneInfo) -> datetime:
    """Convert Julian Day (UT) to an aware local datetime."""
    year, month, day, hour_float = swe.revjul(jd_ut)
    hours = int(hour_float)
    rem = (hour_float - hours) * 60.0
    minutes = int(rem)
    seconds = int(round((rem - minutes) * 60.0))
    if seconds >= 60:
        seconds = 0
        minutes += 1
    if minutes >= 60:
        minutes = 0
        hours += 1
    base = datetime(year, month, day, tzinfo=timezone.utc) + timedelta(
        hours=hours, minutes=minutes, seconds=seconds
    )
    return base.astimezone(tz)


def _calc_sidereal_longitude(jd_ut: float, body: int) -> float:
    """Calculate Sidereal (Lahiri) ecliptic longitude in degrees [0, 360)."""
    for ephe_flag in (swe.FLG_SWIEPH, swe.FLG_MOSEPH):
        try:
            res = swe.calc_ut(jd_ut, body, ephe_flag | swe.FLG_SIDEREAL)
            values = res[0]
            return float(values[0]) % 360.0
        except Exception:
            continue
    raise RuntimeError(f"Swiss Ephemeris failed to calculate body {body}.")


def _calc_sidereal_ascendant(jd_ut: float, lat: float, lon: float) -> float:
    """Calculate Sidereal (Lahiri) Ascendant (Lagna) longitude in degrees."""
    _, ascmc = swe.houses(jd_ut, lat, lon, b"W")
    ayanamsa = swe.get_ayanamsa_ut(jd_ut)
    return (float(ascmc[0]) - float(ayanamsa)) % 360.0


def _noaa_sunrise_sunset(local_day: date, lat: float, lon: float, tz: ZoneInfo) -> tuple[datetime, datetime]:
    """Deterministic solar altitude fallback for sunrise/sunset if Swiss Ephemeris rise_trans fails."""
    n = local_day.timetuple().tm_yday
    lat_rad = math.radians(lat)
    decl = math.radians(23.44) * math.sin(math.radians((360.0 / 365.0) * (n - 81)))
    zenith = math.radians(90.833)
    cos_h = (math.cos(zenith) - math.sin(lat_rad) * math.sin(decl)) / (
        math.cos(lat_rad) * math.cos(decl)
    )
    cos_h = max(-0.98, min(0.98, cos_h))
    half_day_hours = math.degrees(math.acos(cos_h)) / 15.0

    # Approximate equation of time in minutes
    b = math.radians((360.0 / 365.0) * (n - 81))
    eot_min = 9.87 * math.sin(2 * b) - 7.53 * math.cos(b) - 1.5 * math.sin(b)

    noon_utc_hours = 12.0 - (lon / 15.0) - (eot_min / 60.0)
    rise_utc = datetime(local_day.year, local_day.month, local_day.day, tzinfo=timezone.utc) + timedelta(
        hours=noon_utc_hours - half_day_hours
    )
    set_utc = datetime(local_day.year, local_day.month, local_day.day, tzinfo=timezone.utc) + timedelta(
        hours=noon_utc_hours + half_day_hours
    )
    return rise_utc.astimezone(tz), set_utc.astimezone(tz)


def compute_sunrise_sunset(local_day: date, loc: GeoLocation) -> tuple[datetime, datetime]:
    """Compute local sunrise and sunset for a given date and GeoLocation."""
    tz = ZoneInfo(loc.timezone_name)
    start_local = datetime.combine(local_day, time(0, 1), tzinfo=tz)
    jd_start = _datetime_to_jd_ut(start_local)
    geopos = (loc.longitude, loc.latitude, 0.0)

    for ephe_flag in (swe.FLG_SWIEPH, swe.FLG_MOSEPH):
        try:
            rise_res = swe.rise_trans(
                jd_start,
                swe.SUN,
                swe.CALC_RISE | swe.BIT_DISC_CENTER,
                geopos,
                0.0,
                0.0,
                ephe_flag,
            )
            rise_jd = float(rise_res[1][0])
            set_res = swe.rise_trans(
                rise_jd,
                swe.SUN,
                swe.CALC_SET | swe.BIT_DISC_CENTER,
                geopos,
                0.0,
                0.0,
                ephe_flag,
            )
            set_jd = float(set_res[1][0])
            sunrise = _jd_ut_to_local_dt(rise_jd, tz)
            sunset = _jd_ut_to_local_dt(set_jd, tz)
            if sunset > sunrise:
                return sunrise, sunset
        except Exception:
            continue

    return _noaa_sunrise_sunset(local_day, loc.latitude, loc.longitude, tz)


def _format_clock(dt: datetime) -> str:
    """Format local time cleanly like '9:15 AM'."""
    hour = dt.hour % 12 or 12
    ampm = "AM" if dt.hour < 12 else "PM"
    return f"{hour}:{dt.minute:02d} {ampm}"


def _format_date_label(d: date) -> str:
    """Format date cleanly like 'Thu, Dec 4'."""
    return f"{d.strftime('%a, %b')} {d.day}"


def _ordinal(n: int) -> str:
    if 11 <= (n % 100) <= 13:
        return f"{n}th"
    return f"{n}{ {1: 'st', 2: 'nd', 3: 'rd'}.get(n % 10, 'th') }"


def _format_range(start: datetime, end: datetime) -> str:
    return f"{_format_clock(start)} – {_format_clock(end)}"


def compute_panchangam(dt_local: datetime, loc: GeoLocation) -> dict[str, Any]:
    """Compute core Sidereal Vedic Panchangam elements for a local date/time."""
    jd_ut = _datetime_to_jd_ut(dt_local)
    sun_lon = _calc_sidereal_longitude(jd_ut, swe.SUN)
    moon_lon = _calc_sidereal_longitude(jd_ut, swe.MOON)

    moon_sign_idx = int(moon_lon // 30) % 12
    sun_sign_idx = int(sun_lon // 30) % 12

    # Nakshatra (27 divisions of 13°20') and Pada (4 divisions of 3°20')
    nak_span = 360.0 / 27.0
    nak_idx = int(moon_lon // nak_span) % 27
    pada = int(((moon_lon % nak_span) / (nak_span / 4.0))) + 1

    # Tithi (30 divisions of 12° between Moon and Sun)
    diff = (moon_lon - sun_lon) % 360.0
    tithi_num = int(diff // 12.0) + 1  # 1..30
    if tithi_num <= 15:
        paksha = "Shukla Paksha"
        tithi_in_paksha = tithi_num
        tithi_name = TITHI_NAMES[tithi_in_paksha - 1]
    else:
        paksha = "Krishna Paksha"
        tithi_in_paksha = tithi_num - 15
        tithi_name = "Amavasya" if tithi_num == 30 else TITHI_NAMES[tithi_in_paksha - 1]

    # Sunrise / Sunset & Daytime Muhurta Segments
    sunrise, sunset = compute_sunrise_sunset(dt_local.date(), loc)
    day_duration = sunset - sunrise
    segment = day_duration / 8
    wd = dt_local.weekday()  # Mon=0 .. Sun=6

    def _part_bounds(part_idx: int) -> tuple[datetime, datetime]:
        return sunrise + segment * part_idx, sunrise + segment * (part_idx + 1)

    rahu_start, rahu_end = _part_bounds(RAHU_KALAM_PART[wd])
    yama_start, yama_end = _part_bounds(YAMAGANDAM_PART[wd])
    gulika_start, gulika_end = _part_bounds(GULIKA_KALAM_PART[wd])

    midday = sunrise + day_duration / 2
    abhijit_half = day_duration / 30  # total duration = 1/15th of daytime (~48 min)
    abhijit_start = midday - abhijit_half
    abhijit_end = midday + abhijit_half

    return {
        "date": dt_local.date().isoformat(),
        "date_label": _format_date_label(dt_local.date()),
        "weekday": dt_local.strftime("%A"),
        "moon_sign_sanskrit": RASHIS[moon_sign_idx][0],
        "moon_sign_english": RASHIS[moon_sign_idx][1],
        "moon_sign_index": moon_sign_idx,
        "sun_sign_sanskrit": RASHIS[sun_sign_idx][0],
        "sun_sign_english": RASHIS[sun_sign_idx][1],
        "nakshatra": NAKSHATRAS[nak_idx],
        "nakshatra_index": nak_idx,
        "pada": pada,
        "paksha": paksha,
        "tithi_number": tithi_num,
        "tithi_in_paksha": tithi_in_paksha,
        "tithi_name": tithi_name,
        "sunrise": sunrise,
        "sunset": sunset,
        "sunrise_label": _format_clock(sunrise),
        "sunset_label": _format_clock(sunset),
        "rahu_kalam": (rahu_start, rahu_end),
        "rahu_kalam_label": _format_range(rahu_start, rahu_end),
        "yamagandam": (yama_start, yama_end),
        "yamagandam_label": _format_range(yama_start, yama_end),
        "gulika_kalam": (gulika_start, gulika_end),
        "gulika_kalam_label": _format_range(gulika_start, gulika_end),
        "abhijit_muhurta": (abhijit_start, abhijit_end),
        "abhijit_muhurta_label": _format_range(abhijit_start, abhijit_end),
    }


def _subtract_intervals(
    base: tuple[datetime, datetime],
    blocked: list[tuple[datetime, datetime]],
    buffer_minutes: int = 5,
) -> list[tuple[datetime, datetime]]:
    """Subtract blocked time ranges (with a safety buffer) from a base interval."""
    intervals = [base]
    buf = timedelta(minutes=buffer_minutes)
    for b_start, b_end in blocked:
        bs, be = b_start - buf, b_end + buf
        updated: list[tuple[datetime, datetime]] = []
        for s, e in intervals:
            if be <= s or bs >= e:
                updated.append((s, e))
            else:
                if bs > s:
                    updated.append((s, bs))
                if be < e:
                    updated.append((be, e))
        intervals = updated
    return intervals


def _classify_goal(goal: str) -> str:
    g = goal.lower()
    if any(k in g for k in ("vehicle", "car", "bike", "auto", "scooter")):
        return "vehicle"
    if any(k in g for k in ("house", "home", "griha", "property", "move", "flat")):
        return "housewarming"
    if any(k in g for k in ("contract", "sign", "agreement", "deal", "paperwork")):
        return "contract"
    if any(k in g for k in ("job", "interview", "career", "offer", "promotion")):
        return "career"
    return "project"


def _pick_best_clean_slot(panchang: dict[str, Any]) -> tuple[datetime, datetime] | None:
    """Return the best daytime slot strictly free of Rahu Kalam, Yamagandam, and Gulika Kalam."""
    sunrise: datetime = panchang["sunrise"]
    sunset: datetime = panchang["sunset"]
    base = (sunrise + timedelta(minutes=25), sunset - timedelta(minutes=25))
    blocked = [
        panchang["rahu_kalam"],
        panchang["yamagandam"],
        panchang["gulika_kalam"],
    ]
    clean_slots = _subtract_intervals(base, blocked, buffer_minutes=5)
    # Keep slots at least 60 minutes long
    viable = [(s, e) for s, e in clean_slots if (e - s) >= timedelta(minutes=60)]
    if not viable:
        return None

    # Prefer a morning/late-morning window (before 1:00 PM) when available
    morning_slots = [slot for slot in viable if slot[0].hour < 12]
    chosen_start, chosen_end = max(
        morning_slots if morning_slots else viable,
        key=lambda slot: (slot[1] - slot[0]),
    )

    # Cap practical display window to ~2 hours 15 minutes
    max_len = timedelta(hours=2, minutes=15)
    if (chosen_end - chosen_start) > max_len:
        chosen_end = chosen_start + max_len

    # Round start/end cleanly to nearest 5 minutes inside the safe bounds
    def _round_up_5(dt: datetime) -> datetime:
        rem = dt.minute % 5
        return dt.replace(second=0, microsecond=0) + timedelta(minutes=(5 - rem) if rem else 0)

    def _round_down_5(dt: datetime) -> datetime:
        rem = dt.minute % 5
        return dt.replace(second=0, microsecond=0) - timedelta(minutes=rem)

    s_clean = _round_up_5(chosen_start)
    e_clean = _round_down_5(chosen_end)
    if e_clean <= s_clean + timedelta(minutes=30):
        return chosen_start, chosen_end
    return s_clean, e_clean


def scan_muhurtham(goal: str, city: str, days: int = 14) -> dict[str, Any]:
    """
    Scan the next 7-14 days for a city and goal, strictly filtering out
    Rahu Kalam, Yamagandam, and Gulika Kalam, and return the top 3 clean windows.
    """
    loc = resolve_city(city)
    tz = ZoneInfo(loc.timezone_name)
    scan_days = max(3, min(30, int(days)))
    goal_key = _classify_goal(goal)
    favorable_naks = GOAL_FAVORABLE_NAKSHATRAS[goal_key]

    today_local = datetime.now(tz).date()
    scored_days: list[dict[str, Any]] = []
    avoid_pool: list[dict[str, Any]] = []

    for offset in range(1, scan_days + 1):
        target_day = today_local + timedelta(days=offset)
        # Evaluate Panchangam at 9:30 AM local time (representative daytime moment)
        sample_dt = datetime.combine(target_day, time(9, 30), tzinfo=tz)
        p = compute_panchangam(sample_dt, loc)
        clean_slot = _pick_best_clean_slot(p)

        score = 50
        reasons: list[str] = []

        if p["nakshatra"] in favorable_naks:
            score += 25
            reasons.append(f"{p['nakshatra']} Nakshatra aligns well with {goal.lower()}")
        if p["paksha"] == "Shukla Paksha":
            score += 10
            reasons.append("waxing lunar fortnight (Shukla Paksha)")
        if p["tithi_in_paksha"] in AUSPICIOUS_TITHIS and p["tithi_name"] != "Amavasya":
            score += 12
            reasons.append(f"favorable {p['tithi_name']} Tithi")
        if p["tithi_name"] == "Amavasya":
            score -= 30
        elif p["tithi_in_paksha"] in RIKTA_TITHIS:
            score -= 18

        if target_day.weekday() in (0, 2, 3, 4):  # Mon, Wed, Thu, Fri
            score += 6

        if clean_slot is not None:
            s_dt, e_dt = clean_slot
            scored_days.append(
                {
                    "score": score,
                    "date": p["date"],
                    "date_label": p["date_label"],
                    "time_range": _format_range(s_dt, e_dt),
                    "panchang": {
                        "paksha": p["paksha"],
                        "tithi": p["tithi_name"],
                        "nakshatra": p["nakshatra"],
                        "pada": p["pada"],
                        "moon_sign": f"{p['moon_sign_sanskrit']} ({p['moon_sign_english']})",
                        "sunrise": p["sunrise_label"],
                        "sunset": p["sunset_label"],
                        "rahu_kalam": p["rahu_kalam_label"],
                        "yamagandam": p["yamagandam_label"],
                        "gulika_kalam": p["gulika_kalam_label"],
                        "abhijit_muhurta": p["abhijit_muhurta_label"],
                    },
                    "reasons": reasons,
                }
            )

        avoid_pool.append(
            {
                "date": p["date"],
                "date_label": p["date_label"],
                "time_range": p["rahu_kalam_label"],
                "reason_tag": "Rahu Kalam",
                "tithi": p["tithi_name"],
                "is_rikta_or_amavasya": p["tithi_name"] == "Amavasya"
                or p["tithi_in_paksha"] in RIKTA_TITHIS,
            }
        )

    # Sort by score descending, then earliest date; keep top 3 and display chronologically
    top_3 = sorted(scored_days, key=lambda x: (-x["score"], x["date"]))[:3]
    top_3.sort(key=lambda x: x["date"])

    # Pick 2 meaningful pause/avoid windows near the selected days (Rahu Kalam / Rikta)
    selected_dates = {item["date"] for item in top_3}
    avoid_selected: list[dict[str, Any]] = []
    for item in avoid_pool:
        if item["is_rikta_or_amavasya"] and len(avoid_selected) < 2:
            avoid_selected.append(item)
    for item in avoid_pool:
        if len(avoid_selected) >= 2:
            break
        if item["date"] in selected_dates and item not in avoid_selected:
            avoid_selected.append(item)
    if len(avoid_selected) < 2:
        for item in avoid_pool:
            if item not in avoid_selected:
                avoid_selected.append(item)
            if len(avoid_selected) >= 2:
                break

    detail_parts = [
        (
            f"{w['date_label']} ({w['time_range']}): {w['panchang']['paksha']} "
            f"{w['panchang']['tithi']}, {w['panchang']['nakshatra']} Nakshatra (Pada {w['panchang']['pada']}), "
            f"Moon in {w['panchang']['moon_sign']}; excludes Rahu Kalam ({w['panchang']['rahu_kalam']}), "
            f"Yamagandam ({w['panchang']['yamagandam']}), and Gulika Kalam ({w['panchang']['gulika_kalam']})."
        )
        for w in top_3
    ]

    return {
        "mode": "muhurtham",
        "goal": goal,
        "days_scanned": scan_days,
        "location": {
            "city": loc.display_name,
            "latitude": round(loc.latitude, 4),
            "longitude": round(loc.longitude, 4),
            "timezone": loc.timezone_name,
        },
        "best_candidates": top_3,
        "avoid_candidates": avoid_selected,
        "technical_summary": (
            f"Sidereal Lahiri Panchangam for {loc.display_name} ({loc.timezone_name}). "
            + " ".join(detail_parts)
        ),
    }


def compute_daily_guidance(
    dob: str,
    tob: str,
    birth_city: str,
    question: str = "",
) -> dict[str, Any]:
    """
    Compute a deterministic Sidereal Lahiri + Whole Sign natal chart and compare it
    against today's live transits (Gochara), Tara Bala, and local timings.
    """
    try:
        birth_date = date.fromisoformat(dob.strip())
    except ValueError as exc:
        raise ValueError("Invalid Date of Birth format. Please use YYYY-MM-DD.") from exc

    try:
        parts = tob.strip().split(":")
        birth_time = time(int(parts[0]), int(parts[1]))
    except (ValueError, IndexError) as exc:
        raise ValueError("Invalid Time of Birth format. Please use HH:MM (24-hour).") from exc

    loc = resolve_city(birth_city)
    tz = ZoneInfo(loc.timezone_name)
    birth_dt = datetime.combine(birth_date, birth_time, tzinfo=tz)
    jd_birth = _datetime_to_jd_ut(birth_dt)

    # Sidereal Ascendant (Lagna) & Whole Sign Houses
    asc_lon = _calc_sidereal_ascendant(jd_birth, loc.latitude, loc.longitude)
    asc_sign_idx = int(asc_lon // 30) % 12

    planet_ids = [
        ("Sun", swe.SUN),
        ("Moon", swe.MOON),
        ("Mars", swe.MARS),
        ("Mercury", swe.MERCURY),
        ("Jupiter", swe.JUPITER),
        ("Venus", swe.VENUS),
        ("Saturn", swe.SATURN),
        ("Rahu", swe.MEAN_NODE),
    ]

    natal_planets: dict[str, dict[str, Any]] = {}
    for pname, pid in planet_ids:
        plon = _calc_sidereal_longitude(jd_birth, pid)
        psign = int(plon // 30) % 12
        house = ((psign - asc_sign_idx) % 12) + 1
        natal_planets[pname] = {
            "longitude": round(plon, 2),
            "sign": f"{RASHIS[psign][0]} ({RASHIS[psign][1]})",
            "sign_index": psign,
            "whole_sign_house": house,
        }

    rahu_lon = natal_planets["Rahu"]["longitude"]
    ketu_lon = (rahu_lon + 180.0) % 360.0
    ketu_sign = int(ketu_lon // 30) % 12
    natal_planets["Ketu"] = {
        "longitude": round(ketu_lon, 2),
        "sign": f"{RASHIS[ketu_sign][0]} ({RASHIS[ketu_sign][1]})",
        "sign_index": ketu_sign,
        "whole_sign_house": ((ketu_sign - asc_sign_idx) % 12) + 1,
    }

    natal_moon_lon = natal_planets["Moon"]["longitude"]
    natal_moon_sign_idx = natal_planets["Moon"]["sign_index"]
    nak_span = 360.0 / 27.0
    natal_nak_idx = int(natal_moon_lon // nak_span) % 27
    natal_pada = int(((natal_moon_lon % nak_span) / (nak_span / 4.0))) + 1

    # Today's Panchangam & Transits (Gochara) in the user's location timezone
    now_local = datetime.now(tz)
    today_p = compute_panchangam(now_local, loc)
    tomorrow_p = compute_panchangam(
        datetime.combine(now_local.date() + timedelta(days=1), time(9, 30), tzinfo=tz),
        loc,
    )

    transit_moon_house_from_natal = (
        (today_p["moon_sign_index"] - natal_moon_sign_idx) % 12
    ) + 1

    # Classical Tara Bala (count from Janma Nakshatra to Transit Nakshatra, mod 9)
    tara_names = [
        "Janma", "Sampat", "Vipat", "Kshema", "Pratyak",
        "Sadhaka", "Naidhana", "Mitra", "Param Mitra",
    ]
    tara_count = ((today_p["nakshatra_index"] - natal_nak_idx) % 27) % 9
    tara_name = tara_names[tara_count]
    favorable_tara = tara_name in {"Sampat", "Kshema", "Sadhaka", "Mitra", "Param Mitra"}

    jd_now = _datetime_to_jd_ut(now_local)
    jupiter_now_sign = int(_calc_sidereal_longitude(jd_now, swe.JUPITER) // 30) % 12
    saturn_now_sign = int(_calc_sidereal_longitude(jd_now, swe.SATURN) // 30) % 12
    jupiter_house_from_moon = ((jupiter_now_sign - natal_moon_sign_idx) % 12) + 1
    saturn_house_from_moon = ((saturn_now_sign - natal_moon_sign_idx) % 12) + 1

    today_clean = _pick_best_clean_slot(today_p)
    tomorrow_clean = _pick_best_clean_slot(tomorrow_p)

    best_candidates: list[dict[str, Any]] = []
    if today_clean:
        best_candidates.append(
            {
                "date_label": today_p["date_label"],
                "time_range": _format_range(*today_clean),
                "context": "Primary steady daytime window free of Rahu Kalam and Yamagandam",
            }
        )
    best_candidates.append(
        {
            "date_label": today_p["date_label"],
            "time_range": today_p["abhijit_muhurta_label"],
            "context": "Midday Abhijit window for focused decisions or important calls",
        }
    )
    if tomorrow_clean:
        best_candidates.append(
            {
                "date_label": tomorrow_p["date_label"],
                "time_range": _format_range(*tomorrow_clean),
                "context": "Clean morning window tomorrow for follow-ups or next steps",
            }
        )

    avoid_candidates = [
        {
            "date_label": today_p["date_label"],
            "time_range": today_p["rahu_kalam_label"],
            "reason_tag": "Rahu Kalam",
        },
        {
            "date_label": today_p["date_label"],
            "time_range": today_p["yamagandam_label"],
            "reason_tag": "Yamagandam",
        },
    ]

    technical_summary = (
        f"Sidereal Lahiri Whole Sign chart for {loc.display_name}: "
        f"Lagna (Ascendant) in {RASHIS[asc_sign_idx][0]} ({RASHIS[asc_sign_idx][1]}), "
        f"Janma Rashi (Moon) in {natal_planets['Moon']['sign']} with "
        f"{NAKSHATRAS[natal_nak_idx]} Nakshatra (Pada {natal_pada}), "
        f"Sun in {natal_planets['Sun']['sign']} (House {natal_planets['Sun']['whole_sign_house']}). "
        f"Today ({today_p['date_label']}): {today_p['paksha']} {today_p['tithi_name']}, "
        f"Transit Moon in {today_p['moon_sign_sanskrit']} ({_ordinal(transit_moon_house_from_natal)} from Janma Rashi), "
        f"Transit Nakshatra {today_p['nakshatra']} ({tara_name} Tara Bala), "
        f"Jupiter transiting {_ordinal(jupiter_house_from_moon)} and Saturn transiting {_ordinal(saturn_house_from_moon)} from Natal Moon. "
        f"Local Rahu Kalam: {today_p['rahu_kalam_label']}; Yamagandam: {today_p['yamagandam_label']}; "
        f"Abhijit Muhurta: {today_p['abhijit_muhurta_label']}."
    )

    return {
        "mode": "daily",
        "question": question.strip(),
        "location": {
            "city": loc.display_name,
            "latitude": round(loc.latitude, 4),
            "longitude": round(loc.longitude, 4),
            "timezone": loc.timezone_name,
        },
        "natal": {
            "lagna": f"{RASHIS[asc_sign_idx][0]} ({RASHIS[asc_sign_idx][1]})",
            "moon_sign": natal_planets["Moon"]["sign"],
            "nakshatra": NAKSHATRAS[natal_nak_idx],
            "pada": natal_pada,
            "planets": natal_planets,
        },
        "transits": {
            "date_label": today_p["date_label"],
            "tithi": f"{today_p['paksha']} {today_p['tithi_name']}",
            "transit_nakshatra": today_p["nakshatra"],
            "transit_moon_house_from_natal": transit_moon_house_from_natal,
            "tara_bala": tara_name,
            "favorable_tara": favorable_tara,
            "chandrashtama": transit_moon_house_from_natal == 8,
            "jupiter_house_from_moon": jupiter_house_from_moon,
            "saturn_house_from_moon": saturn_house_from_moon,
        },
        "best_candidates": best_candidates[:2],
        "avoid_candidates": avoid_candidates,
        "technical_summary": technical_summary,
    }
