# 🧠 FICHE MÉMO — AeroSentinel AI (à garder sous les yeux)

## La phrase d'accroche
> **« Deux heures avant le départ : quel est le risque de retard ≥ 15 min, pourquoi, et que faire ? »**

## Le triptyque
**PRÉDIRE** (probabilité calibrée) → **EXPLIQUER** (Shapley) → **DÉCIDER** (niveau + actions + what-if)

## Le périmètre
2024 · **5 hubs** : ATL, ORD, DFW, DEN, JFK · **BTS** + **Open-Meteo** (archive = EDA, forecast = modèle).

## Les 3 sources
| Source | Volume | Usage |
|---|---|---|
| BTS 12 CSV | 7 079 061 lignes, 110 col. → 26 | vols |
| Archive ERA5 | 8 784 h × 5 | EDA uniquement |
| Historical Forecast | 8 784 h × 5 | **features du modèle** |

## Le pipeline (9 étapes)
ingestion → qualité → intégration → EDA → features → modèle → explications → agents → Streamlit (+ Zoho)

## Les chiffres
- **1 367 537** vols · **1 345 132** modelables
- **23,1 %** de retards · **9,0 min** de retard moyen · **49 min** P90
- Split : **887 774 / 234 976 / 222 382**
- **LightGBM** : ROC-AUC **0,794** · PR-AUC **0,589** (baseline **0,195**) · F1 **0,537**
- **ECE 0,010** · seuil **0,239** · base train **26,1 %** / test **19,5 %**
- Niveaux : Faible **< 19,6 %** · Modéré **< 52,2 %** · Élevé **≥ 52,2 %**
- **46 features** (42 num. + 4 cat.) · **44 tests** · **6 tables Zoho**

## Les 3 idées fortes
1. **Anti-fuite** : uniquement ce qui est connu à **T−2 h** ; `arr_delay`, causes `post_*`, `obs_*` interdits ; tests.
2. **Validation temporelle** : train janv.–août, val sept.–oct., test nov.–déc. ; choix sur validation.
3. **Explicable & traçable** : Shapley additif ; agents qui n'inventent rien (outils affichés).

## Top facteurs
1. Marge après vol entrant
2. Heure de départ
3. Départs en retard à l'origine (3 h)
4. Taux de retard récent compagnie
5. Temps d'escale
> Associations, **pas causalité**.

## EDA à citer
- DFW **27,1 %** vs ATL **19,9 %**
- Pluie : **21 % → 48 %** (> 3 mm)
- Causes : **late_aircraft 39,8 %**, carrier 35,7 %, NAS 18,1 %, **météo 6,3 %**
- ⚠️ causes **post-vol** → EDA seulement

## Les agents
| Agent | Rôle | Outils |
|---|---|---|
| 🛰️ Analyst | stats descriptives + SQL lecture seule | 10 |
| 🧠 Advisor | risque, SHAP, actions, what-if | 6 |
- Orchestrateur : routage + **briefing collaboratif**
- Mode **règles** par défaut (déterministe) ; LLM optionnel + repli
- **Chaque chiffre = un appel d'outil**

## Streamlit — 4 espaces
1. **Executive Overview** : KPI, mois, aéroports, heatmap
2. **Flight & Weather Analytics** : compagnies, temps, météo, extrêmes
3. **Predictive Intelligence** : jauge, SHAP, importance, éval
4. **AI Decision Center** : agents, briefing, chat, what-if

## Limites (à assumer)
1. Prévisions historiques **recomposées**
2. Grille météo **9–25 km** (pas METAR)
3. **2024 / 5 aéroports** seulement
4. Shapley/what-if = **modèle**, pas causalité
5. Dérive **26,1 % → 19,5 %**
6. Causes BTS **déclaratives**
7. Prototype **batch**, pas temps réel

## Plan de secours
- `python app/demo.py` (console)
- Captures : `reports/figures/`
- `pytest -q tests` → 44 tests

## Si le jury demande « quel est le résultat ? »
> **« 0,794 de ROC-AUC, 0,589 de PR-AUC contre 0,195 pour une règle naïve, et une calibration à 0,010 : le modèle estime des probabilités fiables et explique ses décisions. »**
