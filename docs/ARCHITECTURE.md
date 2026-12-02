# Architecture d'AeroSentinel AI

> Question du produit : *« Deux heures avant le départ d'un vol, quel est son risque de retard, pourquoi, et quelle décision peut-on prendre ? »*

```
 DATA SOURCES                 INGESTION (ingestion/)
 BTS On-Time (12 mois)   ──►  ingest_bts.py              ──► data/raw/BTS/monthly_csv
 Open-Meteo archive      ──►  ingest_weather_archive.py  ──► data/raw/weather            (observations, EDA)
 Open-Meteo Hist.Forecast──►  ingest_weather_forecast.py ──► data/raw/weather_forecast   (features du modèle)
                                      │
 PHASE 1  quality.py ─────────────────┤  reports/quality_report.md, dataset_inventory.csv
 PHASE 2  integrate.py ───────────────┘  heures locales → UTC · jointure météo exacte · Parquet · DuckDB
                                      │
                  data/processed/flights_integrated · legs_inbound · weather_*
                                      │
 PHASE 3  eda.py + analytics.py ──────┤  reports/eda_report.md + figures
 PHASE 4  features.py ────────────────┤  features « connues à T = départ − 2 h »  (garde-fou anti-fuite)
 PHASE 5  modeling.py ────────────────┤  split temporel · logreg/RF/HistGB(+XGB/LGBM) · calibration isotonique
 PHASE 6  explain.py ─────────────────┤  valeurs de Shapley locales (additives) + importance globale
 PHASE 8  whatif.py ──────────────────┤  simulation de scénarios (vent, pluie, visibilité, heure)
                                      │
 PHASE 7  agents/                     │
   Agent 1  Flight & Weather Analyst ─┤  outils analytiques + run_sql (SELECT seul) → faits issus des données
   Agent 2  ML Risk & Decision Advisor┤  find_flights · predict_risk · explain · what_if · recommend_actions
   Orchestrator ──────────────────────┘  routage + collaboration des deux agents
                                      │
 PHASE 9  app/streamlit_app.py  ◄─────┘  Executive Overview · Analytics · Predictive Intelligence · AI Decision Center
```

## Chronologie d'une prédiction (T = départ programmé − 2 h)

| Information | Source | Disponible à T ? |
|---|---|---|
| Horaire, compagnie, route, distance | BTS (programmé) | oui |
| Météo à l'heure de départ | **Historical Forecast** | oui (prévision) |
| Taux de retard route/compagnie/créneau | jours **strictement antérieurs** | oui |
| Départs déjà effectués à l'origine (3 h avant T) | `actual_dep_utc ≤ T` | oui |
| Vol précédent du même avion | atterri/en vol **tel que connu à T** | oui |
| Retard réel à l'arrivée, causes BTS, `ArrDelay`, `TaxiOut`… | BTS (après le vol) | **jamais utilisé** |
| Météo observée (ERA5) | archive | EDA uniquement |

Trois protections : (1) `config.POST_FLIGHT_COLUMNS` + `features.assert_no_leakage` bloquent toute colonne interdite ;
(2) des tests unitaires vérifient que modifier le futur ne change pas les features passées ;
(3) le préfixe `obs_` (observations) est interdit comme feature.

## Choix de conception à défendre

* **Validation temporelle** : entraînement → 31 août, validation → 31 octobre, test → novembre-décembre. Choix du modèle sur la validation, jamais sur le test.
* **Calibration** isotonique (ajustée sur la validation) : la probabilité affichée « 40 % » doit se vérifier dans environ 40 % des cas (ECE et courbe de calibration rapportées).
* **Niveaux de risque relatifs au taux de base** : Faible < 0,75 × taux ; Élevé ≥ 2 × taux.
* **Shapley par échantillonnage de permutations** plutôt que `shap` seul : fonctionne quel que soit le modèle retenu, additif sur l'échelle de la probabilité calibrée (testé : écart < 1e-9). Si `shap` est installé, un graphique summary supplémentaire est produit.
* **Agents sans invention** : en mode par défaut (règles), chaque chiffre affiché provient d'un appel d'outil (testé). En mode LLM (`ANTHROPIC_API_KEY`), la boucle de tool use impose les mêmes garde-fous par prompt ; si l'API échoue, repli automatique en mode règles.
* **SQL sécurisé** : l'outil `run_sql` n'accepte qu'un `SELECT`/`WITH`, sans accès fichier ni réseau.

## Limites assumées (à citer à la soutenance)

1. L'API *Historical Forecast* fournit des **prévisions de meilleure estimation recomposées**, pas exactement la prévision émise à T.
2. La grille météo (≈ 9–25 km) n'est pas un METAR de piste.
3. Le périmètre est limité à 5 aéroports de départ et à 2024 ; pas de généralisation hors de ce cadre.
4. Les contributions de Shapley et les simulations what-if décrivent le **modèle**, pas des relations causales.
5. La période de test (nov.-déc.) inclut les fêtes et l'hiver : une dérive du taux de base est possible.
6. Les causes de retard BTS sont déclaratives et connues après coup : elles ne servent qu'à l'EDA.
