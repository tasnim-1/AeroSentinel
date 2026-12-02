# ✈️ AeroSentinel AI

*From flight data to intelligent decisions.* Plateforme prédictive et explicable d'aide à la décision pour les opérations aériennes : **deux heures avant le départ, quel est le risque de retard à l'arrivée (≥ 15 min), pourquoi, et que faire ?**

Périmètre : 2024 · ATL, ORD, DFW, DEN, JFK · BTS + Open-Meteo.

## Démarrage rapide (données réelles)

```bash
python -m venv .venv && source .venv/bin/activate        # Windows : .venv\Scripts\activate
pip install -r requirements.txt

# 1) Ingestion (les 12 fichiers BTS sont volumineux : prévois du temps et de l'espace disque)
python ingestion/ingest_bts.py
python ingestion/ingest_weather_archive.py
python ingestion/ingest_weather_forecast.py

# 2) Pipeline complet : qualité → intégration → EDA → features → modèle → explications
python scripts/run_pipeline.py

# 3) Dashboard
streamlit run app/streamlit_app.py
```

Chaque script d'ingestion reprend où il s'est arrêté (les fichiers déjà téléchargés sont ignorés).

## Démo visuelle (dépôt / soutenance)

Le dashboard est habillé en « tour de contrôle » (thème sombre, cartes KPI, jauge de risque,
graphiques Plotly) et met les deux agents en scène dans l'espace **AI Decision Center**
(cartes des agents, **briefing collaboratif** en deux panneaux, chat et outils appelés).
Le thème est défini dans `.streamlit/config.toml` et les composants dans `app/ui.py`.

Captures prêtes à insérer dans un rapport ou des slides :

| Espace | Capture |
|---|---|
| Executive Overview | `reports/figures/dashboard_executive_overview.jpeg` |
| Flight & Weather Analytics | `reports/figures/dashboard_flight_weather_analytics.jpeg` |
| Predictive Intelligence | `reports/figures/dashboard_predictive_intelligence.jpeg` |
| AI Decision Center (2 agents) | `reports/figures/dashboard_ai_decision_center.jpeg` |

Déroulé recommandé en 3 minutes : ouvrir l'app → montrer les KPI → sélectionner un vol dans
*Predictive Intelligence* (jauge + facteurs SHAP) → *AI Decision Center* → lancer le briefing
collaboratif sur un vol → poser « Compare JFK et ATL » → tester un what-if sur les rafales.
Le guide complet est dans `docs/DEMO.md`.

## Zoho Analytics (couche BI)

On exporte 6 tables **agrégées** (jamais le brut 1,3 M lignes) puis on les pousse dans
Zoho Analytics via l'API REST v2. Sans identifiants, la commande produit les CSV et un
manifeste traçable ; avec identifiants, `--push` les importe dans le workspace.

```bash
python scripts/sync_zoho.py            # dry-run : reports/zoho_export/
python scripts/sync_zoho.py --push     # envoi à Zoho (credentials via variables d'env)
```

Configuration, schéma des tables, rapports suggérés et dépannage : `docs/ZOHO_ANALYTICS.md`.
Les secrets ne sont jamais écrits dans le dépôt.

## Tester sans réseau (données FICTIVES)

```bash
python scripts/run_pipeline.py --root /tmp/aero_demo --synthetic
AEROSENTINEL_ROOT=/tmp/aero_demo streamlit run app/streamlit_app.py
pytest tests            # 44 tests, données synthétiques
```

Les données synthétiques portent un marqueur (`data/raw/SYNTHETIC_DATA.txt`) : tous les rapports, le dashboard et les agents affichent alors un bandeau d'avertissement. **Ne les utilise jamais pour des conclusions réelles.**

## Structure

| Dossier | Contenu |
|---|---|
| `ingestion/` | scripts de collecte (BTS, Open-Meteo archive, Open-Meteo Historical Forecast) |
| `src/aerosentinel/` | `integrate`, `quality`, `analytics`, `eda`, `features`, `modeling`, `explain`, `whatif`, `zoho`, `agents/` |
| `scripts/run_pipeline.py` | orchestration reproductible (`--from <étape>`, `--only <étape>`) |
| `scripts/sync_zoho.py` | export agrégé + import dans Zoho Analytics (`--push`) |
| `app/streamlit_app.py` | dashboard (4 espaces) |
| `tests/` | tests unitaires et d'intégration |
| `reports/` | générés : qualité, EDA, modèle, figures, `zoho_export/` |
| `docs/ARCHITECTURE.md` | architecture, anti-fuite, limites |
| `docs/ZOHO_ANALYTICS.md` | configuration Zoho, tables envoyées, rapports, dépannage |

## Agents

* **Flight & Weather Analyst** : statistiques réelles (classements, comparaisons, météo, facteurs, SQL en lecture seule).
* **ML Risk & Decision Advisor** : risque calibré d'un vol, facteurs Shapley, pistes de surveillance, what-if.
* Mode par défaut **sans LLM** (déterministe). Pour activer un LLM : `pip install anthropic` puis `export ANTHROPIC_API_KEY=...` (modèle modifiable via `AEROSENTINEL_LLM_MODEL`).

Exemples : « Compare JFK et ATL » · « Quelle est la situation pendant les périodes de fortes précipitations ? » · « JFK, Delta, 15 juillet 2024 à 16h30 : et si les rafales atteignaient 70 km/h ? »

## Rigueur scientifique

Prédiction avec **météo prévue** (pas observée) · variables post-vol interdites par un garde-fou testé · **validation temporelle** · **calibration** des probabilités · what-if présentés comme simulations du modèle, non comme causalité. Détails et limites : `docs/ARCHITECTURE.md`.
