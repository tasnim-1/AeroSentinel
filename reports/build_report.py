import base64, subprocess, pathlib, sys, markdown, shutil

root = pathlib.Path(r"C:\Users\PC\Desktop\projetfed\aerosentinel-ai")
reports = root / "reports"
fig = reports / "figures"
md_path = reports / "Rapport_Technique_AeroSentinel_AI.md"
html_path = reports / "Rapport_Technique_AeroSentinel_AI.html"
pdf_path = reports / "Rapport_Technique_AeroSentinel_AI.pdf"

def img(name, caption):
    p = fig / name
    if not p.exists():
        return f"\n> *Image manquante: {name}*\n"
    b64 = base64.b64encode(p.read_bytes()).decode("ascii")
    mime = "image/png" if p.suffix.lower()==".png" else "image/jpeg"
    return f'\n<figure><img src="data:{mime};base64,{b64}" alt="{caption}"><figcaption>{caption}</figcaption></figure>\n'

MD = r"""# AeroSentinel AI — Rapport technique

**From flight data to intelligent decisions.**  
**Date :** 1er décembre 2026  
**Périmètre :** 2024 — ATL, ORD, DFW, DEN, JFK  
**Question produit :** *« Deux heures avant le départ d'un vol, quel est son risque de retard, pourquoi, et quelle décision peut-on prendre ? »*

<div class="note"><b>Note de rigueur :</b> les résultats présentés proviennent des artefacts générés par le pipeline (rapports qualité, EDA, modélisation, SHAP, captures dashboard). Les simulations what-if et les contributions SHAP décrivent le comportement du modèle, pas des relations causales certaines.</div>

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
- **Unités analysées :** vols au départ des cinq aéroports ; la modélisation exclut les vols annulés/détournés sans cible exploitable.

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
- **Causes déclarées BTS :** `CarrierDelay`, `WeatherDelay`, `NASDelay`, `SecurityDelay`, `LateAircraftDelay`. Utiles pour comprendre le contexte, mais **interdites comme features prédictives** car connues après le vol.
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
Le problème est formulé à l'échelle d'un vol, avec un horizon de décision de 2 heures avant le départ. Les données horaires permettent d'aligner la météo sur l'heure de départ programmée, de capturer les variations intra-journalières (orage, pluie, rafales, neige, brouillard), d'éviter l'approximation trop grossière d'une météo journalière, et de construire des variables dérivées sur une fenêtre courte (ex. cumul de précipitations sur 3 h, rafale max sur 3 h).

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

# 3. Architecture et conception de la solution

## Architecture globale d'AeroSentinel AI
L'architecture est organisée en pipeline de bout en bout : collecte, contrôle qualité, intégration, analyse, feature engineering, modélisation, explicabilité, agents, dashboard et export BI. Chaque étape produit des artefacts persistés (CSV/Parquet/JSON/PNG/joblib) pour assurer la reproductibilité.

## Diagramme d'architecture (logique)
```text
DATA SOURCES                 INGESTION
BTS On-Time (12 mois)   ---> ingest_bts.py              ---> data/raw/BTS/monthly_csv
Open-Meteo archive      ---> ingest_weather_archive.py  ---> data/raw/weather            (observations, EDA)
Open-Meteo Hist.Forecast---> ingest_weather_forecast.py ---> data/raw/weather_forecast   (features du modèle)
                                   |
PHASE 1  quality.py  ------------------------------> reports/quality_report.md, dataset_inventory.csv
PHASE 2  integrate.py ----------------------------> heures locales -> UTC -> jointure météo -> Parquet -> DuckDB
                                   |
                 data/processed/flights_integrated + legs_inbound + weather_*
                                   |
PHASE 3  eda.py + analytics.py -------------------> reports/eda_report.md + figures
PHASE 4  features.py -----------------------------> features connues à T = départ - 2 h (garde-fou anti-fuite)
PHASE 5  modeling.py -----------------------------> split temporel -> modèles -> calibration isotonique
PHASE 6  explain.py ------------------------------> valeurs de Shapley locales + importance globale
PHASE 8  whatif.py -------------------------------> simulation de scénarios (vent, pluie, visibilité, heure)
                                   |
PHASE 7  agents/
  Agent 1  Flight & Weather Analyst  -> outils analytiques + run_sql (SELECT seul) -> faits issus des données
  Agent 2  ML Risk & Decision Advisor-> find_flights -> predict_risk -> explain -> what_if -> recommend_actions
  Orchestrator -> routage + collaboration des deux agents
                                   |
PHASE 9  app/streamlit_app.py -> Executive Overview | Analytics | Predictive Intelligence | AI Decision Center
Zoho    sync_zoho.py -> CSV agrégés + manifest -> Zoho Analytics API v2
```

## Couches

| Couche | Modules | Sorties |
|---|---|---|
| Data Collection | `ingestion/*.py` | CSV bruts BTS/météo |
| Data Engineering | `quality.py`, `integrate.py`, `io_utils.py` | Parquet, DuckDB, rapports qualité |
| Data Analysis | `eda.py`, `analytics.py` | figures EDA, agrégations |
| Machine Learning | `features.py`, `modeling.py` | features dataset, modèle joblib, métriques |
| Explainable AI | `explain.py` | SHAP global/local, figure |
| AI Agents | `agents/*` | réponses outillées, briefing |
| Dashboard | `app/streamlit_app.py`, `app/ui.py` | application Streamlit 4 espaces |
| BI / partage | `zoho.py`, `sync_zoho.py` | exports CSV Zoho + manifest |

## Technologies utilisées et justification

| Technologie | Rôle | Justification |
|---|---|---|
| Python | Langage principal | Écosystème data/ML riche |
| Pandas / NumPy | Manipulation de données | Standard nettoyage, agrégation, features |
| Requests | Ingestion API/fichiers | Téléchargements HTTP simples |
| PyArrow / Parquet | Stockage analytique | Colonnaire, compact, rapide |
| DuckDB | SQL analytique local | SQL sur Parquet sans serveur |
| Matplotlib / Plotly | Visualisation | Statique pour rapports, interactif pour dashboard |
| Scikit-learn | ML, métriques, calibration | Référence fiable |
| HistGB / RF / LogReg / XGBoost / LightGBM | Modèles comparés | Baseline + modèles tabulaires performants |
| SHAP / permutation Shapley | Explicabilité | Interprétation globale et locale |
| Streamlit | Dashboard | Prototypage rapide d'interface data |
| Joblib | Sérialisation modèle | Sauvegarde pipeline entraîné |
| Pytest | Tests | Garde-fous et non-régression |
| Git | Versioning | Suivi du code |
| Zoho Analytics API v2 | BI externe | Partage d'indicateurs agrégés |

---

# 4. Préparation et intégration des données

## Chargement des données
- Les CSV BTS mensuels sont lus depuis `data/raw/BTS/monthly_csv`.
- Les CSV météo archive et forecast sont lus depuis `data/raw/weather` et `data/raw/weather_forecast`.
- Le chargement utilise `pandas`, avec normalisation des noms de colonnes et typage.

## Analyse de la qualité
Le module `quality.py` produit `reports/quality_report.md`, `reports/quality_summary.json` et `reports/dataset_inventory.csv`. Il vérifie : présence des 12 mois BTS ; volumes, colonnes, dates min/max ; doublons métier ; valeurs manquantes ; cohérence `ArrDel15` vs `ArrDelay` ; plages horaires `CRSDepTime` ; distances négatives ; retards extrêmes ; complétude météo, doublons de timestamps, trous temporels, valeurs hors plage. **Résultat : aucun problème bloquant détecté**.

## Gestion des valeurs manquantes
- **BTS :** les valeurs manquantes sur les colonnes d'arrivée sont attendues pour les vols annulés/détournés. Les colonnes de causes de retard sont massivement vides hors vols retardés, ce qui est normal.
- **Météo :** 0 % de cellules manquantes sur les fichiers archive et forecast.
- **Features :** imputation médiane pour numériques dans les pipelines linéaires ; gestion native/encodage pour modèles arborescents ; indicateurs d'absence pour certaines variables de rotation.

## Suppression des doublons
- Doublons recherchés sur la clé métier BTS : **0 ligne en doublon**.
- Côté météo : **0 doublon de timestamp** par aéroport/source.

## Filtrage des cinq aéroports
Le pipeline conserve les vols dont `Origin` appartient à `{ATL, ORD, DFW, DEN, JFK}`. Le volume passe de 7 079 061 lignes à 1 367 537 lignes.

## Conversion des dates et heures
- Les champs BTS `CRSDepTime`, `DepTime`, `CRSArrTime`, `ArrTime` sont au format HHMM local.
- Ils sont convertis en horodatages complets en combinant `FlightDate` et l'heure locale.
- Les heures locales sont converties en UTC via les fuseaux IANA des aéroports.

## Gestion des fuseaux horaires et du changement d'heure (DST)
- Fuseaux : ATL/JFK = `America/New_York`, ORD/DFW = `America/Chicago`, DEN = `America/Denver`.
- La conversion utilise des fuseaux IANA, ce qui prend en compte le DST.
- Cas sensibles gérés : heures inexistantes lors du passage à l'heure d'été, heures ambiguës lors du passage à l'heure d'hiver. La règle est documentée dans le code (`integrate.py`).

## Jointure entre les vols et les données météorologiques
- La météo est indexée par `(airport, time_utc_hour)`.
- Le vol est aligné sur l'heure UTC arrondie correspondant à son horaire.
- **Météo observée (`obs_*`) :** issue de l'archive, utilisée pour EDA/analyse rétrospective.
- **Météo prévue (`fc_*`) :** issue du Historical Forecast, utilisée pour les features du modèle.
- Variables dérivées : cumul précipitations 3 h, rafale max 3 h, indicateurs orage/neige/gel/brouillard/pluie, écart température-point de rosée.

## Stockage des données nettoyées
Artefacts principaux dans `data/processed/` : `flights_integrated.parquet`, `weather_archive.parquet`, `weather_forecast.parquet`, `legs_inbound.parquet`, `features_dataset.parquet`, `predictions_test.parquet`, `data/aerosentinel.duckdb`.

---

# 5. Analyse exploratoire des données (EDA)

## Répartition des retards
- Vols au départ des 5 aéroports : **1 367 537**.
- Vols réalisés analysés : **1 345 132**.
- Taux de retard à l'arrivée ≥ 15 min : **23,1 %**.
- Retard moyen à l'arrivée : **9,0 min**.
- 90e percentile : **49 min**.
- Taux d'annulation : **1,38 %**.
- Taux de déroutement : **0,26 %**.

*Interprétation :* près d'un vol sur quatre arrive avec au moins 15 minutes de retard. La moyenne masque des situations extrêmes.

## Retards par aéroport

| Aéroport | Vols | Taux retard | Retard moyen | P90 | Annulation |
|---|---:|---:|---:|---:|---:|
| DFW | 306 872 | 27,1 % | 13,91 min | 61 min | 1,9 % |
| ORD | 275 505 | 23,7 % | 9,88 min | 53 min | 1,4 % |
| DEN | 304 323 | 22,8 % | 7,77 min | 45 min | 1,1 % |
| JFK | 120 770 | 21,1 % | 3,95 min | 48 min | 1,9 % |
| ATL | 337 662 | 19,9 % | 6,82 min | 38 min | 1,0 % |

""".lstrip()

