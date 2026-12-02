# Rapport de qualité des données — Phase 1

## 1. Inventaire des datasets

| dataset | file | rows | columns_in_file | columns_kept | size_mb | date_min | date_max |
|---|---|---|---|---|---|---|---|
| BTS | BTS_2024_01.csv | 547271 | 110 | 26 | 235.40 | 2024-01-01 | 2024-01-31 |
| BTS | BTS_2024_02.csv | 519221 | 110 | 26 | 223.55 | 2024-02-01 | 2024-02-29 |
| BTS | BTS_2024_03.csv | 591767 | 110 | 26 | 255.27 | 2024-03-01 | 2024-03-31 |
| BTS | BTS_2024_04.csv | 582185 | 110 | 26 | 250.99 | 2024-04-01 | 2024-04-30 |
| BTS | BTS_2024_05.csv | 609743 | 110 | 26 | 263.58 | 2024-05-01 | 2024-05-31 |
| BTS | BTS_2024_06.csv | 611132 | 110 | 26 | 264.01 | 2024-06-01 | 2024-06-30 |
| BTS | BTS_2024_07.csv | 634613 | 110 | 26 | 274.17 | 2024-07-01 | 2024-07-31 |
| BTS | BTS_2024_08.csv | 619025 | 110 | 26 | 266.99 | 2024-08-01 | 2024-08-31 |
| BTS | BTS_2024_09.csv | 582622 | 110 | 26 | 250.81 | 2024-09-01 | 2024-09-30 |
| BTS | BTS_2024_10.csv | 615497 | 110 | 26 | 265.10 | 2024-10-01 | 2024-10-31 |
| BTS | BTS_2024_11.csv | 575404 | 110 | 26 | 248.23 | 2024-11-01 | 2024-11-30 |
| BTS | BTS_2024_12.csv | 590581 | 110 | 26 | 255.48 | 2024-12-01 | 2024-12-31 |
| Open-Meteo archive (observations) | weather_ATL_2024.csv | 8784 | 17 |  | 0.840 | 2024-01-01 | 2024-12-31 |
| Open-Meteo archive (observations) | weather_DEN_2024.csv | 8784 | 17 |  | 0.840 | 2024-01-01 | 2024-12-31 |
| Open-Meteo archive (observations) | weather_DFW_2024.csv | 8784 | 17 |  | 0.840 | 2024-01-01 | 2024-12-31 |
| Open-Meteo archive (observations) | weather_JFK_2024.csv | 8784 | 17 |  | 0.840 | 2024-01-01 | 2024-12-31 |
| Open-Meteo archive (observations) | weather_ORD_2024.csv | 8784 | 17 |  | 0.840 | 2024-01-01 | 2024-12-31 |
| Open-Meteo Historical Forecast | forecast_ATL_2024.csv | 8784 | 18 |  | 0.900 | 2024-01-01 | 2024-12-31 |
| Open-Meteo Historical Forecast | forecast_DEN_2024.csv | 8784 | 18 |  | 0.910 | 2024-01-01 | 2024-12-31 |
| Open-Meteo Historical Forecast | forecast_DFW_2024.csv | 8784 | 18 |  | 0.910 | 2024-01-01 | 2024-12-31 |
| Open-Meteo Historical Forecast | forecast_JFK_2024.csv | 8784 | 18 |  | 0.910 | 2024-01-01 | 2024-12-31 |
| Open-Meteo Historical Forecast | forecast_ORD_2024.csv | 8784 | 18 |  | 0.910 | 2024-01-01 | 2024-12-31 |

## 2. BTS — vols

- Mois trouvés : **12/12**
- Lignes (tous aéroports) : **7,079,061**
- Lignes avec départ dans ATL/ORD/DFW/DEN/JFK : **1,367,537**
- Lignes appartenant à un doublon (clé flight_date, carrier, flight_number, origin, dest, crs_dep_time) : **0**

### Vols par aéroport

| origin | flights | days | cancelled_pct | diverted_pct |
|---|---|---|---|---|
| ATL | 341910 | 366 | 0.997 | 0.245 |
| DEN | 308645 | 366 | 1.13 | 0.271 |
| DFW | 313582 | 366 | 1.86 | 0.278 |
| JFK | 123348 | 366 | 1.86 | 0.231 |
| ORD | 280052 | 366 | 1.35 | 0.272 |

