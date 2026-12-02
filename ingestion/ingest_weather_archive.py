"""Météo OBSERVÉE (archive ERA5) — pour l'EDA rétrospective uniquement.

Version corrigée : tentatives multiples, gestion HTTP 429, reprise si fichier présent,
résumé des échecs, contrôle du nombre de lignes (8 784 en 2024).
"""
from open_meteo import collect

if __name__ == "__main__":
    collect("archive")