MD += img("eda_airports.png", "Figure 1 — Retards par aéroport (EDA)")

MD += r"""
## Retards par compagnie aérienne

| Compagnie | Vols | Taux retard | Retard moyen | P90 |
|---|---:|---:|---:|---:|
| Frontier Airlines (F9) | 49 371 | 30,2 % | 15,69 min | 67 min |
| American Airlines (AA) | 243 937 | 30,0 % | 17,50 min | 70 min |
| JetBlue (B6) | 41 081 | 28,5 % | 12,17 min | 69 min |
| Spirit Airlines (NK) | 28 360 | 27,7 % | 12,81 min | 65 min |
| Southwest (WN) | 135 405 | 24,7 % | 8,07 min | 43 min |
| Delta Air Lines (DL) | 290 430 | 18,8 % | 5,03 min | 35 min |
| Endeavor Air (9E) | 43 102 | 15,3 % | 1,96 min | 30 min |
| Republic Airways (YX) | 35 012 | 14,1 % | -1,74 min | 26 min |

*Interprétation :* les écarts entre compagnies sont importants, mais ils ne doivent pas être interprétés comme une causalité simple : le réseau, les aéroports desservis, les horaires et les types d'opérations influencent aussi ces taux.
"""
MD += img("eda_carriers.png", "Figure 2 — Retards par compagnie (EDA)")

