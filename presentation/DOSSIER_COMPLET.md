# 📘 AeroSentinel AI — Dossier complet du projet

> **But de ce document** : tout comprendre, de bout en bout, sans rien omettre.
> Il explique le problème, les données, chaque phase du pipeline, le modèle, les agents,
> le dashboard, les tests, les limites et les perspectives — avec les chiffres réels du projet.
>
> Documents compagnons : `SLIDES.md` (contenu des slides), `SCRIPT_ORAL.md` (ce que tu dis),
> `QA_SOUTENANCE.md` (questions du jury), `FICHE_MEMO.md` (fiche de poche),
> `CHECKLIST_DEMO.md` (démo et plan B).

---

## 1. Résumé exécutif

**AeroSentinel AI** est une plateforme d'aide à la décision qui répond à une question opérationnelle :

> **Deux heures avant le départ d'un vol, quel est le risque qu'il arrive avec ≥ 15 minutes de retard, pourquoi, et que peut-on faire ?**

La chaîne complète :

```
Données publiques  →  Qualité  →  Intégration  →  EDA  →  Features (T−2 h)
      →  Modèle calibré  →  Explications  →  Agents  →  Dashboard  →  BI
```

**Résultats mesurés sur une période de test jamais vue (nov.–déc. 2024) :**

