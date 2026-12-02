# Rapport d'analyse exploratoire — Phase 3

## 1. Indicateurs globaux

- Vols au départ des 5 aéroports : **1,367,537** (dont 1,345,132 réalisés)
- Taux de retard à l'arrivée ≥ 15 min : **23.1%**
- Retard moyen : **9.0 min** ; 90ᵉ percentile : **49 min**
- Annulations : **1.38%** ; déroutements : **0.26%**

## 2. Aéroports

![](figures/eda_airports.png)

**DFW** a le taux de retard le plus élevé (27.1%), **ATL** le plus faible (19.9%).

| airport | flights | delay_rate | avg_arr_delay | p90_arr_delay | cancel_rate |
|---|---|---|---|---|---|
| DFW | 306872 | 0.271 | 13.91 | 61 | 0.019 |
| ORD | 275505 | 0.237 | 9.88 | 53 | 0.014 |
| DEN | 304323 | 0.228 | 7.77 | 45 | 0.011 |
| JFK | 120770 | 0.211 | 3.95 | 48 | 0.019 |
| ATL | 337662 | 0.199 | 6.82 | 38 | 0.010 |

## 3. Compagnies

![](figures/eda_carriers.png)

Parmi les compagnies de plus de 200 vols, **Frontier Airlines** est la plus affectée (30.2%) et **Republic Airways** la moins affectée (14.1%).

| carrier | flights | delay_rate | avg_arr_delay | p90_arr_delay | carrier_name |
|---|---|---|---|---|---|
| F9 | 49371 | 0.302 | 15.69 | 67 | Frontier Airlines |
| AA | 243937 | 0.300 | 17.50 | 70 | American Airlines |
| HA | 363 | 0.287 | 8.36 | 38 | Hawaiian Airlines |
| B6 | 41081 | 0.285 | 12.17 | 69 | JetBlue |
| G4 | 437 | 0.281 | 13.92 | 62.40 | Allegiant Air |
| NK | 28360 | 0.277 | 12.81 | 65 | Spirit Airlines |
| WN | 135405 | 0.247 | 8.07 | 43 | Southwest Airlines |
| AS | 12719 | 0.246 | 5.75 | 44 | Alaska Airlines |
| OH | 11444 | 0.228 | 15.42 | 62 | PSA Airlines |
| UA | 204192 | 0.217 | 7.32 | 48 | United Airlines |
| OO | 146287 | 0.213 | 8.95 | 50 | SkyWest Airlines |
| MQ | 102992 | 0.211 | 5.69 | 41 | Envoy Air |
| DL | 290430 | 0.188 | 5.03 | 35 | Delta Air Lines |
| 9E | 43102 | 0.153 | 1.96 | 30 | Endeavor Air |
| YX | 35012 | 0.141 | -1.74 | 26 | Republic Airways |

## 4. Temps : heures, jours, saisons

![](figures/eda_time.png)

![](figures/eda_heatmap.png)

Le créneau le plus à risque est **20 h** (32.6%), le jour **Ven** (25.5%) et le mois **Juil** (33.5%).

## 5. Météo et retards (observations — analyse rétrospective)

![](figures/eda_weather.png)

### Précipitations

| bin | flights | delay_rate | avg_arr_delay |
|---|---|---|---|
| 0 mm | 1181312 | 0.211 | 6.74 |
| 0–0,1 mm | 52078 | 0.323 | 19.23 |
| 0,1–1 mm | 71801 | 0.372 | 25.19 |
| 1–3 mm | 25449 | 0.430 | 31.44 |
| > 3 mm | 13761 | 0.482 | 40.38 |

### Rafales

| bin | flights | delay_rate | avg_arr_delay |
|---|---|---|---|
| < 20 km/h | 445702 | 0.198 | 5.74 |
| 20–30 | 456708 | 0.226 | 8.61 |
| 30–40 | 275656 | 0.252 | 11.01 |
| 40–50 | 117807 | 0.279 | 13.79 |
| ≥ 50 km/h | 48528 | 0.334 | 20.20 |

### Corrélations de Spearman avec le retard à l'arrivée (minutes)

| variable | spearman_vs_arr_delay | n |
|---|---|---|
| precip_next3h | 0.140 | 1344401 |
| precipitation | 0.131 | 1344401 |
| pressure_msl | -0.112 | 1344401 |
| rain | 0.111 | 1344401 |
| temperature_2m | 0.099 | 1344401 |
| dew_point_2m | 0.094 | 1344401 |
| cloud_cover_low | 0.093 | 1344401 |
| cloud_cover | 0.091 | 1344401 |
| snowfall | 0.089 | 1344401 |
| wind_gusts_10m | 0.075 | 1344401 |
| gust_max_next3h | 0.065 | 1344401 |
| wind_speed_10m | 0.051 | 1344401 |
| wind_direction_10m | -0.015 | 1344401 |
| relative_humidity_2m | 0.014 | 1344401 |

La variable la plus associée est **precip_next3h** (ρ = 0.140). *Association descriptive, pas une preuve de causalité.*

## 6. Causes déclarées (BTS, descriptif uniquement)

Ces causes sont connues **après** le vol : elles ne servent pas de variables du modèle.

| cause | minutes | share |
|---|---|---|
| late_aircraft | 8,548,663 | 0.398 |
| carrier | 7,672,803 | 0.357 |
| nas | 3,901,618 | 0.181 |
| weather | 1,353,167 | 0.063 |
| security | 24,706 | 0.001 |

## 7. Situations extrêmes

| flight_id | flight_date | origin | dest | carrier | dep_hour_local | arr_delay | obs_precipitation | obs_wind_gusts_10m |
|---|---|---|---|---|---|---|---|---|
| 20241130-AA482-ORDDFW-0600 | 2024-11-30 00:00:00 | ORD | DFW | AA | 6 | 2,418 | 0 | 28.40 |
| 20240819-AA701-ATLCLT-0510 | 2024-08-19 00:00:00 | ATL | CLT | AA | 5 | 2,390 | 0 | 19.10 |
| 20240706-AA210-ATLDFW-1107 | 2024-07-06 00:00:00 | ATL | DFW | AA | 11 | 2,241 | 0.100 | 19.10 |
| 20240924-AA2710-ORDCLT-0724 | 2024-09-24 00:00:00 | ORD | CLT | AA | 7 | 2,206 | 0.200 | 10.10 |
| 20240815-AA181-DFWPHX-0715 | 2024-08-15 00:00:00 | DFW | PHX | AA | 7 | 2,114 | 0 | 21.20 |
| 20240402-AA1718-ATLCLT-0708 | 2024-04-02 00:00:00 | ATL | CLT | AA | 7 | 2,029 | 0 | 25.60 |
| 20240729-AA2672-DENPHL-0853 | 2024-07-29 00:00:00 | DEN | PHL | AA | 8 | 2,012 | 0 | 19.80 |
| 20240730-AA903-ORDDCA-2030 | 2024-07-30 00:00:00 | ORD | DCA | AA | 20 | 1,958 | 0 | 6.80 |
| 20240622-AA1230-ATLPHX-0810 | 2024-06-22 00:00:00 | ATL | PHX | AA | 8 | 1,885 | 0 | 15.10 |
| 20241122-OH5370-ATLDCA-0605 | 2024-11-22 00:00:00 | ATL | DCA | OH | 6 | 1,873 | 0 | 36.70 |