MD += r"""
## Retards selon les heures et les jours
- **Heure la plus à risque :** 20 h (32,6 %).
- **Jour le plus à risque :** vendredi (25,5 %).
- **Mois le plus à risque :** juillet (33,5 %).

*Interprétation :* les retards augmentent souvent en fin de journée à cause de l'effet de propagation. Les périodes de forte demande accentuent la pression opérationnelle.
"""
MD += img("eda_time.png", "Figure 3 — Retards par heure / jour / mois")
MD += img("eda_heatmap.png", "Figure 4 — Heatmap jour × heure")

MD += r"""
## Analyse des facteurs météorologiques
Analyse rétrospective sur observations (`obs_*`).

**Précipitations**

| Classe | Vols | Taux retard | Retard moyen |
|---|---:|---:|---:|
| 0 mm | 1 181 312 | 21,1 % | 6,74 min |
| 0–0,1 mm | 52 078 | 32,3 % | 19,23 min |
| 0,1–1 mm | 71 801 | 37,2 % | 25,19 min |
| 1–3 mm | 25 449 | 43,0 % | 31,44 min |
| > 3 mm | 13 761 | 48,2 % | 40,38 min |

**Rafales**

| Classe | Vols | Taux retard | Retard moyen |
|---|---:|---:|---:|
| < 20 km/h | 445 702 | 19,8 % | 5,74 min |
| 20–30 km/h | 456 708 | 22,6 % | 8,61 min |
| 30–40 km/h | 275 656 | 25,2 % | 11,01 min |
| 40–50 km/h | 117 807 | 27,9 % | 13,79 min |
| ≥ 50 km/h | 48 528 | 33,4 % | 20,20 min |

**Corrélations Spearman avec le retard à l'arrivée (min)** : `precip_next3h` (0,140), `precipitation` (0,131), `pressure_msl` (-0,112), `rain` (0,111), `temperature_2m` (0,099), `snowfall` (0,089), `wind_gusts_10m` (0,075). *Association descriptive, pas preuve de causalité.*
"""
MD += img("eda_weather.png", "Figure 5 — Météo observée et retards")

