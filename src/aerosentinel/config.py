"""Configuration centrale d'AeroSentinel AI.

Tout ce qui est « décision de projet » (périmètre, seuils, dates de découpage
temporel, colonnes interdites comme variables prédictives) est défini ici,
à un seul endroit.
"""
from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

PROJECT_ROOT = Path(
    os.environ.get("AEROSENTINEL_ROOT", Path(__file__).resolve().parents[2])
)

# ---------------------------------------------------------------------------
# Périmètre
# ---------------------------------------------------------------------------
YEAR = 2024

AIRPORTS = {
    "ATL": {"latitude": 33.6407, "longitude": -84.4277,
            "timezone": "America/New_York", "name": "Atlanta Hartsfield-Jackson"},
    "ORD": {"latitude": 41.9742, "longitude": -87.9073,
            "timezone": "America/Chicago", "name": "Chicago O'Hare"},
    "DFW": {"latitude": 32.8998, "longitude": -97.0403,
            "timezone": "America/Chicago", "name": "Dallas/Fort Worth"},
    "DEN": {"latitude": 39.8561, "longitude": -104.6737,
            "timezone": "America/Denver", "name": "Denver"},
    "JFK": {"latitude": 40.6413, "longitude": -73.7781,
            "timezone": "America/New_York", "name": "New York JFK"},
}
AIRPORT_CODES = list(AIRPORTS)
AIRPORT_TZ = {code: cfg["timezone"] for code, cfg in AIRPORTS.items()}

CARRIER_NAMES = {
    "AA": "American Airlines", "DL": "Delta Air Lines", "UA": "United Airlines",
    "WN": "Southwest Airlines", "B6": "JetBlue", "AS": "Alaska Airlines",
    "NK": "Spirit Airlines", "F9": "Frontier Airlines", "G4": "Allegiant Air",
    "HA": "Hawaiian Airlines", "YX": "Republic Airways", "9E": "Endeavor Air",
    "OO": "SkyWest Airlines", "MQ": "Envoy Air", "OH": "PSA Airlines",
    "YV": "Mesa Airlines", "QX": "Horizon Air", "C5": "CommuteAir",
    "ZW": "Air Wisconsin", "G7": "GoJet Airlines",
}

# ---------------------------------------------------------------------------
# Météo (noms de variables Open-Meteo)
# ---------------------------------------------------------------------------
HOURLY_VARIABLES = [
    "temperature_2m", "relative_humidity_2m", "dew_point_2m", "precipitation",
    "rain", "snowfall", "weather_code", "pressure_msl", "cloud_cover",
    "cloud_cover_low", "wind_speed_10m", "wind_direction_10m", "wind_gusts_10m",
]
# La visibilité n'existe pas dans l'archive ERA5, seulement dans les prévisions.
FORECAST_VARIABLES = HOURLY_VARIABLES + ["visibility"]

ARCHIVE_API_URL = "https://archive-api.open-meteo.com/v1/archive"
FORECAST_API_URL = "https://historical-forecast-api.open-meteo.com/v1/forecast"

# ---------------------------------------------------------------------------
# Définition du problème
# ---------------------------------------------------------------------------
DELAY_THRESHOLD_MIN = 15          # is_delayed = retard à l'arrivée >= 15 min
PREDICTION_HORIZON_HOURS = 2      # on prédit 2 h avant le départ programmé
OPS_WINDOW_HOURS = 3              # fenêtre « temps réel » à l'aéroport d'origine
PEAK_HOURS = (6, 7, 8, 16, 17, 18, 19, 20)   # heures locales de pointe
DEFAULT_PRIOR_RATE = 0.20         # a priori du taux de retard US (début de période)

# Découpage TEMPOREL (jamais aléatoire)
TRAIN_END = "2024-08-31"          # entraînement : début -> 31 août
VAL_END = "2024-10-31"            # validation   : 1er sept -> 31 oct
#                                   test         : 1er nov -> fin d'année

# ---------------------------------------------------------------------------
# Garde-fou anti-fuite : colonnes jamais utilisables comme variables prédictives
# ---------------------------------------------------------------------------
POST_FLIGHT_COLUMNS = [
    "arr_time", "arr_delay", "arr_del15", "actual_elapsed_time", "taxi_out",
    "cancelled", "cancellation_code", "diverted",
    "post_carrier_delay", "post_weather_delay", "post_nas_delay",
    "post_security_delay", "post_late_aircraft_delay",
    "actual_arr_utc", "is_delayed",
]
# Connus seulement au moment du départ réel : utilisables UNIQUEMENT via la
# logique « connu à l'instant T » (features temps réel / vol précédent).
DEPARTURE_EVENT_COLUMNS = ["dep_time", "dep_delay", "dep_del15", "actual_dep_utc"]

RISK_LEVEL_LABELS = ("Faible", "Modéré", "Élevé")


@dataclass(frozen=True)
class Paths:
    """Arborescence du projet (surchargeable pour les tests)."""
    root: Path = PROJECT_ROOT

    @property
    def data(self) -> Path: return self.root / "data"
    @property
    def raw_bts(self) -> Path: return self.data / "raw" / "BTS" / "monthly_csv"
    @property
    def raw_weather(self) -> Path: return self.data / "raw" / "weather"
    @property
    def raw_forecast(self) -> Path: return self.data / "raw" / "weather_forecast"
    @property
    def processed(self) -> Path: return self.data / "processed"
    @property
    def models(self) -> Path: return self.root / "models"
    @property
    def reports(self) -> Path: return self.root / "reports"
    @property
    def figures(self) -> Path: return self.reports / "figures"
    @property
    def synthetic_marker(self) -> Path: return self.data / "raw" / "SYNTHETIC_DATA.txt"

    def ensure(self) -> "Paths":
        for p in (self.raw_bts, self.raw_weather, self.raw_forecast,
                  self.processed, self.models, self.reports, self.figures):
            p.mkdir(parents=True, exist_ok=True)
        return self

    @property
    def is_synthetic(self) -> bool:
        return self.synthetic_marker.exists()


DEFAULT_PATHS = Paths()

SYNTHETIC_BANNER = (
    "⚠️ DONNÉES SYNTHÉTIQUES — ces résultats servent uniquement à tester le "
    "pipeline. Ils ne décrivent PAS le trafic aérien réel."
)