| Indicateur | Valeur | Lecture |
|---|---|---|
| ROC-AUC | **0,794** | bonne capacité de classement (0,5 = hasard) |
| PR-AUC | **0,589** | contre **0,195** pour une règle naïve → ~3× mieux |
| Précision / Rappel | **0,493 / 0,590** | au seuil 0,239 |
| F1 | **0,537** | compromis précision/rappel |
| ECE | **0,010** | probabilités calibrées (1 point d'écart moyen) |

**Ce qui distingue le projet :**
1. **Zéro fuite temporelle** : seules les informations connues à T−2 h entrent dans le modèle, avec un garde-fou codé et testé.
2. **Validation temporelle stricte** : entraînement → validation → test, jamais de mélange aléatoire.
3. **Explicabilité** : chaque vol reçoit ses contributions de Shapley (additives).
4. **Agents traçables** : chaque chiffre vient d'un outil ; rien n'est inventé.
5. **Produit complet** : dashboard Streamlit 4 espaces + couche BI + 44 tests.

---

## 2. Contexte et problème métier

### 2.1 Le retard aérien est un problème de décision, pas seulement de mesure

- **23,1 %** des vols retenus arrivent avec **≥ 15 min** de retard.
- Retard moyen : **9,0 min** ; **90ᵉ percentile : 49 min**.
- Annulations : **1,38 %** ; déroutements : **0,26 %**.

Un retard coûte à la compagnie (carburant, équipages, créneaux), aux passagers
(correspondances ratées) et au réseau (propagation d'un avion en retard sur ses vols suivants).

### 2.2 Pourquoi T−2 h ?

À T−2 h, l'opérateur peut encore agir : renforcer la surveillance, prévoir une marge,
anticiper un échange d'appareil, prévenir les équipes au sol. À T−10 min, il ne peut plus que constater.

### 2.3 Le piège classique

Les tableaux de bord classiques sont **descriptifs** : ils montrent les retards une fois produits.
Le projet vise le **prédictif** : estimer une probabilité *avant* le vol, puis l'expliquer.

---

## 3. Périmètre et sources de données

### 3.1 Périmètre

| Élément | Choix |
|---|---|
| Année | **2024** (12 mois complets) |
| Aéroports | **ATL** (Atlanta), **ORD** (Chicago O'Hare), **DFW** (Dallas/Fort Worth), **DEN** (Denver), **JFK** (New York) |
| Vols | Départs depuis ces 5 hubs |
| Cible | Retard à l'arrivée **≥ 15 min** |

Ces cinq hubs concentrent un trafic majeur et représentent des profils météo et opérationnels différents.

### 3.2 Les trois sources

| Source | Ce qu'elle apporte | Volume | Usage |
|---|---|---|---|
| **BTS On-Time Reporting Carrier** | vols, horaires, retards, causes déclarées | **12 CSV mensuels**, **7 079 061 lignes**, 110 colonnes → 26 gardées | features + cible |
| **Open-Meteo Archive (ERA5)** | météo **observée** (réanalyse) | 8 784 h × 5 aéroports | **EDA uniquement** |
| **Open-Meteo Historical Forecast** | météo **prévue** | 8 784 h × 5 aéroports | **features du modèle** |

### 3.3 Pourquoi deux météos ?

La météo observée n'est **pas disponible** deux heures avant le vol. L'utiliser comme feature
serait une fuite temporelle : le modèle « verrait l'avenir ». On l'utilise donc pour comprendre
(EDA), et on alimente le modèle avec la **prévision historique**.

> ⚠️ Limite assumée : l'API Historical Forecast fournit des prévisions **recomposées**,
> pas exactement le bulletin émis à T−2 h ce jour-là.

### 3.4 Les fichiers BTS : 110 colonnes → 26

On garde :
- identifiants : `flight_date`, `carrier`, `origin`, `dest`, `tail_number`, `flight_number` ;
- horaires : départ/arrivée programmés et réels, temps d'escale ;
- cible : `arr_delay`, `arr_del15` (calculée), `cancelled`, `diverted` ;
- causes déclarées (`carrier_delay`, `weather_delay`, `nas_delay`, `late_aircraft_delay`, `security_delay`) : **EDA seulement** ;
- météo observée : **EDA seulement**.

Les colonnes post-vol restent dans les données pour l'analyse mais sont **interdites** comme features.

---

## 4. Architecture et pipeline

### 4.1 Les 9 phases

| # | Phase | Module | Sorties principales |
|---|---|---|---|
| 1 | Qualité | `quality.py` | `quality_report.md`, `quality_summary.json`, `dataset_inventory.csv` |
| 2 | Intégration | `integrate.py` | vols + météo joints, Parquet, catalogue DuckDB |
| 3 | EDA | `eda.py`, `analytics.py` | `eda_report.md`, figures |
| 4 | Features | `features.py` | `features_dataset.parquet`, `features_summary.json` |
| 5 | Modélisation | `modeling.py` | modèle `joblib`, `model_report.md`, `model_metrics.json` |
| 6 | Explications | `explain.py` | `explain_global.png`, `shap_global_importance.csv` |
| 7 | Agents | `agents/*` | orchestrateur, 2 agents, outils |
| 8 | What-if | `whatif.py` | simulations, courbes de sensibilité |
| 9 | Produit | `app/*`, `scripts/sync_zoho.py` | dashboard Streamlit, 6 tables BI |

### 4.2 Reproductibilité

```bash
python ingestion/ingest_bts.py                 # téléchargement reprenable (.part)
python ingestion/ingest_weather_archive.py
python ingestion/ingest_weather_forecast.py
python scripts/run_pipeline.py                 # quality → integrate → eda → features → train → explain
python scripts/run_pipeline.py --from features # reprise à n'importe quelle étape
streamlit run app/streamlit_app.py
pytest -q tests
```

Chaque étape écrit un artefact daté et vérifiable (rapport, JSON, Parquet, modèle).
Un mode `--synthetic` permet de tester tout le pipeline **hors ligne**.

---

## 5. Phase 1 — Qualité des données

### 5.1 Ce qui est contrôlé

- **Inventaire** : 12 BTS + 5 archives météo + 5 prévisions = **22 fichiers**.
- **Doublons** sur la clé vol (`flight_id`) : **0** sur 7 079 061 lignes.
- **Trous horaires** météo : **0** ; doublons d'horodatage : **0**.
- **Bornes physiques** : température −60…60 °C, humidité 0…100 %, pression 850…1100 hPa,
  visibilité 0…100 000 m, etc. → **0 valeur hors bornes**.
- **Cohérence** : horaires, colonnes de retard, annulations/déroutements.
- **Conversion UTC** : **0 échec**.

### 5.2 Résultat

`quality_summary.json` : `"problems": []`. Aucun problème bloquant.

### 5.3 Les cas extrêmes sont conservés

**327 retards > 1 000 min** existent réellement (ex. 2 418 min). Les supprimer biaiserait
la queue de distribution. Ils sont conservés dans l'apprentissage.

### 5.4 Les valeurs manquantes d'arrivée sont normales

Un vol annulé n'a pas de retard d'arrivée : ce n'est pas une erreur. Ces vols sont exclus
de l'apprentissage (pas de cible), pas « imputés ».

---

## 6. Phase 2 — Intégration (le cœur du data engineering)

### 6.1 Trois problèmes à résoudre

**a) Fuseaux horaires.**
Les vols BTS sont en **heure locale**, la météo Open-Meteo en **UTC**. On convertit chaque vol
selon le fuseau de son aéroport, avec gestion de l'heure d'été :
- heures **ambiguës** (automne) → `NaT` ;
- heures **inexistantes** (printemps) → décalées.

**b) Jointure météo.**
Jointure **exacte** sur `(aéroport d'origine, heure UTC du départ programmé)`.
Pas d'arrondi ni d'intervalle : sinon on décale la météo. Couverture : **99,95 %**.

**c) Rotation de l'avion.**
On reconstruit le vol précédent du même appareil (`tail_number`) avec un `merge_asof`
*backward*, tolérance **16 h**. On obtient le **leg entrant** : **1 363 255** vols.

À T−2 h, on ne garde que ce qui est **connu** :
- l'avion a déjà atterri → retard d'arrivée connu ;
- l'avion est en vol → statut « en vol », retard estimé non connu ;
- l'avion n'est pas encore parti → statut « programmé » ;
- vol précédent annulé ou dérouté → statut dédié.

### 6.2 Volumes et stockage