MD += r"""
## Analyse des causes de retard déclarées dans BTS

| Cause | Minutes | Part |
|---|---:|---:|
| Late aircraft | 8 548 663 | 39,8 % |
| Carrier | 7 672 803 | 35,7 % |
| NAS | 3 901 618 | 18,1 % |
| Weather | 1 353 167 | 6,3 % |
| Security | 24 706 | 0,1 % |

*Interprétation :* la météo déclarée BTS n'est qu'une partie des retards. Les retards se propagent aussi par rotation avion (`late aircraft`) et contraintes compagnie/NAS. Ces colonnes sont **post-vol** et ne servent jamais de features.

---

# 6. Développement des modèles prédictifs

## Définition du problème de classification
Le problème est formulé comme une **classification binaire supervisée** : prédire si un vol va subir un retard à l'arrivée significatif. La sortie opérationnelle est une **probabilité calibrée** et un **niveau de risque** (Faible / Modéré / Élevé).

## Définition de la cible
- `is_delayed = 1` si `ArrDelay >= 15` minutes.
- `is_delayed = 0` sinon.
- Seuil retenu : **15 minutes**, standard courant dans l'analyse des retards aériens.

## Définition du moment de prédiction
- **T = départ programmé − 2 heures**.
- Toute feature doit être disponible à cet instant. Cette contrainte guide toute la conception du dataset.

## Sélection des variables explicatives disponibles à ce moment-là
Variables utilisées (groupes) :
- **Calendrier/horaire :** heure de départ, jour de semaine, mois, week-end, heure de pointe, fenêtre vacances.
- **Vol programmé :** distance, durée prévue, compagnie, origine, destination.
- **Météo prévue :** variables `fc_*` issues du Historical Forecast, indicateurs orage/neige/gel/brouillard/pluie, écart temp-point de rosée, cumul pluie 3 h, rafale max 3 h.
- **Historique :** taux de retard route 28 j, volume route, taux compagnie-origine 28 j, taux origine-heure 28 j, taux origine 7 j.
- **État temps réel aéroport :** départs effectués dans les 3 h avant T, taux de retard départ 3 h, retard moyen départ 3 h.
- **Rotation avion :** statut du vol précédent connu à T, retard arrivée/départ précédent connu, retard entrant, temps d'escale programmé, marge après avion entrant.

Variables explicitement exclues : tout ce qui est post-vol (`ArrDelay`, `ArrDel15`, causes BTS, `ActualElapsedTime`, `TaxiOut`, etc.) ; les événements de départ réel comme feature directe hors logique « connu à T » ; la météo observée `obs_*` comme feature du modèle.

## Feature Engineering
- Agrégations historiques calculées sur les jours précédents uniquement.
- État aéroport calculé avec `actual_dep_utc <= T`.
- Rotation avion calculée avec l'état connu à T (avion arrivé, en vol ou non observé).
- Encodage catégoriel : One-Hot pour modèles linéaires, OrdinalEncoder avec regroupement des catégories rares pour arbres.
- Imputation médiane + indicateurs de valeurs manquantes pour les modèles linéaires.
- Garde-fou `assert_no_leakage()` : lève une erreur si une colonne interdite ou préfixe interdit (`arr_`, `post_`, `actual_`, `obs_`, `taxi_`) est utilisé.

## Séparation chronologique Train / Validation / Test

| Split | Période | Vols | Rôle |
|---|---|---:|---|
| Train | 2024-01-01 → 2024-08-31 | 887 774 | apprentissage |
| Validation | 2024-09-01 → 2024-10-31 | 234 976 | choix modèle + calibration + seuil |
| Test | 2024-11-01 → 2024-12-31 | 222 382 | évaluation finale, jamais utilisé pour choisir |

*Justification :* un split aléatoire mélangerait futur et passé et surestimerait la performance. Le split temporel simule une mise en production réelle.

## Entraînement et comparaison des modèles
Modèles comparés : Logistic Regression (baseline), Random Forest, HistGradientBoosting, XGBoost, LightGBM. Sélection sur la **PR-AUC validation**.

| Modèle | Fit (s) | ROC-AUC val | PR-AUC val | Brier val | ROC-AUC test | PR-AUC test | Brier test |
|---|---:|---:|---:|---:|---:|---:|---:|
| **LightGBM** | 68,6 | 0,776 | **0,488** | 0,101 | 0,794 | 0,596 | 0,116 |
| XGBoost | 52,8 | 0,776 | 0,486 | 0,101 | 0,793 | 0,579 | 0,118 |
| HistGradientBoosting | 75,9 | 0,773 | 0,484 | 0,102 | 0,793 | 0,592 | 0,117 |
| Random Forest | 37,4 | 0,764 | 0,466 | 0,104 | 0,785 | 0,573 | 0,120 |
| Logistic Regression | 18,6 | 0,723 | 0,358 | 0,114 | 0,745 | 0,478 | 0,132 |

**Modèle retenu : LightGBM** (meilleure PR-AUC validation).

## Optimisation du modèle final
- **Calibration isotonique** ajustée sur la validation (`CalibratedClassifierCV`, méthode isotonic, cv="prefit").
- **Seuil de décision** choisi par maximisation du F1 sur validation : `0,239`.
- **Niveaux de risque** : Faible < 19,6 % ; Modéré < 52,2 % ; Élevé ≥ 52,2 %.

## Évaluation

### Résultats test (modèle retenu, calibré)

| Métrique | Valeur |
|---|---:|
| ROC-AUC | 0,794 |
| PR-AUC | 0,589 |
| Precision | 0,493 |
| Recall | 0,590 |
| F1-score | 0,537 |
| Brier score | 0,116 |
| ECE | 0,010 |
| Base rate test | 0,195 |
| Seuil | 0,239 |

### Références (baselines) sur test

| Baseline | ROC-AUC | PR-AUC | Brier |
|---|---:|---:|---:|
| Base rate constante | 0,500 | 0,195 | 0,162 |
| Historique route uniquement | 0,583 | 0,247 | 0,156 |

*Interprétation :* le modèle apporte un gain clair par rapport à des heuristiques simples. L'ECE faible indique une bonne calibration. Le compromis precision/recall montre que le modèle capture une partie importante des retards mais génère aussi des alertes à confirmer humainement.
"""
MD += img("model_evaluation.png", "Figure 6 — Évaluation du modèle (ROC, PR, calibration, matrice de confusion)")

