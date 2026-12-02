"""Météo PRÉVUE (API Historical Forecast) — variables du modèle (sans fuite d'information).

Inclut la visibilité. Ces données alimentent les features `fc_*` : elles représentent
ce qu'un système aurait connu avant le départ, contrairement à l'archive ERA5.
"""
from open_meteo import collect

if __name__ == "__main__":
    collect("forecast")