| Élément | Valeur |
|---|---|
| Lignes BTS lues | **7 079 061** |
| Vols dans le périmètre | **1 367 537** |
| Legs entrants reconstruits | **1 363 255** |
| Vols modelables (cible disponible) | **1 345 132** |
| Couverture météo | **99,95 %** |

Stockage : **Parquet** (colonne, compressé, rapide) + **DuckDB** (catalogue SQL analytique,
utilisé par l'outil `run_sql` de l'agent 1).

### 6.3 Pourquoi c'est un point de rigueur

Une erreur de fuseau ou d'arrondi produirait une météo décalée d'une heure : le modèle
apprendrait une relation fausse. La jointure exacte et les 0 échec UTC sont donc des garanties,
pas des détails.

---

## 7. Phase 3 — Analyse exploratoire (EDA)

### 7.1 Vue globale

- **1 367 537** vols ; **23,1 %** de retards ; **9,0 min** de retard moyen ; **49 min** au P90.

### 7.2 Aéroports

| Aéroport | Vols | Taux de retard | Retard moyen | P90 |
|---|---|---|---|---|
| DFW | 306 872 | **27,1 %** | 13,9 min | 61 min |
| ORD | 275 505 | 23,7 % | 9,9 min | 53 min |
| DEN | 304 323 | 22,8 % | 7,8 min | 45 min |
| JFK | 120 770 | 21,1 % | 4,0 min | 48 min |
| ATL | 337 662 | **19,9 %** | 6,8 min | 38 min |

### 7.3 Compagnies (≥ 200 vols)

| Compagnie | Vols | Taux de retard |
|---|---|---|
| Frontier (F9) | 49 371 | **30,2 %** |
| American (AA) | 243 937 | **30,0 %** |
| JetBlue (B6) | 41 081 | 28,5 % |
| Spirit (NK) | 28 360 | 27,7 % |
| Southwest (WN) | 135 405 | 24,7 % |
| Delta (DL) | 290 430 | 18,8 % |
| Endeavor (9E) | 43 102 | 15,3 % |
| Republic (YX) | 35 012 | **14,1 %** |

### 7.4 Temps : heures, jours, saisons

- Créneau le plus à risque : **20 h** → **32,6 %**.
- Jour le plus à risque : **vendredi** → **25,5 %**.
- Mois le plus à risque : **juillet** → **33,5 %**.
- La heatmap jour × heure montre des **blocs** : le risque n'est pas uniforme.

### 7.5 Météo observée (analyse rétrospective)

**Précipitations**

| Classe | Vols | Taux de retard | Retard moyen |
|---|---|---|---|
| 0 mm | 1 181 312 | **21,1 %** | 6,7 min |
| 0–0,1 mm | 52 078 | 32,3 % | 19,2 min |
| 0,1–1 mm | 71 801 | 37,2 % | 25,2 min |
| 1–3 mm | 25 449 | 43,0 % | 31,4 min |
| > 3 mm | 13 761 | **48,2 %** | 40,4 min |

**Rafales**

| Classe | Vols | Taux de retard | Retard moyen |
|---|---|---|---|
| < 20 km/h | 445 702 | **19,8 %** | 5,7 min |
| 20–30 | 456 708 | 22,6 % | 8,6 min |
| 30–40 | 275 656 | 25,2 % | 11,0 min |
| 40–50 | 117 807 | 27,9 % | 13,8 min |
| ≥ 50 km/h | 48 528 | **33,4 %** | 20,2 min |

**Corrélations de Spearman avec le retard (minutes)**

| Variable | ρ |
|---|---|
| `precip_next3h` | **0,140** |
| `precipitation` | 0,131 |
| `pressure_msl` | −0,112 |
| `rain` | 0,111 |
| `temperature_2m` | 0,099 |
| `dew_point_2m` | 0,094 |
| `gust_max_next3h` | 0,065 |

➡️ La météo a un effet **net mais partiel** : les corrélations restent modestes.
L'essentiel du retard vient de l'**exploitation**.

### 7.6 Causes déclarées (post-vol, EDA uniquement)

| Cause | Minutes | Part |
|---|---|---|
| `late_aircraft` (avion entrant en retard) | 8 548 663 | **39,8 %** |
| `carrier` (compagnie) | 7 672 803 | **35,7 %** |
| `nas` (réseau / contrôle aérien) | 3 901 618 | **18,1 %** |
| `weather` (météo) | 1 353 167 | **6,3 %** |
| `security` (sûreté) | 24 706 | **0,1 %** |

➡️ **75,5 %** des minutes viennent de l'exploitation (avion + compagnie), **6,3 %** de la météo.
➡️ Ces causes sont **déclarées après le vol** : elles ne sont **jamais** des features.
➡️ Cohérence forte avec le modèle : le facteur n°1 est la **marge après le vol entrant**.

### 7.7 Ce que l'EDA apporte au modèle

- Le retard est **structuré** (aéroport, compagnie, heure, jour, mois, météo) → il est partiellement prévisible.
- Les variables temporelles et de rotation sont légitimes.
- La météo est utile mais ne suffit pas → il faut aussi l'état de l'aéroport et la rotation.