MD += r"""
---

# 7. Interprétabilité du modèle – Explainable AI

## Pourquoi rendre les prédictions explicables ?
Dans un contexte opérationnel, une probabilité seule n'est pas suffisante. Les équipes doivent comprendre pourquoi un vol est jugé risqué, vérifier la plausibilité du signal, et décider d'une action. L'explicabilité améliore la confiance, l'auditabilité et l'usage responsable du modèle.

## Présentation de SHAP / Shapley
AeroSentinel AI utilise des **valeurs de Shapley par échantillonnage de permutations** pour expliquer les prédictions locales sur l'échelle de probabilité calibrée. Cette approche fonctionne avec le modèle retenu, produit des contributions additives (`somme(contributions) + base ≈ probabilité prédite`) et permet une lecture globale et locale. Si `shap` est installé, un graphique summary complémentaire peut être généré.

## Identification des facteurs qui influencent les prédictions

| Rang | Feature | Groupe | Importance moyenne absolue |
|---:|---|---|---:|
| 1 | Marge restante après l'avion entrant | Rotation avion | 0,0999 |
| 2 | Heure de départ | Horaire/calendrier | 0,0411 |
| 3 | Part de départs en retard (3 h avant T) | État aéroport temps réel | 0,0316 |
| 4 | Taux de retard récent compagnie-origine | Historique retards | 0,0300 |
| 5 | Temps d'escale programmé | Rotation avion | 0,0277 |
| 6 | Distance | Vol | 0,0178 |
| 7 | Point de rosée prévu | Météo prévue | 0,0157 |
| 8 | Compagnie | Vol | 0,0150 |
| 9 | Taux de retard récent sur la route | Historique retards | 0,0150 |
| 10 | Cumul pluie prévu 3 h | Météo prévue | 0,0142 |

## Explication globale du modèle
Globalement, le modèle combine quatre familles de signaux : **rotation avion** (marge courte après avion entrant), **horaire/congestion** (heure, dégradation récente de l'aéroport), **historique** (route/compagnie/aéroport), et **météo prévue** (pluie, rafales, visibilité, pression, point de rosée).

## Explication individuelle d'un vol
Pour un vol donné, le dashboard et l'Agent 2 affichent : probabilité calibrée et niveau de risque ; référence (taux de base entraînement) ; facteurs qui augmentent le risque ; facteurs qui diminuent le risque ; contribution par famille de variables ; avertissement : contributions du modèle, pas causes certaines.

## Exemple concret d'interprétation
*Exemple issu de la démo console générée (`reports/figures/demo_explanation.png`) :*
- Vol analysé : `20241231-F91872-JFKMIA-0804`.
- Risque estimé : **59 %** (niveau Élevé), au-dessus du taux moyen d'entraînement (26 %).
- Facteurs augmentant le risque : compagnie F9 (+4,3 pts), retard moyen récent des départs (+3,4 pts), cumul pluie prévu 3 h (+2,3 pts).
- Facteurs diminuant le risque : heure de départ 8 h (-6,0 pts), marge après avion entrant 1 163 min (-5,4 pts), pas de retard entrant connu (-3,7 pts).
- Lecture : le vol part tôt et dispose d'une bonne marge, mais le profil compagnie/contexte récent et la pluie prévue tirent le risque vers le haut. Recommandation : surveillance standard renforcée sur météo et rotation, sans conclure à une cause certaine.
"""
MD += img("demo_explanation.png", "Figure 7 — Explication locale SHAP (exemple de vol)")
MD += img("explain_global.png", "Figure 8 — Importance globale des variables (SHAP/permutation)")

MD += r"""
---

# 8. Conception des agents IA

## 8.1. Agent Flight & Weather Analyst

**Rôle.** Agent d'analyse descriptive. Il répond aux questions sur les retards, aéroports, compagnies, heures, météo et facteurs observés. Il ne prédit pas un vol précis.

**Outils.** `airport_delay_ranking`, `compare_airports`, `carrier_delay_ranking`, `delay_by_hour`, `delay_by_month`, `precipitation_impact`, `wind_impact`, `delay_drivers`, `extreme_delays`, `run_sql` (SELECT/WITH uniquement, garde-fou mots-clés interdits).

**Comportement.** Chaque chiffre cité provient d'un appel d'outil. Mode par défaut : règles déterministes. Mode optionnel LLM : boucle tool-use avec garde-fous ; repli en mode règles si l'API échoue. Les réponses distinguent association descriptive et causalité.

## 8.2. Agent ML Risk & Decision Advisor

**Rôle.** Agent prédictif et décisionnel. Il analyse un vol précis, calcule le risque, explique la prédiction, simule des scénarios what-if et propose des actions de surveillance.

**Outils.** `find_flights`, `predict_risk`, `explain_prediction`, `what_if`, `recommend_actions`, `model_card`.

**Règles de prudence.** Ne jamais inventer de prédiction. Ne jamais affirmer une cause certaine. Présenter les what-if comme simulations du modèle. Indiquer l'horizon : 2 h avant départ programmé.

## 8.3. Orchestration des agents

**Architecture multi-agents.** L'Orchestrator (`agents/orchestrator.py`) reçoit la question. Routage : si la question contient un vol précis/date+heure+origine ou un mot-clé prédictif (`risque`, `prédire`, `ce vol`, `what-if`, etc.), il route vers l'Advisor ; sinon vers l'Analyst. La fonction `briefing(flight_id)` combine les deux agents : contexte Analyst puis décision Advisor.

**Circulation des informations.** Question utilisateur → Orchestrator → Agent → outils Python (DataFrames/DuckDB/modèle/SHAP) → réponse formatée avec outils utilisés → affichage dashboard.

**Gestion des erreurs et prévention des réponses non fondées.** Validation des entrées (aéroports du périmètre, identifiants de vol). `run_sql` refuse toute requête non SELECT/WITH et les mots-clés dangereux. Exceptions outil renvoyées comme erreur structurée. Repli LLM → règles si l'API LLM échoue. Les réponses incluent des avertissements sur les limites.

---

# 9. Développement du tableau de bord

## Présentation de Streamlit
Le dashboard est développé avec **Streamlit** pour sa capacité à transformer rapidement un pipeline data/ML en application interactive. Plotly est utilisé pour les graphiques interactifs, et un module `app/ui.py` applique un thème « tour de contrôle » sombre.

## Vue générale des indicateurs
**Espace Executive Overview** : cartes KPI (vols analysés, taux retard ≥ 15 min, retard moyen, annulations, déroutements), courbe mensuelle du taux de retard, barres par aéroport, heatmap jour × heure. Filtres globaux sidebar : aéroports, compagnies, période.
"""
MD += img("dashboard_executive_overview.jpeg", "Figure 9 — Dashboard : Executive Overview")