### Valeurs manquantes (aéroports cibles)

Les colonnes d'arrivée sont **normalement** vides pour les vols annulés/déroutés (`missing_pct_all` ≫ `missing_pct_completed` est attendu). Un taux élevé dans `missing_pct_completed` est en revanche suspect.

| column | missing_pct_all | missing_pct_completed | dtype |
|---|---|---|---|
| cancellation_code | 98.62 | 100 | object |
| post_nas_delay | 77.32 | 76.94 | float64 |
| post_late_aircraft_delay | 77.32 | 76.94 | float64 |
| post_security_delay | 77.32 | 76.94 | float64 |
| post_carrier_delay | 77.32 | 76.94 | float64 |
| post_weather_delay | 77.32 | 76.94 | float64 |
| arr_delay | 1.64 | 0 | float64 |
| arr_del15 | 1.64 | 0 | float64 |
| actual_elapsed_time | 1.64 | 0 | float64 |
| arr_time | 1.40 | 0 | float64 |
| taxi_out | 1.36 | 0 | float64 |
| dep_del15 | 1.32 | 0 | float64 |
| dep_delay | 1.32 | 0 | float64 |
| dep_time | 1.31 | 0 | float64 |
| tail_number | 0.264 | 0 | object |
| carrier | 0 | 0 | object |
| flight_date | 0 | 0 | datetime64[ns] |
| dest | 0 | 0 | object |
| crs_dep_time | 0 | 0 | int64 |
| flight_number | 0 | 0 | float64 |
| origin | 0 | 0 | object |
| crs_arr_time | 0 | 0 | int64 |
| diverted | 0 | 0 | int8 |
| cancelled | 0 | 0 | int8 |
| distance | 0 | 0 | float64 |
| crs_elapsed_time | 0 | 0 | float64 |

### Contrôles de cohérence

| contrôle | valeur |
|---|---|
| arr_del15_inconsistent | 0 |
| crs_dep_time_out_of_range | 0 |
| negative_distance | 0 |
| arr_delay_gt_1000min | 327 |
| arr_delay_min | -91 |
| arr_delay_max | 2,418 |
| cancelled_without_missing_arrival | 0 |
| missing_tail_number_pct | 0.264 |

## 3. Open-Meteo archive (observations)

| airport | rows | expected_rows | duplicate_timestamps | time_gaps | missing_cells_pct | out_of_range_values |
|---|---|---|---|---|---|---|
| ATL | 8784 | 8784 | 0 | 0 | 0 | 0 |
| DEN | 8784 | 8784 | 0 | 0 | 0 | 0 |
| DFW | 8784 | 8784 | 0 | 0 | 0 | 0 |
| JFK | 8784 | 8784 | 0 | 0 | 0 | 0 |
| ORD | 8784 | 8784 | 0 | 0 | 0 | 0 |

## 4. Open-Meteo Historical Forecast

| airport | rows | expected_rows | duplicate_timestamps | time_gaps | missing_cells_pct | out_of_range_values |
|---|---|---|---|---|---|---|
| ATL | 8784 | 8784 | 0 | 0 | 0 | 0 |
| DEN | 8784 | 8784 | 0 | 0 | 0 | 0 |
| DFW | 8784 | 8784 | 0 | 0 | 0 | 0 |
| JFK | 8784 | 8784 | 0 | 0 | 0 | 0 |
| ORD | 8784 | 8784 | 0 | 0 | 0 | 0 |

## 5. Synthèse

- ✅ Aucun problème bloquant détecté.

## 6. Limites connues (à citer à la soutenance)

- L'archive ERA5 est une **réanalyse** : adaptée à l'analyse rétrospective, pas à la prédiction temps réel. Les features du modèle utilisent l'API *Historical Forecast*.
- La visibilité n'est pas disponible dans l'archive ERA5.
- La grille météo (≈ 9–25 km) n'est pas une mesure ponctuelle de piste (METAR).
- Les causes de retard BTS (`CarrierDelay`, …) sont connues après le vol : jamais utilisées comme variables prédictives.