---

## 8. Phase 4 — Feature engineering (46 variables, toutes à T−2 h)

### 8.1 Les 6 familles

| Famille | Nb | Variables |
|---|---|---|
| Horaire & calendrier | 6 | `dep_hour`, `dep_dow`, `month`, `is_weekend`, `is_peak_hour`, `is_holiday_window` |
| Vol | 2 | `distance`, `crs_elapsed_time` |
| Météo prévue | 20 | température, humidité, point de rosée, pluie, neige, pression, nuages, vent, rafales, visibilité, cumul 3 h, rafales max 3 h, indicateurs orage/neige/gel/brouillard/pluie, écart température–rosée |
| Historique de retards | 5 | taux route 28 j, volume route 28 j, taux compagnie×origine 28 j, taux origine×heure 28 j, taux origine 7 j |
| État de l'aéroport (temps réel) | 3 | nb de départs 3 h avant T, part en retard, retard moyen |
| Rotation de l'avion | 6 | présence d'un leg entrant, retard d'arrivée/départ connu, retard entrant, escale programmée, **marge après l'avion entrant** |
| Catégorielles | 4 | `carrier`, `origin`, `dest`, `prev_leg_status` |

**Total : 42 numériques + 4 catégorielles = 46 features.**

### 8.2 Les règles de calcul (anti-fuite)

- **Historique** : taux **lissés** (moyenne bayésienne vers la moyenne globale) et calculés
  sur des jours **strictement antérieurs** au vol — jamais le jour même.
- **Fenêtre opérationnelle** : uniquement les départs **déjà effectués dans les 3 h précédant T**.
- **Rotation** : uniquement l'information **connue à T** (atterri / en vol / programmé / annulé / dérouté).
- **Météo** : uniquement la **prévision**, jamais l'observation.

### 8.3 Pourquoi « marge après le vol entrant » est centrale

```
marge = temps d'escale programmé − retard connu de l'avion entrant
```

Si l'avion entrant est déjà en retard et que l'escale est courte, le retard se propage
mécaniquement. C'est cohérent avec `late_aircraft` = 39,8 % des minutes.

### 8.4 Le garde-fou anti-fuite (`config.py`)

- Liste `POST_FLIGHT_COLUMNS` : `arr_time`, `arr_delay`, `arr_del15`, `taxi_out`, `taxi_in`,
  `cancelled`, `diverted`, causes `post_*`, colonnes `actual_*`, observations `obs_*`…
- Préfixes bannis : `arr_`, `post_`, `actual_`, `obs_`, `taxi_`.
- Fonction **`assert_no_leakage(features)`** appelée **avant chaque entraînement** → `ValueError` si une colonne interdite apparaît.
- **Tests automatisés** : modifier le futur (retard réel, météo observée) ne doit **pas** changer
  les features passées.

> C'est la différence entre un modèle **déployable** et un modèle qui triche.
> Si on laissait `arr_delay` dans les features, le ROC-AUC serait proche de 1… et le modèle inutile.

---

## 9. Phase 5 — Modélisation

### 9.1 Cible et horizon

- **Cible** : `is_late = 1` si `arr_delay ≥ 15 min` (vols réalisés uniquement).
- **Horizon** : T = départ programmé **− 2 h**.

### 9.2 Découpage temporel strict

| Split | Période | Vols | Taux de retard |
|---|---|---|---|
| Entraînement | 1 janv. → 31 août | **887 774** | **26,1 %** |
| Validation | 1 sept. → 31 oct. | **234 976** | 14,9 % |
| Test | 1 nov. → 31 déc. | **222 382** | **19,5 %** |

**Pourquoi pas un split aléatoire ?** En production, on prédit le futur avec un modèle entraîné
sur le passé. Un split aléatoire mélangerait les périodes et donnerait une performance
artificiellement optimiste. Ici, le test est **postérieur** à tout l'entraînement.

### 9.3 Cinq candidats

| Modèle | Type | Rôle |
|---|---|---|
| Régression logistique | linéaire | baseline interprétable |
| Random Forest | arbres | robuste, non linéaire |
| HistGradientBoosting | boosting | rapide, NaN natifs |
| XGBoost | boosting | référence industrielle |
| **LightGBM** | boosting | **retenu** |

Prétraitement : imputation médiane + indicateur pour la logistique ; les arbres gèrent les NaN.
Les catégorielles sont encodées (one-hot / catégories natives selon le modèle).

### 9.4 Sélection et calibration

- Le modèle est choisi sur la **validation** (PR-AUC), **jamais sur le test**.
- **Calibration isotonique** ajustée sur la validation (pas sur le test).
- **Seuil de décision 0,2388** : maximisation du F1 sur la validation (pas 0,5 arbitraire).

### 9.5 Résultats sur le test