MD += r"""
## Module d'analyse aérienne et météorologique
**Espace Flight & Weather Analytics** : onglet Compagnies (taux de retard par compagnie), Heures et jours (profil horaire et jour de semaine), Météo (précipitations, rafales, corrélations Spearman ; message explicite : météo observée = analyse rétrospective), Situations extrêmes (plus gros retards, causes déclarées BTS).
"""
MD += img("dashboard_flight_weather_analytics.jpeg", "Figure 10 — Dashboard : Flight & Weather Analytics")

MD += r"""
## Module de prédiction
**Espace Predictive Intelligence** : sélection aéroport, compagnie, date, vol ; jauge de risque calibré ; cartes (risque estimé, taux de base, écart, modèle) ; graphique SHAP local (facteurs qui augmentent/diminuent) ; contribution par famille de variables ; importance globale et évaluation du modèle en expander ; rejeu historique si le vol appartient à une période connue.
"""
MD += img("dashboard_predictive_intelligence.jpeg", "Figure 11 — Dashboard : Predictive Intelligence")

MD += r"""
## Centre de décision multi-agents
**Espace AI Decision Center** : cartes de présentation des deux agents et de leurs outils ; bouton **Briefing collaboratif** (Agent 1 puis Agent 2 sur un même vol) ; chat libre avec exemples de questions ; affichage de l'agent, du mode, des outils appelés ; onglet **What-if** (sliders rafales, précipitations, heure, visibilité ; recalcul du risque ; courbe de sensibilité). Avertissement : simulation du modèle, pas causalité, pas prévision météo réelle.
"""
MD += img("dashboard_ai_decision_center.jpeg", "Figure 12 — Dashboard : AI Decision Center (briefing des deux agents)")

