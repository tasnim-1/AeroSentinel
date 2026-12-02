"""Extraction d'entités dans une question en langage naturel (FR/EN), sans LLM."""
from __future__ import annotations

import re
from datetime import date

from ..config import AIRPORT_CODES, CARRIER_NAMES, YEAR

CITY_TO_AIRPORT = {"atlanta": "ATL", "chicago": "ORD", "o'hare": "ORD", "ohare": "ORD",
                   "dallas": "DFW", "fort worth": "DFW", "denver": "DEN",
                   "new york": "JFK", "new-york": "JFK", "kennedy": "JFK"}
CARRIER_ALIASES = {"delta": "DL", "american": "AA", "united": "UA", "southwest": "WN",
                   "jetblue": "B6", "jet blue": "B6", "alaska": "AS", "spirit": "NK",
                   "frontier": "F9"}
MONTHS = {"janvier": 1, "février": 2, "fevrier": 2, "mars": 3, "avril": 4, "mai": 5, "juin": 6,
          "juillet": 7, "août": 8, "aout": 8, "septembre": 9, "octobre": 10, "novembre": 11,
          "décembre": 12, "decembre": 12, "january": 1, "february": 2, "march": 3, "april": 4,
          "may": 5, "june": 6, "july": 7, "august": 8, "september": 9, "october": 10,
          "november": 11, "december": 12}
FLIGHT_ID_RE = re.compile(r"\b\d{8}-[A-Z0-9]{2}\d+-[A-Z]{6}-\d{4}\b")
WHATIF_SPLIT_RE = re.compile(r"\b(et si|what if|et dans le cas où|que se passerait|supposons|si le|si la|si les|if the)\b",
                             re.IGNORECASE)


def find_flight_id(text: str) -> str | None:
    m = FLIGHT_ID_RE.search(text.upper())
    return m.group(0) if m else None


def find_airports(text: str) -> list[str]:
    found = []
    for m in re.finditer(r"\b([A-Za-z]{3})\b", text):
        code = m.group(1).upper()
        if code in AIRPORT_CODES and code not in found:
            found.append(code)
    low = text.lower()
    for city, code in CITY_TO_AIRPORT.items():
        if city in low and code not in found:
            found.append(code)
    return found


def find_carrier(text: str) -> str | None:
    low = text.lower()
    for alias, code in CARRIER_ALIASES.items():
        if re.search(rf"\b{re.escape(alias)}\b", low):
            return code
    for m in re.finditer(r"\b([A-Z0-9]{2})\b", text):
        if m.group(1) in CARRIER_NAMES and not m.group(1).isdigit():
            return m.group(1)
    return None


def find_date(text: str, default_year: int = YEAR) -> date | None:
    m = re.search(r"\b(\d{4})-(\d{2})-(\d{2})\b", text)
    try:
        if m:
            return date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
        m = re.search(r"\b(\d{1,2})/(\d{1,2})/(\d{4})\b", text)        # JJ/MM/AAAA
        if m:
            return date(int(m.group(3)), int(m.group(2)), int(m.group(1)))
        names = "|".join(MONTHS)
        m = re.search(rf"\b(\d{{1,2}})(?:er)?\s+({names})\s*(\d{{4}})?\b", text.lower())
        if m:
            return date(int(m.group(3) or default_year), MONTHS[m.group(2)], int(m.group(1)))
        m = re.search(rf"\b({names})\s+(\d{{1,2}})(?:st|nd|rd|th)?(?:,?\s*(\d{{4}}))?\b", text.lower())
        if m:
            return date(int(m.group(3) or default_year), MONTHS[m.group(1)], int(m.group(2)))
    except ValueError:
        return None
    return None


def find_hour(text: str) -> tuple[int, int] | None:
    m = re.search(r"\b([01]?\d|2[0-3])\s*(?:h|:)\s*([0-5]\d)?\b", text.lower())
    if m:
        return int(m.group(1)), int(m.group(2) or 0)
    return None


def find_number_near(text: str, keywords: list[str], unit_pattern: str = r"") -> float | None:
    """Premier nombre qui suit un des mots-clés (ex. « rafales à 70 km/h »)."""
    low = text.lower()
    for kw in keywords:
        m = re.search(rf"{kw}[^0-9\-]{{0,25}}(-?\d+(?:[.,]\d+)?)\s*{unit_pattern}", low)
        if m:
            return float(m.group(1).replace(",", "."))
    return None


def split_whatif(text: str) -> tuple[str, str | None]:
    m = WHATIF_SPLIT_RE.search(text)
    if not m:
        return text, None
    return text[:m.start()], text[m.start():]


def parse_scenario(text: str) -> dict:
    """Paramètres de scénario what-if trouvés dans le texte."""
    sc = {}
    gust = find_number_near(text, ["rafale", "gust"], r"(?:km/?h|kmh|kph)?")
    wind = find_number_near(text, [r"vent(?! en rafale)", r"wind(?! gust)"], r"(?:km/?h|kmh|kph)")
    rain = find_number_near(text, ["pluie", "précip", "precip", "rain"], r"mm")
    snow = find_number_near(text, ["neige", "snow"], r"cm")
    vis = find_number_near(text, ["visibilité", "visibilite", "visibility"], r"(?:m\b|mètres|meters)")
    if gust is not None:
        sc["wind_gust_kmh"] = gust
    if wind is not None and "wind_gust_kmh" not in sc:
        sc["wind_speed_kmh"] = wind
    if rain is not None:
        sc["precipitation_mm_h"] = rain
    if snow is not None:
        sc["snowfall_cm_h"] = snow
    if vis is not None:
        sc["visibility_m"] = vis
    h = find_hour(text)
    if h and re.search(r"(départ|partir|decoll|décoll|depart|leave|à|at)", text.lower()):
        sc["departure_hour"] = h[0]
    mult = re.search(r"(?:x|×|\*)\s*(\d+(?:[.,]\d+)?)", text.lower())
    if mult and not sc:
        f = float(mult.group(1).replace(",", "."))
        if re.search(r"vent|rafale|wind|gust", text.lower()):
            sc["wind_gust_factor"] = f
        elif re.search(r"pluie|précip|precip|rain", text.lower()):
            sc["precipitation_factor"] = f
    return sc