| Modèle | PR-AUC val. | ROC-AUC test | PR-AUC test (brut) |
|---|---|---|---|
| **LightGBM** | **0,488** | **0,794** | **0,596** |
| XGBoost | 0,486 | 0,793 | 0,579 |
| HistGB | 0,484 | 0,793 | 0,592 |
| Random Forest | 0,466 | 0,785 | 0,573 |
| LogReg | 0,358 | 0,745 | 0,478 |

**Modèle retenu, calibré, sur le test :**

| Mesure | Valeur |
|---|---|
| ROC-AUC | 0,794 |
| PR-AUC | **0,589** |
| Précision | 0,493 |
| Rappel | 0,590 |
| F1 | 0,537 |
| Brier | 0,116 |
| **ECE** | **0,010** |
| Seuil | 0,239 |

**Baselines :**

| Baseline | ROC-AUC | PR-AUC |
|---|---|---|
| Taux moyen constant | 0,500 | **0,195** |
| Historique de route seul | 0,583 | 0,247 |

➡️ Le modèle **triple presque** la PR-AUC d'une règle naïve.

### 9.6 Calibration : pourquoi c'est décisif

Un modèle à arbres peut annoncer 70 % alors que la fréquence réelle est 50 %.
La calibration isotonique aligne les probabilités sur les fréquences.
**ECE = 0,010** : quand le modèle dit 40 %, cela arrive environ 40 % du temps.
C'est ce qui rend le chiffre **utilisable pour décider**, pas seulement pour classer.

### 9.7 Stabilité par sous-groupe (test)

| Aéroport | n | Taux | ROC-AUC | PR-AUC |
|---|---|---|---|---|
| ATL | 56 796 | 17,8 % | 0,774 | 0,530 |
| DEN | 50 546 | 18,5 % | **0,821** | **0,641** |
| DFW | 49 923 | 22,8 % | 0,800 | 0,625 |
| JFK | 20 312 | 18,1 % | 0,789 | 0,574 |
| ORD | 44 805 | 20,0 % | 0,775 | 0,548 |

Les performances varient mais restent solides : DEN/DFW ont des retards plus marqués,
ATL/ORD plus diffus.

### 9.8 Importance des variables (permutation, PR-AUC)

| Feature | Importance |
|---|---|
| **`buffer_after_inbound_min`** | **0,256** |
| `dep_hour` | 0,027 |
| `turnaround_sched_min` | 0,026 |
| `origin_dep_delay_rate_3h` | 0,025 |
| `fc_temperature_2m` | 0,017 |
| `carrier` | 0,016 |
| `fc_precip_next3h` | 0,011 |
| `distance` | 0,009 |
| `prev_leg_status` | 0,007 |
| `route_flights_28d` | 0,005 |

La marge après le vol entrant domine **dix fois** la variable suivante : la rotation est le mécanisme central.

### 9.9 Pourquoi pas un réseau de neurones ?

Les données sont **tabulaires**, avec des variables hétérogènes et des NaN. Les gradient boosting
sont l'état de l'art sur ce type de données : plus rapides, plus robustes, plus interprétables.
Un réseau profond ajouterait de la complexité sans gain démontré.

### 9.10 Gestion du déséquilibre

Pas de sur-échantillonnage agressif (il déformerait les probabilités). On agit sur :
- la **métrique** (PR-AUC, adaptée aux classes minoritaires) ;
- le **seuil** (0,239, maximisation du F1 sur validation) ;
- la **calibration**.

---

## 10. Phase 6 — Explicabilité

### 10.1 Principe

Valeurs de **Shapley** estimées par **échantillonnage de permutations** (Monte-Carlo),
**modèle-agnostique** (fonctionne pour logistique, forêt, boosting, sans dépendre de `shap`).

Propriété d'**efficience** :

```
p(vol) − p_moyenne(référence) = Σ contributions des variables
```

Une contribution **positive** augmente le risque estimé, une **négative** le diminue.
L'unité est le **point de probabilité calibrée**, pas un score arbitraire.

### 10.2 Global vs local

- **Local** : pour un vol, la liste des facteurs + / − et leur poids.
- **Global** : moyenne des |contributions| sur un échantillon (`shap_global_importance.csv`).

Top facteurs globaux (contribution moyenne absolue) :

| Feature | Contribution |
|---|---|
| `buffer_after_inbound_min` | **0,0999** |
| `dep_hour` | 0,0411 |
| `origin_dep_delay_rate_3h` | 0,0316 |
| `carrier_origin_delay_rate_28d` | 0,0300 |
| `turnaround_sched_min` | 0,0277 |
| `distance` | 0,0178 |
| `fc_dew_point_2m` | 0,0157 |
| `carrier` | 0,0150 |
| `route_delay_rate_28d` | 0,0150 |
| `fc_precip_next3h` | 0,0142 |

### 10.3 La phrase à dire

> « Ce sont des **associations apprises par le modèle**, pas des causes certaines.
> Une contribution élevée signifie que le modèle s'appuie sur cette variable, pas qu'elle
> provoque le retard à elle seule. »

