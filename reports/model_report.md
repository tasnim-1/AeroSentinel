# Rapport de modélisation — Phases 5 et 6

## Protocole

- Cible : retard à l'arrivée ≥ 15 min ; horizon de prédiction : **2 h avant le départ programmé**.
- Découpage **temporel** : entraînement 2024-01-01 → 2024-08-31 (887,774 vols) ; validation → 2024-10-31 (234,976) ; test 2024-11-01 → 2024-12-31 (222,382).
- Modèle choisi sur la **validation** (PR-AUC), jamais sur le test ; calibration isotonique ajustée sur la validation.

## Comparaison des modèles

| model | fit_seconds | val_roc_auc | val_pr_auc | val_brier | test_roc_auc | test_pr_auc | test_brier |
|---|---|---|---|---|---|---|---|
| lightgbm | 68.60 | 0.776 | 0.488 | 0.101 | 0.794 | 0.596 | 0.116 |
| xgboost | 52.80 | 0.776 | 0.486 | 0.101 | 0.793 | 0.579 | 0.118 |
| hist_gb | 75.90 | 0.773 | 0.484 | 0.102 | 0.793 | 0.592 | 0.117 |
| random_forest | 37.40 | 0.764 | 0.466 | 0.104 | 0.785 | 0.573 | 0.120 |
| logreg | 18.60 | 0.723 | 0.358 | 0.114 | 0.745 | 0.478 | 0.132 |

**Modèle retenu : `lightgbm`.**

![](figures/model_evaluation.png)

## Résultats sur le test (modèle retenu, calibré)

| mesure | valeur |
|---|---|
| roc_auc | 0.794 |
| pr_auc | 0.589 |
| precision | 0.493 |
| recall | 0.590 |
| f1 | 0.537 |
| brier | 0.116 |
| ece | 0.010 |
| base_rate | 0.195 |
| threshold | 0.239 |

Le seuil de décision maximise le F1 sur la validation. Niveaux de risque : Faible < 20% ≤ Modéré < 52% ≤ Élevé.

### Références (baselines) sur le test

| baseline | roc_auc | pr_auc | brier |
|---|---|---|---|
| base_rate_constant | 0.500 | 0.195 | 0.162 |
| route_history_only | 0.583 | 0.247 | 0.156 |

## Importance des variables (permutation, PR-AUC)

| feature | importance | std |
|---|---|---|
| buffer_after_inbound_min | 0.256 | 0.004 |
| dep_hour | 0.027 | 0.001 |
| turnaround_sched_min | 0.026 | 0.001 |
| origin_dep_delay_rate_3h | 0.025 | 0.002 |
| fc_temperature_2m | 0.017 | 0.001 |
| carrier | 0.016 | 0.001 |
| fc_precip_next3h | 0.011 | 0.001 |
| distance | 0.009 | 0.000 |
| prev_leg_status | 0.007 | 0.001 |
| route_flights_28d | 0.005 | 0.001 |
| origin_dep_count_3h | 0.005 | 0.000 |
| carrier_origin_delay_rate_28d | 0.005 | 0.000 |
| crs_elapsed_time | 0.005 | 0.001 |
| origin | 0.004 | 0.001 |
| fc_visibility | 0.004 | 0.000 |
| dep_dow | 0.003 | 0.000 |
| fc_temp_dewpoint_spread | 0.003 | 0.000 |
| route_delay_rate_28d | 0.003 | 0.000 |
| origin_delay_rate_7d | 0.003 | 0.000 |
| inbound_delay_asof | 0.003 | 0.001 |

## Performances par sous-groupe (test)

| groupe | valeur | n | taux_retard | proba_moyenne | roc_auc | pr_auc |
|---|---|---|---|---|---|---|
| aéroport | ATL | 56796 | 0.178 | 0.156 | 0.774 | 0.530 |
| aéroport | DEN | 50546 | 0.185 | 0.179 | 0.821 | 0.641 |
| aéroport | DFW | 49923 | 0.228 | 0.223 | 0.800 | 0.625 |
| aéroport | JFK | 20312 | 0.181 | 0.170 | 0.789 | 0.574 |
| aéroport | ORD | 44805 | 0.200 | 0.196 | 0.775 | 0.548 |
| compagnie | 9E | 8170 | 0.139 | 0.129 | 0.812 | 0.540 |
| compagnie | AA | 38424 | 0.240 | 0.236 | 0.779 | 0.615 |
| compagnie | AS | 2096 | 0.219 | 0.186 | 0.749 | 0.565 |
| compagnie | B6 | 6807 | 0.250 | 0.234 | 0.791 | 0.649 |
| compagnie | DL | 47978 | 0.165 | 0.149 | 0.765 | 0.504 |
| compagnie | F9 | 8622 | 0.262 | 0.235 | 0.773 | 0.666 |
| compagnie | HA | 61 | 0.393 | 0.260 | 0.555 | 0.541 |
| compagnie | MQ | 15728 | 0.161 | 0.181 | 0.787 | 0.524 |
| compagnie | NK | 4441 | 0.245 | 0.208 | 0.764 | 0.642 |
| compagnie | OH | 2289 | 0.195 | 0.186 | 0.834 | 0.625 |
| compagnie | OO | 25562 | 0.219 | 0.194 | 0.827 | 0.631 |
| compagnie | UA | 33615 | 0.178 | 0.173 | 0.782 | 0.561 |
| compagnie | WN | 20652 | 0.191 | 0.197 | 0.832 | 0.654 |
| compagnie | YX | 7903 | 0.143 | 0.125 | 0.787 | 0.492 |
| mois | 11 | 109935 | 0.175 | 0.173 | 0.797 | 0.577 |
| mois | 12 | 112447 | 0.215 | 0.198 | 0.789 | 0.598 |

## Limites

- La période de test (fin d'année) contient des fêtes et de l'hiver : le taux de base peut différer de celui de l'entraînement (dérive).
- Les prévisions météo historiques sont des *meilleures estimations* stitchées, pas les prévisions exactes émises 2 h avant le vol.
- Le modèle prédit des probabilités, pas des causes.