MD += r"""
## Filtres et interactions
Filtres sidebar persistants : aéroports, compagnies, période. Sélection de vol pour prédiction et what-if. Questions pré-remplies pour la démo. Effacement de conversation. État système visible : horizon 2 h, cible, validation temporelle, agents.

---

# 10. Tests et évaluation globale

## Tests des pipelines
Le projet contient des tests `pytest` (44 tests au total après ajout Zoho), exécutés sur un mini-projet synthétique généré en fixture de session. Ils couvrent : génération de données synthétiques ; intégration ; création du dataset de features ; entraînement et sauvegarde modèle ; explications SHAP.

## Tests de qualité des données
Vérification de l'inventaire et des rapports qualité. Contrôles de cohérence : doublons, timestamps météo, plages de valeurs, colonnes attendues. Vérification que les colonnes post-vol ne passent pas dans les features.

## Évaluation des modèles
Comparaison multi-modèles sur validation. Évaluation finale sur test temporel. Métriques : ROC-AUC, PR-AUC, Precision, Recall, F1, Brier, ECE. Baselines : taux de base constant, historique route. Analyse par sous-groupes (aéroport, compagnie, mois).

## Vérification de la cohérence des agents
Les outils renvoient des structures `source + rows/result`. `run_sql` est testé/contraint à SELECT/WITH. L'orchestrateur route les questions prédictives vers l'Advisor. En cas d'échec LLM, repli en mode règles. Les réponses incluent les outils appelés, ce qui rend la réponse auditable.

## Tests du dashboard
Vérification manuelle en navigateur via l'outil browser : chargement des 4 espaces, présence du hero, KPI, jauge, SHAP, briefing des deux agents, chat, what-if. Capture d'écran des quatre espaces. Aucune erreur applicative bloquante observée lors du test visuel.

## Limites et difficultés rencontrées
- **Fuite d'information potentielle :** risque majeur traité par garde-fous, split temporel et séparation obs/fc.
- **Volumétrie BTS :** fichiers volumineux, ingestion longue ; besoin de stockage et de traitement efficace.
- **Météo grille vs piste :** Open-Meteo n'est pas un METAR de piste.
- **Historical Forecast :** meilleure estimation recomposée, pas la prévision exacte émise à T.
- **Dérive temporelle :** la période test (nov-déc) a un taux de base différent (hiver/fêtes).
- **Interprétation :** SHAP et what-if décrivent le comportement du modèle, pas des causalités réelles.
- **Agents LLM :** dépendance à une clé API et au comportement du modèle ; le mode règles garantit une démo robuste.
- **Zoho :** l'API/iframe dépend de l'offre et des autorisations du compte ; le dry-run CSV garantit une démo hors ligne.

---

# 11. Conclusion et perspectives

## Bilan du travail réalisé
AeroSentinel AI couvre l'ensemble de la chaîne Data & AI : ingestion BTS/Open-Meteo, contrôle qualité, intégration temporelle rigoureuse, EDA, feature engineering anti-fuite, entraînement de modèles comparés, calibration, explicabilité SHAP, deux agents spécialisés, orchestration, dashboard Streamlit et export BI Zoho. Le projet répond à la question produit en fournissant un risque, des facteurs explicatifs et des pistes de surveillance.

## Contributions du projet
- **Rigueur scientifique :** horizon 2 h, météo prévue pour la prédiction, split temporel, calibration, garde-fou anti-fuite.
- **Valeur opérationnelle :** lecture par vol, par aéroport, par compagnie, avec niveau de risque.
- **Transparence :** explications SHAP locales/globales et avertissements.
- **Aide à la décision :** agents, briefing collaboratif, what-if, export BI.
- **Reproductibilité :** pipeline scripté, artefacts sauvegardés, tests automatisés.

## Limites de la solution
- Périmètre limité à 5 aéroports de départ, année 2024.
- Pas de données temps réel réelles en production (METAR, ATC, files d'attente, équipages).
- Historical Forecast approximant les prévisions disponibles à T.
- Le modèle n'est pas causal ; il estime une probabilité statistique.
- Performance modérée mais utile (PR-AUC 0,589, F1 0,537) : à utiliser comme outil d'aide, pas comme décision automatique.

## Améliorations possibles
- **Données :** ajouter METAR/TAF, données ATC, capacité piste, connexions passagers, équipages, maintenance.
- **Prévisions :** intégrer des archives de prévisions réellement émises à l'horizon H-2.
- **Périmètre :** étendre à d'autres aéroports, plusieurs années, vols d'arrivée.
- **Modélisation :** optimisation coût-métier, seuils par aéroport, modèles séquentiels, monitoring de dérive.
- **Produit :** shortlist opérationnelle top-K, mémo de décision PDF auditable, leviers contrôlables (échange appareil, créneau).
- **Déploiement :** API FastAPI, conteneurisation Docker, CI/CD, déploiement cloud, authentification, monitoring.
- **BI :** synchronisation planifiée Zoho, dashboards managers, gouvernance des accès.

---

# Annexes

## A. Dictionnaire des variables (extrait)

### BTS (brut / intégré)

| Variable | Description | Type | Usage |
|---|---|---|---|
| flight_date | Date du vol | date | clé temporelle |
| carrier | Code compagnie | string | feature / analyse |
| tail_number | Immatriculation | string | rotation avion |
| flight_number | Numéro de vol | string/int | identification |
| origin | Aéroport départ | string | filtre périmètre |
| dest | Aéroport arrivée | string | feature/analyse |
| crs_dep_time | Départ programmé HHMM local | int | calcul horaire |
| dep_time | Départ réel HHMM local | float | audit/post-départ |
| dep_delay | Retard départ min | float | audit/rotation connue à T |
| arr_delay | Retard arrivée min | float | cible/post-vol |
| arr_del15 | Retard arrivée ≥ 15 min | 0/1 | cible |
| cancelled | Annulation | 0/1 | statut |
| diverted | Déroutement | 0/1 | statut |
| distance | Distance miles | float | feature |
| crs_elapsed_time | Durée prévue min | float | feature |
| post_*_delay | Causes BTS | float | EDA uniquement |

### Météo

| Variable | Description | Unité | Source |
|---|---|---|---|
| temperature_2m | Température à 2 m | °C | archive/forecast |
| relative_humidity_2m | Humidité relative | % | archive/forecast |
| dew_point_2m | Point de rosée | °C | archive/forecast |
| precipitation | Précipitations | mm | archive/forecast |
| rain | Pluie | mm | archive/forecast |
| snowfall | Neige | cm | archive/forecast |
| weather_code | Code WMO | code | archive/forecast |
| pressure_msl | Pression mer | hPa | archive/forecast |
| cloud_cover | Nuages totaux | % | archive/forecast |
| cloud_cover_low | Nuages bas | % | archive/forecast |
| wind_speed_10m | Vent | km/h | archive/forecast |
| wind_direction_10m | Direction vent | degrés | archive/forecast |
| wind_gusts_10m | Rafales | km/h | archive/forecast |
| visibility | Visibilité | m | forecast uniquement |

## B. Extraits de code importants

### B.1. Garde-fou anti-fuite (`src/aerosentinel/features.py`)
```python
_FORBIDDEN_PREFIXES = ("arr_", "post_", "actual_", "obs_", "taxi_")

def assert_no_leakage(feature_cols: list[str]) -> None:
    forbidden = set(POST_FLIGHT_COLUMNS) | set(DEPARTURE_EVENT_COLUMNS) | {TARGET}
    bad = [c for c in feature_cols
           if c in forbidden or c.startswith(_FORBIDDEN_PREFIXES)]
    if bad:
        raise ValueError(f"Fuite d'information : variables interdites comme features : {bad}")
```

### B.2. Split temporel (`src/aerosentinel/modeling.py`)
```python
def temporal_split(df: pd.DataFrame, train_end: str = TRAIN_END, val_end: str = VAL_END):
    d = df["flight_date"]
    train = d <= pd.Timestamp(train_end)
    val = (d > pd.Timestamp(train_end)) & (d <= pd.Timestamp(val_end))
    test = d > pd.Timestamp(val_end)
    return train, val, test
```

### B.3. Validation SQL en lecture seule (`src/aerosentinel/agents/tools.py`)
```python
_FORBIDDEN_SQL = re.compile(
    r"\b(insert|update|delete|drop|alter|create|attach|detach|copy|pragma|install|load|export|import|"
    r"call|set|truncate|replace|merge|vacuum|read_csv|read_parquet|read_json|glob|http|httpfs)\b", re.I)

def validate_select_only(sql: str) -> str:
    s = s.rstrip(";").strip()
    if ";" in s: raise ValueError("Une seule requête autorisée.")
    if not re.match(r"^(select|with)\b", s, re.I):
        raise ValueError("Seules les requêtes SELECT/WITH sont autorisées.")
    if _FORBIDDEN_SQL.search(s):
        raise ValueError("Mot-clé interdit.")
    return s
```

### B.4. Export Zoho dry-run / push (`scripts/sync_zoho.py`)
```bash
python scripts/sync_zoho.py            # dry-run : CSV + manifest.json
python scripts/sync_zoho.py --push     # import API Zoho Analytics v2
python scripts/sync_zoho.py --push --only risk_shortlist
```

## C. Configuration des API

### Open-Meteo
- Archive : `https://archive-api.open-meteo.com/v1/archive`
- Historical Forecast : `https://historical-forecast-api.open-meteo.com/v1/forecast`
- Paramètres principaux : `latitude`, `longitude`, `start_date`, `end_date`, `hourly`, `timezone=UTC`.

### Zoho Analytics (v2)
- Auth : `POST https://{accounts_host}/oauth/v2/token` (`refresh_token`, `client_id`, `client_secret`, `grant_type=refresh_token`).
- Import : `POST https://analyticsapi.zoho.com/restapi/v2/workspaces/<workspace-id>/data`
- `CONFIG` JSON : `tableName`, `fileType=csv`, `autoIdentify=true`, `importType=TRUNCATEADD|APPEND`.
- Headers : `ZANALYTICS-ORGID`, `Authorization: Zoho-oauthtoken <access_token>`.
- Variables d'env : `ZOHO_CLIENT_ID`, `ZOHO_CLIENT_SECRET`, `ZOHO_REFRESH_TOKEN`, `ZOHO_ORG_ID`, `ZOHO_WORKSPACE_ID`.

## D. Résultats détaillés des modèles

### Comparaison validation/test

| Modèle | PR-AUC val | ROC-AUC test | PR-AUC test | Brier test |
|---|---:|---:|---:|---:|
| LightGBM | 0,488 | 0,794 | 0,596 | 0,116 |
| XGBoost | 0,486 | 0,793 | 0,579 | 0,118 |
| HistGradientBoosting | 0,484 | 0,793 | 0,592 | 0,117 |
| Random Forest | 0,466 | 0,785 | 0,573 | 0,120 |
| Logistic Regression | 0,358 | 0,745 | 0,478 | 0,132 |

### Test calibré (LightGBM)
ROC-AUC 0,794 ; PR-AUC 0,589 ; Precision 0,493 ; Recall 0,590 ; F1 0,537 ; Brier 0,116 ; ECE 0,010.

## E. Graphiques complémentaires
Les figures sont intégrées dans les sections correspondantes (EDA, modélisation, SHAP, dashboard). Fichiers source dans `reports/figures/`.

## F. Documentation technique
- `README.md` : démarrage, structure, démo, Zoho.
- `docs/ARCHITECTURE.md` : architecture, anti-fuite, limites.
- `docs/DEMO.md` : déroulé de soutenance/démo.
- `docs/ZOHO_ANALYTICS.md` : configuration et synchronisation Zoho.
- `reports/quality_report.md`, `reports/eda_report.md`, `reports/model_report.md`.
- `tests/` : suite de tests automatisés (44 tests).
"""