Un graphique SHAP « summary » global est produit **en plus** si la librairie `shap` est installée,
mais les explications locales n'en dépendent pas.

---

## 11. Phase 7 — Les agents

### 11.1 Architecture

```
Question de l'utilisateur
        │
        ▼
Orchestrateur (routage)
   ├── Agent 1 · Flight & Weather Analyst   → données, statistiques, SQL
   └── Agent 2 · ML Risk & Decision Advisor → risque, SHAP, actions, what-if
        │
        ▼
Réponse + liste des outils appelés + sources
```

### 11.2 Agent 1 — Flight & Weather Analyst (10 outils)

| Outil | Réponse |
|---|---|
| `airport_delay_ranking` | classement des aéroports par taux de retard |
| `compare_airports` | comparaison de deux aéroports |
| `carrier_delay_ranking` | classement des compagnies |
| `delay_by_hour` | taux par heure locale |
| `delay_by_month` | saisonnalité |
| `precipitation_impact` | effet des précipitations observées |
| `wind_impact` | effet des rafales observées |
| `extreme_delays` | plus gros retards |
| `delay_drivers` | facteurs associés (modèle + corrélations) |
| `run_sql` | **SELECT lecture seule** sur la table `flights` (DuckDB) |

Exemples de questions : « Quels aéroports ont le plus de retards ? »,
« Compare JFK et ATL », « Que se passe-t-il sous fortes pluies ? ».

### 11.3 Agent 2 — ML Risk & Decision Advisor (6 outils)

| Outil | Réponse |
|---|---|
| `find_flights` | retrouver un vol (origine, date, compagnie, heure) |
| `predict_risk` | probabilité calibrée + niveau |
| `explain_prediction` | facteurs Shapley + / − |
| `what_if` | scénario et nouvelle probabilité |
| `recommend_actions` | pistes de surveillance selon niveau + facteurs |
| `model_card` | performances, seuil, limites |

Exemple de sortie :

> 🔴 **Risque estimé : 62 % — niveau Élevé**
> Facteurs : marge après vol entrant (−18 pts), heure de pointe (+6 pts), pluie prévue (+5 pts)…
> Recommandation : surveillance prioritaire, vérifier la rotation, prévoir une marge.
> *Probabilité, pas certitude.*

### 11.4 Deux modes

| Mode | Fonctionnement | Avantages |
|---|---|---|
| **Règles (défaut)** | routage + réponses déterministes à partir des outils | reproductible, sans clé API, testable |
| **LLM (option)** | Anthropic tool use : le LLM choisit les outils et formule | plus souple, mêmes garde-fous |

En cas d'échec API → **repli automatique** en mode règles.

### 11.5 Les garde-fous

1. **Aucun chiffre inventé** : chaque nombre provient d'un outil ; les appels sont affichés.
2. **Vol inconnu** → message d'erreur, pas de prédiction inventée (testé).
3. **SQL** : un seul `SELECT`/`WITH`, mots-clés d'écriture interdits, DuckDB en mémoire,
   accès externe désactivé, limite de 200 lignes (testé).
4. **Disclaimer** : probabilité, pas certitude ; association, pas causalité.

### 11.6 Le briefing collaboratif

L'**Agent 1** apporte le contexte de l'aéroport (taux, heure, météo), puis l'**Agent 2**
calcule le risque du vol, l'explique et propose des actions. Les deux panneaux sont affichés
côte à côte dans le dashboard.

---

## 12. Phase 8 — What-if

### 12.1 Paramètres autorisés

| Paramètre | Effet |
|---|---|
| `wind_gust_kmh` | rafales ; met à jour rafales max 3 h et plafonne le vent moyen |
| `wind_gust_factor` | rafales × facteur |
| `wind_speed_kmh` | vent moyen ; remonte les rafales si nécessaire |
| `precipitation_mm_h` | pluie ; cumul 3 h = 3 × pluie, flag pluie si > 0,1 mm et T > 1 °C |
| `precipitation_factor` | pluie × facteur |
| `snowfall_cm_h` | neige ; flag neige si > 0,1 cm/h |
| `visibility_m` | visibilité ; flag brouillard si < 1 000 m |
| `departure_hour` | heure ; met à jour l'indicateur de pointe et le taux historique origine×heure |

### 12.2 Cohérence et transparence

- Les changements sont **listés** (avant → après).
- Les autres variables restent **figées** à leur valeur observée.
- Sortie : probabilité de base, probabilité scénario, delta, niveau avant/après, changements, disclaimer.
- `sweep()` produit une **courbe de sensibilité** (ex. rafales de 10 à 90 km/h).

### 12.3 La limite à répéter

> « C'est une **simulation du modèle** : elle montre comment la probabilité réagit,
> sans prouver de causalité ni prévoir la météo réelle. »

Exemple de démo : « et si les rafales atteignaient 70 km/h avec 4 mm de pluie ? »
→ le risque passe de ~34 % à ~58 %.

---

## 13. Phase 9 — Dashboard Streamlit

