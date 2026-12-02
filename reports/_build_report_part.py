import markdown, os, pathlib, html, re, subprocess, sys

root = pathlib.Path(r"C:\Users\PC\Desktop\projetfed\aerosentinel-ai")
reports = root / "reports"
reports.mkdir(parents=True, exist_ok=True)

md_path = reports / "Rapport_Technique_AeroSentinel_AI.md"
html_path = reports / "Rapport_Technique_AeroSentinel_AI.html"
pdf_path = reports / "Rapport_Technique_AeroSentinel_AI.pdf"

md = r"""# AeroSentinel AI — Rapport technique

**From flight data to intelligent decisions.**  
**Date :** 1er décembre 2026  
**Périmètre :** 2024 — ATL, ORD, DFW, DEN, JFK  
**Question produit :** *« Deux heures avant le départ d'un vol, quel est son risque de retard, pourquoi, et quelle décision peut-on prendre ? »*

---

## Table des matières

1. [Introduction générale](#1-introduction-generale)
2. [Étude des données et sources](#2-etude-des-donnees-et-sources)
3. [Architecture et conception de la solution](#3-architecture-et-conception-de-la-solution)
4. [Préparation et intégration des données](#4-preparation-et-integration-des-donnees)
5. [Analyse exploratoire des données (EDA)](#5-analyse-exploratoire-des-donnees-eda)
6. [Développement des modèles prédictifs](#6-developpement-des-modeles-predictifs)
7. [Interprétabilité du modèle – Explainable AI](#7-interpretabilite-du-modele-explainable-ai)
8. [Conception des agents IA](#8-conception-des-agents-ia)
9. [Développement du tableau de bord](#9-developpement-du-tableau-de-bord)
10. [Tests et évaluation globale](#10-tests-et-evaluation-globale)
11. [Conclusion et perspectives](#11-conclusion-et-perspectives)
12. [Annexes](#annexes)

---

# 1. Introduction générale

## Présentation du contexte aérien
Le transport aérien repose sur une coordination fine entre compagnies, aéroports, contrôle aérien, équipages, passagers et conditions météorologiques. Chaque vol dépend d'une chaîne d'opérations : préparation de l'appareil, embarquement, roulage, décollage, gestion du trafic en route, atterrissage, débarquement et rotation vers le vol suivant. Dans ce système, un retard local peut se propager rapidement à d'autres vols, d'autres aéroports et d'autres compagnies.

## Problématique des retards de vols
Les retards ne sont pas seulement un inconfort pour les passagers. Ils génèrent des coûts opérationnels, des perturbations de correspondances, une saturation des portes et des pistes, une dégradation de la ponctualité des rotations avion/équipage, et une pression supplémentaire sur les équipes opérationnelles. La difficulté est que le retard est souvent le résultat combiné de plusieurs facteurs : historique opérationnel, heure de pointe, congestion, météo prévue, état de l'aéroport ou retard du vol précédent du même appareil.

## Pourquoi anticiper les retards est important
Anticiper un retard deux heures avant le départ permet d'agir avant que la perturbation ne devienne visible. Pour une compagnie, cela aide à surveiller les rotations sensibles, préparer une équipe au sol, ajuster la communication passagers ou envisager un échange d'appareil. Pour un aéroport ou un centre opérationnel, cela permet de prioriser la surveillance des vols à risque, d'anticiper la congestion et d'améliorer la coordination. L'enjeu n'est pas seulement de prédire, mais de fournir une information exploitable, explicable et prudente.

## Présentation d'AeroSentinel AI
**AeroSentinel AI** est une plateforme prédictive et explicable d'aide à la décision pour les opérations aériennes. Elle combine Data Engineering, Machine Learning, Explainable AI et agents intelligents. Le système ne se limite pas à un score : il répond à une question produit concrète.

> **« Deux heures avant le départ d'un vol, quel est son risque de retard, pourquoi, et quelle décision peut-on prendre ? »**

## Objectifs du projet
- Collecter et comprendre des données aériennes et météorologiques réelles.
- Construire un pipeline de données reproductible et traçable.
- Intégrer vols et météo en respectant les fuseaux horaires et l'horizon de décision.
- Analyser les facteurs associés aux retards.
- Entraîner un modèle de classification calibré, évalué par validation temporelle.
- Expliquer chaque prédiction avec SHAP.
- Mettre à disposition deux agents IA spécialisés.
- Proposer un tableau de bord interactif orienté décision.
- Préparer une couche BI (Zoho Analytics) pour le partage des indicateurs agrégés.

## Périmètre
- **Année étudiée :** 2024.
- **Aéroports de départ étudiés :** ATL (Atlanta Hartsfield-Jackson), ORD (Chicago O'Hare), DFW (Dallas/Fort Worth), DEN (Denver), JFK (New York JFK).
- **Cible :** retard à l'arrivée supérieur ou égal à 15 minutes (`ArrDelayMinutes >= 15`).
- **Horizon de prédiction :** 2 heures avant le départ programmé.
- **Unités analysées :** vols au départ des cinq aéroports, réalisés ou non selon le contexte d'analyse ; la modélisation exclut les vols annulés/détournés sans cible exploitable.

---

# 2. Étude des données et sources

## 2.1. Données aériennes – BTS

### Présentation du dataset
La source aérienne principale est le dataset **On-Time Reporting Carrier On-Time Performance** du Bureau of Transportation Statistics (BTS), relevant du U.S. Department of Transportation. Il contient les vols commerciaux américains rapportés par les transporteurs, avec les horaires programmés/réels, les retards, les annulations, les déroutements, la distance, la compagnie, les aéroports et les causes déclarées de retard.

### Source et lien de téléchargement
- **Source :** Bureau of Transportation Statistics (BTS) – TranStats.
- **Dataset :** Airline On-Time Performance Data, table *Reporting Carrier On-Time Performance (1987-present)*.
- **Lien :** https://www.transtats.bts.gov/DL_SelectFields.aspx?gnoyr_VQ=FGJ&QO_fu146_anzr=b0-gvzr
- **Mode de collecte dans le projet :** script `ingestion/ingest_bts.py`, téléchargement mensuel des ZIP, extraction CSV, reprise automatique si fichier déjà présent.

### Période étudiée
- **Période :** janvier 2024 à décembre 2024.
- **Fichiers :** 12 fichiers mensuels (`BTS_2024_01.csv` à `BTS_2024_12.csv`).

### Nombre de lignes et de colonnes

| Indicateur | Valeur |
|---|---:|
| Mois disponibles | 12 / 12 |
| Lignes tous aéroports (BTS 2024) | 7 079 061 |
| Lignes avec départ dans ATL/ORD/DFW/DEN/JFK | 1 367 537 |
| Colonnes dans les fichiers bruts | 110 |
| Colonnes retenues par le pipeline | 26 |
| Doublons sur clé métier | 0 |

*Clé de détection de doublons :* `(flight_date, carrier, flight_number, origin, dest, crs_dep_time)`.

### Vols par aéroport (périmètre cible)

| Aéroport | Vols | Jours couverts | Annulations (%) | Déroutements (%) |
|---|---:|---:|---:|---:|
| ATL | 341 910 | 366 | 0,997 | 0,245 |
| DEN | 308 645 | 366 | 1,13 | 0,271 |
| DFW | 313 582 | 366 | 1,86 | 0,278 |
| JFK | 123 348 | 366 | 1,86 | 0,231 |
| ORD | 280 052 | 366 | 1,35 | 0,272 |

### Description des variables importantes retenues

| Variable | Description | Type / rôle |
|---|---|---|
| `FlightDate` / `flight_date` | Date du vol | temporel |
| `Reporting_Airline` / `carrier` | Code compagnie | catégoriel |
| `Tail_Number` / `tail_number` | Immatriculation avion | identifiant rotation |
| `Flight_Number_Reporting_Airline` / `flight_number` | Numéro de vol | identifiant |
| `Origin` / `origin` | Aéroport de départ | catégoriel |
| `Dest` / `dest` | Aéroport d'arrivée | catégoriel |
| `CRSDepTime` / `crs_dep_time` | Heure de départ programmée | horaire programmé |
| `DepTime` / `dep_time` | Heure de départ réelle | post-départ / audit |
| `DepDelay`, `DepDelayMinutes` | Retard au départ | post-départ / audit |
| `DepDel15` | Indicateur retard départ ≥ 15 min | post-départ |
| `CRSArrTime` / `crs_arr_time` | Heure d'arrivée programmée | programmé |
| `ArrTime` / `arr_time` | Heure d'arrivée réelle | post-vol |
| `ArrDelay` / `arr_delay` | Retard à l'arrivée (min) | post-vol |
| `ArrDelayMinutes`, `ArrDel15` | Retard arrivée positif / indicateur ≥ 15 min | cible / post-vol |
| `Cancelled`, `CancellationCode` | Annulation et cause | statut |
| `Diverted` | Déroutement | statut |
| `CRSElapsedTime`, `ActualElapsedTime` | Durée prévue / réelle | programmé / post-vol |
| `Distance` | Distance du vol | numérique |
| `CarrierDelay`, `WeatherDelay`, `NASDelay`, `SecurityDelay`, `LateAircraftDelay` | Causes déclarées de retard | post-vol, EDA uniquement |

### Identification des variables liées aux retards
- **Cible principale :** `ArrDel15` / `is_delayed` = 1 si `ArrDelay >= 15`, sinon 0.
- **Variables descriptives utiles :** `DepDelay`, `ArrDelay`, `TaxiOut`, `ActualElapsedTime`.
- **Causes déclarées BTS :** `CarrierDelay`, `WeatherDelay`, `NASDelay`, `SecurityDelay`, `LateAircraftDelay`. Elles sont utiles pour comprendre le contexte, mais **interdites comme features prédictives** car connues après le vol.
- **Variables de statut :** `Cancelled`, `Diverted`, `CancellationCode` ; elles servent à qualifier les vols, filtrer les cas non modélisables ou analyser la qualité.

## 2.2. Données météorologiques – Open-Meteo

### Présentation de l'API
Open-Meteo fournit des données météorologiques accessibles par API, avec des variables horaires, une couverture géographique mondiale et des endpoints adaptés à l'analyse historique et aux prévisions historiques. Dans AeroSentinel AI, la météo est utilisée pour deux usages distincts : analyse rétrospective et prédiction.

### Source et endpoints
- **Site :** https://open-meteo.com/
- **Archive (observations/réanalyse) :** `https://archive-api.open-meteo.com/v1/archive`
- **Historical Forecast (prévisions historiques) :** `https://historical-forecast-api.open-meteo.com/v1/forecast`
- **Format :** JSON, transformé en DataFrame pandas puis exporté en CSV/Parquet.

### Coordonnées des cinq aéroports

| Aéroport | Nom | Latitude | Longitude | Fuseau local |
|---|---|---:|---:|---|
| ATL | Atlanta Hartsfield-Jackson | 33.6407 | -84.4277 | America/New_York |
| ORD | Chicago O'Hare | 41.9742 | -87.9073 | America/Chicago |
| DFW | Dallas/Fort Worth | 32.8998 | -97.0403 | America/Chicago |
| DEN | Denver | 39.8561 | -104.6737 | America/Denver |
| JFK | New York JFK | 40.6413 | -73.7781 | America/New_York |

### Période
- **Du 01/01/2024 au 31/12/2024**.
- **Granularité :** horaire.
- **Volume :** 8 784 lignes par aéroport et par source (366 jours × 24 h).

### Justification du choix des données horaires (Hourly)
Le problème est formulé à l'échelle d'un vol, avec un horizon de décision de 2 heures avant le départ. Les données horaires permettent :
- d'aligner la météo sur l'heure de départ programmée ;
- de capturer les variations intra-journalières (orage, pluie, rafales, neige, brouillard) ;
- d'éviter l'approximation trop grossière d'une météo journalière ;
- de construire des variables dérivées sur une fenêtre courte (ex. cumul de précipitations sur 3 h, rafale max sur 3 h).

### Description des 13 variables météo horaires sélectionnées

| Variable | Description | Intérêt opérationnel |
|---|---|---|
| `temperature_2m` | Température à 2 m (°C) | Conditions générales, gel, inconfort |
| `relative_humidity_2m` | Humidité relative (%) | Brouillard, saturation, inconfort |
| `dew_point_2m` | Point de rosée (°C) | Proximité saturation, risque brouillard |
| `precipitation` | Précipitations totales (mm) | Dégradation opérations piste/roulage |
| `rain` | Pluie (mm) | Impact pluie |
| `snowfall` | Neige (cm) | Déneigement, ralentissement |
| `weather_code` | Code météo WMO | Orage, neige, brouillard, pluie |
| `pressure_msl` | Pression au niveau mer (hPa) | Contexte atmosphérique |
| `cloud_cover` | Couverture nuageuse (%) | Visibilité générale / conditions |
| `cloud_cover_low` | Nuages bas (%) | Approche/décollage, plafond bas |
| `wind_speed_10m` | Vent à 10 m (km/h) | Contraintes de piste |
| `wind_direction_10m` | Direction du vent (°) | Orientation piste / vent traversier potentiel |
| `wind_gusts_10m` | Rafales (km/h) | Instabilité, sécurité et ralentissements |

*Note :* `visibility` est disponible dans le Historical Forecast, mais pas dans l'archive ERA5. Elle est utilisée comme feature prévue lorsqu'elle est disponible ; l'EDA rétrospective repose principalement sur l'archive.

## 2.3. Justification des sources

### Pourquoi BTS ?
- Source officielle américaine, fiable et largement utilisée.
- Données réelles de vols, volumes importants, couverture nationale.
- Contient les horaires programmés/réels, retards, annulations, déroutements et causes déclarées.
- Permet de construire une cible de retard robuste et des analyses opérationnelles crédibles.

### Pourquoi Open-Meteo ?
- API simple, documentée, reproductible.
- Fournit des variables horaires adaptées à l'alignement temporel avec les vols.
- Propose à la fois une archive pour l'analyse et un Historical Forecast pour se rapprocher d'un contexte de prédiction.
- Évite de se limiter aux seules causes météo déclarées par BTS, qui sont postérieures au vol et partielles.

### Complémentarité des deux sources
BTS décrit **ce qui s'est passé côté opérations aériennes** ; Open-Meteo décrit **le contexte météorologique**. La fusion des deux permet de passer d'une analyse descriptive à un modèle prédictif : le vol apporte la structure opérationnelle, la météo apporte le contexte exogène. La distinction archive/prévision permet aussi de séparer rigoureusement l'EDA du Machine Learning.

---
"""