md_path.write_text(MD, encoding="utf-8")
body = markdown.markdown(MD, extensions=["extra", "toc", "sane_lists"])
css = """
@page { size: A4; margin: 18mm 16mm 18mm 16mm; }
body { font-family: "Segoe UI", Arial, sans-serif; font-size: 10.5pt; line-height: 1.45; color: #17212b; }
h1 { color:#0b3d62; border-bottom:2px solid #0b3d62; padding-bottom:4px; page-break-before: always; }
h1:first-of-type { page-break-before: avoid; font-size: 24pt; }
h2 { color:#124e78; margin-top:1.2em; }
h3 { color:#1b5f8a; margin-top:1em; }
table { border-collapse: collapse; width:100%; margin: 10px 0 14px; font-size:9.5pt; }
th,td { border:1px solid #c9d6e2; padding:5px 6px; vertical-align:top; }
th { background:#eaf2f8; }
code, pre { font-family: Consolas, "Courier New", monospace; font-size:9pt; }
pre { background:#f5f7fa; border:1px solid #dce5ee; padding:10px; white-space:pre-wrap; word-break:break-word; }
blockquote { border-left:4px solid #3fd0d4; margin:10px 0; padding:8px 12px; background:#f3fbfc; }
figure { margin:14px 0 18px; page-break-inside: avoid; }
img { max-width:100%; height:auto; border:1px solid #dce5ee; box-shadow:0 1px 4px rgba(0,0,0,.08); }
figcaption { font-size:9pt; color:#425466; margin-top:4px; font-style:italic; }
.note { background:#fff8e6; border:1px solid #efd48a; padding:10px 12px; border-radius:6px; margin:10px 0 16px; }
hr { border:none; border-top:1px solid #dce5ee; margin:18px 0; }
a { color:#0b63a5; text-decoration:none; }
"""
html_doc = f"""<!doctype html><html lang="fr"><head><meta charset="utf-8"><title>Rapport Technique AeroSentinel AI</title><style>{css}</style></head><body>{body}</body></html>"""
html_path.write_text(html_doc, encoding="utf-8")

edge = r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"
chrome = r"C:\Program Files\Google\Chrome\Application\chrome.exe"
browser = edge if pathlib.Path(edge).exists() else chrome
cmd = [browser, "--headless=new", "--disable-gpu", "--no-pdf-header-footer", f"--print-to-pdf={pdf_path}", str(html_path)]
subprocess.run(cmd, check=True, capture_output=True, text=True)
print("MD", md_path, md_path.stat().st_size)
print("HTML", html_path, html_path.stat().st_size)
print("PDF", pdf_path, pdf_path.stat().st_size)