### 13.1 Les 4 espaces

| Espace | Question | Contenu |
|---|---|---|
| **Executive Overview** | Où en sont les opérations ? | 5 KPI, courbe mensuelle, retards par aéroport, heatmap jour × heure |
| **Flight & Weather Analytics** | Où, quand, dans quelles conditions ? | 4 onglets : compagnies, heures/jours, météo, situations extrêmes |
| **Predictive Intelligence** | Quel risque pour ce vol, et pourquoi ? | sélection d'un vol, jauge, écart au référentiel, facteurs SHAP, importance globale, évaluation |
| **AI Decision Center** | Que faire ? | profils agents, briefing 2 panneaux, chat routé, what-if + courbe |

### 13.2 Détails d'interface

- Thème sombre « tour de contrôle » (navy, cyan, orange).
- Cartes KPI, graphiques **Plotly** interactifs.
- **Filtres globaux** : aéroports, compagnies, période.
- **Rejeu historique** : le retard réel n'est affiché que pour le backtest, jamais comme feature.
- Chaque réponse d'agent affiche les **outils appelés** et la **source**.

### 13.3 Pourquoi Streamlit

Prototypage rapide en Python, sans front-end séparé, adapté à une démo et à un usage analytique.
Pour une production multi-utilisateurs, on passerait par une API + front dédié.

---

## 14. Couche BI — Zoho Analytics

### 14.1 Principe

On n'envoie **jamais le brut** : uniquement **6 tables agrégées**, prêtes à visualiser.

| Table Zoho | Contenu | Lignes |
|---|---|---|
| `AS_Airport_Day` | jour × aéroport | 1 830 |
| `AS_Carrier_Day` | jour × compagnie × aéroport | 18 905 |
| `AS_Weather_Impact` | retards par classe météo | 80 |
| `AS_Model_Summary` | métriques du modèle (val/test, brut/calibré) | 4 |
| `AS_Model_Calibration` | probabilité prédite vs observée | 50 |
| `AS_Risk_Shortlist` | top 10 vols à risque / jour / aéroport | 3 050 |

### 14.2 Traçabilité

- **Manifeste** `manifest.json` : date de génération, lignes, colonnes, octets, **SHA-256** par fichier.
- Mode **dry-run** par défaut ; `--push` pour envoyer réellement.
- Utile pour des décideurs qui ne lancent pas Python ; Streamlit reste la couche décision/agents.

---

## 15. Tests et reproductibilité

### 15.1 44 tests automatisés (37 fonctions, certaines paramétrées)

| Domaine | Ce qui est vérifié |
|---|---|
| Intégration / pipeline | fuseaux horaires, jointures, volumes, schéma |
| Anti-fuite | colonnes interdites, futur modifié → features passées inchangées |
| Features | historique strictement antérieur, fenêtre 3 h, rotation à T |
| Modèle | métriques, probabilités valides, choix sur validation, baseline battue |
| Shapley | additivité, détection d'un signal planté |
| What-if | seuls les paramètres demandés changent, monotonie vent en moyenne, paramètre inconnu rejeté, disclaimer |
| Agents | routage, chiffres issus des outils, vol inconnu, demande d'info manquante |
| SQL | `SELECT` autorisé, requêtes dangereuses bloquées |
| Zoho | génération des 6 tables, manifeste |

Exécution : `pytest -q tests` → **44 passed** (données synthétiques, sans réseau).

### 15.2 Reproductibilité

- Dépendances figées : `requirements.txt`.
- Pipeline par étapes : `--from`, `--only`, `--synthetic`.
- Artefacts : rapports Markdown, JSON de métriques, modèle `joblib`, manifeste BI.
- Mode synthétique pour tester hors ligne (bandeau « DONNÉES SYNTHÉTIQUES » explicite).

---

## 16. Limites et éthique

| # | Limite | Conséquence |
|---|---|---|
| 1 | **Prévisions historiques recomposées** | ce n'est pas exactement le bulletin émis à T−2 h |
| 2 | **Grille météo 9–25 km** | ce n'est pas un METAR/TAF de piste |
| 3 | **Périmètre 2024 / 5 aéroports** | pas de généralisation directe |
| 4 | **Shapley & what-if non causaux** | ils décrivent le modèle, pas le monde |
| 5 | **Dérive** 26,1 % → 19,5 % | test nov.–déc. (fêtes, hiver) plus facile/différent |
| 6 | **Causes BTS déclaratives** | post-vol, EDA uniquement, jamais features |
| 7 | **Prototype batch** | pas de temps réel, pas de décision automatisée |

**Éthique** : pas de donnée personnelle, pas de décision automatique, pas de notation des passagers.
L'outil **aide** un opérateur ; il ne le remplace pas.

---

## 17. Perspectives

1. **Météo temps réel** : brancher METAR/TAF et le statut de vol live.
2. **Extension du périmètre** : autres aéroports, autres années, compagnies.
3. **Coûts asymétriques** : optimiser le seuil selon le coût d'un retard vs d'une action.
4. **Monitoring de dérive** : suivi des distributions et des performances, réentraînement.
5. **API + alerting** : exposer les scores, notifier les vols à risque.
6. **Analyse causale / uplift** : passer de « associé à » à « effet de l'action ».

---

## 18. Carte du code

```
aerosentinel-ai/
├── ingestion/
│   ├── ingest_bts.py              # 12 mois BTS, téléchargement reprenable (.part)
│   ├── ingest_weather_archive.py  # météo observée (ERA5)
│   ├── open_meteo.py              # collecte partagée archive/forecast
│   └── ingest_weather_forecast.py # prévisions historiques
├── src/aerosentinel/
│   ├── config.py                  # aéroports, chemins, features, anti-fuite, seuils
│   ├── integrate.py               # UTC, jointures, rotation, Parquet/DuckDB
│   ├── quality.py                 # inventaire + contrôles
│   ├── eda.py / analytics.py      # analyses et figures
│   ├── features.py                # 46 features, historique, ops, rotation
│   ├── modeling.py                # 5 modèles, split, calibration, métriques
│   ├── explain.py                 # Shapley par permutations
│   ├── whatif.py                  # scénarios cohérents + sweep
│   └── agents/
│       ├── orchestrator.py        # routage, briefing
│       ├── analyst.py             # agent 1 (règles)
│       ├── advisor.py             # agent 2 (règles)
│       ├── tools.py               # 10 + 6 outils, SQL guard
│       ├── base.py / context.py   # LLM optionnel, contexte projet
├── app/
│   ├── streamlit_app.py           # 4 espaces
│   ├── ui.py                      # thème, composants
│   └── demo.py                    # démo console (plan B)
├── scripts/
│   ├── run_pipeline.py            # orchestrateur de pipeline
│   └── sync_zoho.py               # 6 tables agrégées + manifeste
├── tests/                         # 44 tests
├── reports/                       # rapports, métriques, figures
└── docs/                          # ARCHITECTURE, DEMO, ZOHO_ANALYTICS
```

---

## 19. Glossaire

| Terme | Définition |
|---|---|
| **Cible** | ce que l'on prédit : retard ≥ 15 min |
| **Feature** | variable d'entrée du modèle |
| **Fuite temporelle** | utiliser une information indisponible au moment de la prédiction |
| **Split temporel** | découper train/validation/test dans le temps |
| **ROC-AUC** | capacité à classer un vol en retard au-dessus d'un vol à l'heure |
| **PR-AUC** | compromis précision/rappel, adapté aux classes minoritaires |
| **Brier** | erreur quadratique moyenne des probabilités |
| **ECE** | écart moyen entre probabilité annoncée et fréquence observée |
| **Calibration** | rendre les probabilités honnêtes |
| **Seuil** | probabilité au-delà de laquelle on classe « à risque » |
| **Shapley** | répartition additive de la prédiction entre les variables |
| **What-if** | simulation : modifier une entrée et recalculer |
| **Baseline** | modèle de référence naïf |
| **Dérive** | changement de distribution entre entraînement et production |
| **Parquet / DuckDB** | stockage colonne / base SQL embarquée |
| **Tool use** | capacité d'un LLM à appeler des fonctions |
| **Garde-fou** | règle qui empêche une action interdite |

---

## 20. Annexe — chiffres clés et commandes

### 20.1 Chiffres à connaître

| Élément | Valeur |
|---|---|
| Vols périmètre / modelables | **1 367 537 / 1 345 132** |
| Legs entrants reconstruits | **1 363 255** |
| Taux de retard | **23,1 %** |
| Retard moyen / P90 | **9,0 min / 49 min** |
| Split train / val / test | **887 774 / 234 976 / 222 382** |
| Base train / test | **26,1 % / 19,5 %** |
| ROC-AUC test | **0,794** |
| PR-AUC test calibré / naïf | **0,589 / 0,195** |
| Précision / Rappel / F1 | **0,493 / 0,590 / 0,537** |
| ECE | **0,010** |
| Seuil | **0,239** |
| Niveaux | Faible **< 19,6 %** · Modéré **< 52,2 %** · Élevé **≥ 52,2 %** |
| Facteur n°1 | **marge après vol entrant** |
| Features / tests / tables BI | **46 / 41 / 6** |

### 20.2 Commandes

```bash
# Installation
pip install -r requirements.txt

# Données (si besoin)
python ingestion/ingest_bts.py
python ingestion/ingest_weather_archive.py
python ingestion/ingest_weather_forecast.py

# Pipeline complet ou partiel
python scripts/run_pipeline.py
python scripts/run_pipeline.py --from features
python scripts/run_pipeline.py --only train,explain

# Dashboard
streamlit run app/streamlit_app.py

# Démo console (plan B)
python app/demo.py

# Tests
pytest -q tests

# PowerPoint
python presentation/generate_pptx.py
powershell -ExecutionPolicy Bypass -File presentation/export_preview.ps1
```
