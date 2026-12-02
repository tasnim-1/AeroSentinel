# 🖥️ AeroSentinel AI — Contenu des slides

> **Mode d'emploi** : chaque slide contient le texte à afficher, le visuel à insérer et les notes orales.
> Les slides marquées **`(option)`** peuvent être sautées pour une version courte.
> Les chemins de visuels sont relatifs à la racine du projet.
>
> **Version PowerPoint** : `AeroSentinel_AI_Soutenance.pptx` reprend ces contenus en **26 slides**
> (qualité + intégration fusionnées, agents fusionnés, slides optionnelles retirées) et ajoute
> une slide **EDA — temps** (heures/jours/saisons + heatmap). Les notes orales y sont incluses.

---

## Slide 1 — Titre

**Kicker :** Projet Data & Intelligence Artificielle

**Titre :** **AeroSentinel AI**
**Sous-titre :** *De la donnée de vol à la décision opérationnelle.*

**À afficher :**
- « À deux heures du départ : quel est le risque de retard, pourquoi, et que faire ? »
- BTS On-Time 2024 · Open-Meteo · 5 hubs américains
- Prénom Nom — Formation / Année — Date

**Visuel :** `reports/figures/dashboard_executive_overview.jpeg` en fond ou à droite.

**Notes orales (30 s) :**
> « Bonjour. Mon projet s'appelle AeroSentinel AI. C'est une plateforme complète qui transforme des données de vol réelles en une décision opérationnelle : deux heures avant le départ, elle estime le risque de retard à l'arrivée, explique pourquoi, et propose des actions. »

**Transition :** « Pourquoi ce sujet ? »

---

## Slide 2 — Sommaire

**Titre :** **Du problème à la décision : 6 étapes**

**À afficher :**
1. Le problème et l'idée
2. Les données et leur traitement
3. La prédiction et sa validation
4. L'explicabilité (SHAP) et le what-if
5. Les deux agents intelligents
6. Le dashboard et la mise en production

**Visuel :** frise horizontale en 6 blocs (icônes).

**Notes orales (15 s) :**
> « Je vais suivre le chemin complet de la donnée : d'abord le problème, puis les données, le modèle, l'explication, les agents et enfin le produit. »

---

## Slide 3 — Le problème

**Kicker :** 01 / Contexte

**Titre :** **Un retard coûte cher, mais on ne sait pas assez tôt quels vols surveiller**

**À afficher :**
- **23,1 %** des vols 2024 sur 5 hubs US arrivent avec ≥ 15 min de retard.
- Retard moyen : **9 min** ; 90ᵉ percentile : **49 min**.
- Conséquences : coûts compagnie, correspondances ratées, passagers, image.
- Le vrai besoin : **prioriser la surveillance** à T−2 h, pas constater après coup.

**Visuel :** `reports/figures/eda_airports.png` ou une capture KPI.

**Notes orales (45 s) :**
> « Un retard n'est pas seulement un chiffre : c'est un coût. Or les outils classiques sont descriptifs : ils disent ce qui s'est passé. Le besoin métier, c'est d'anticiper : deux heures avant le départ, quels vols ont le plus de risque, et pourquoi ? »

**Transition :** « D'où l'idée d'AeroSentinel. »

---

## Slide 4 — L'idée & la proposition de valeur

**Kicker :** 02 / Idée

**Titre :** **Prédire, expliquer, décider — les trois piliers**

**À afficher :**
| Pilier | Question | Réponse apportée |
|---|---|---|
| **Prédire** | Quel risque ? | Probabilité **calibrée** de retard ≥ 15 min, à T−2 h |
| **Expliquer** | Pourquoi ? | Contributions **Shapley** par vol + facteurs globaux |
| **Décider** | Que faire ? | Niveau de risque + **pistes de surveillance** + what-if |

- Un **produit complet**, pas un notebook : ingestion → modèle → agents → dashboard.
- **Périmètre** : 2024 · ATL, ORD, DFW, DEN, JFK · BTS + Open-Meteo.

**Visuel :** schéma 3 colonnes « Prédire / Expliquer / Décider ».

**Notes orales (45 s) :**
> « L'idée, c'est de ne pas s'arrêter à une probabilité. Un modèle qui dit "62 % de risque" sans expliquer ni proposer d'action n'aide pas un opérationnel. AeroSentinel répond aux trois questions : quel risque, pourquoi, et que fait-on ? »

**Transition :** « Voyons les données. »

---

## Slide 5 — Périmètre & sources

**Kicker :** 03 / Données

**Titre :** **Trois sources, un an, cinq hubs**

**À afficher :**
| Source | Rôle | Volume |
|---|---|---|
| **BTS On-Time** | Vols, horaires, retards, causes | **12 CSV mensuels**, 7 079 061 lignes, 110 colonnes → 26 gardées |
| **Open-Meteo Archive (ERA5)** | Météo **observée** (EDA) | 8 784 h × 5 aéroports |
| **Open-Meteo Historical Forecast** | Météo **prévue** (modèle) | 8 784 h × 5 aéroports |

- **5 aéroports** : Atlanta, Chicago O'Hare, Dallas/Fort Worth, Denver, New York JFK.
- **Pourquoi deux météos ?** L'archive sert à comprendre ; la prévision sert à prédire sans tricher.

**Visuel :** carte des 5 hubs ou tableau des sources.

**Notes orales (45 s) :**
> « La subtilité, c'est la météo. On dispose de la météo observée, mais elle n'est pas disponible deux heures avant le vol. Pour le modèle, j'utilise donc les prévisions historiques. L'observé ne sert qu'à l'analyse rétrospective. »

**Transition :** « Comment passe-t-on de 7 millions de lignes à une prédiction ? »

---

## Slide 6 — Architecture en 9 étapes

**Kicker :** 04 / Méthode

**Titre :** **Un pipeline reproductible, de l'ingestion au dashboard**

**À afficher :**
```
BTS + Open-Meteo
   ↓ ingestion (téléchargement reprenable)
1. Qualité        → rapports de contrôle
2. Intégration    → UTC, jointures, Parquet + DuckDB
3. EDA            → compréhension, figures
4. Features       → 46 variables connues à T−2 h
5. Modèle         → 5 candidats, split temporel, calibration
6. Explications   → Shapley local + global
7. Agents         → Analyst + Advisor + orchestrateur
8. What-if        → simulations de scénarios
9. Streamlit      → 4 espaces de décision
```

- Chaque étape est **relançable** : `python scripts/run_pipeline.py --from features`.
- **Traçabilité** : rapports, JSON de métriques, modèle sérialisé, manifeste BI.

**Visuel :** reprendre le schéma de `docs/ARCHITECTURE.md`.

**Notes orales (60 s) :**
> « Le projet est un pipeline en 9 étapes. Chaque étape produit un artefact : un rapport, une table, un modèle. On peut relancer à partir de n'importe quelle étape. C'est ce qui rend le travail reproductible et vérifiable. »

---

## Slide 7 — Qualité des données

**Kicker :** 05 / Qualité

**Titre :** **22 fichiers contrôlés, zéro problème bloquant**

**À afficher :**
- **12/12 mois** BTS présents · **0 doublon** sur la clé vol.
- **0 trou horaire**, **0 doublon d'horodatage**, **0 valeur hors bornes** en météo.
- **0 échec** de conversion UTC ; couverture météo **99,95 %**.
- Cas extrêmes **conservés** : 327 retards > 1 000 min (réels, pas des erreurs).
- Valeurs manquantes d'arrivée **attendues** pour annulés/déroutés.

**Visuel :** extrait de `reports/quality_report.md` ou tableau de synthèse.

**Notes orales (45 s) :**
> « Avant de modéliser, j'ai audité les données : inventaire, doublons, trous horaires, bornes physiques, cohérence des colonnes. Le rapport ne relève aucun problème bloquant. Les cas extrêmes sont conservés : un retard de 2 400 minutes existe réellement, ce n'est pas une aberration à supprimer. »

**Transition :** « La partie la plus technique : l'intégration. »

---

## Slide 8 — Intégration & data engineering

**Kicker :** 06 / Data engineering

**Titre :** **Le vrai défi : recoller les vols et la météo sans fuite temporelle**

**À afficher :**
- **Heures locales → UTC** avec gestion des changements d'heure (heures ambiguës/inexistantes).
- **Jointure exacte** vol ↔ météo prévue sur `(aéroport d'origine, heure UTC de départ)`.
- **Rotation de l'avion** : reconstruction du vol précédent via `tail_number` (`merge_asof`, tolérance 16 h).
- **Stockage** : Parquet (rapide, compressé) + **DuckDB** (catalogue SQL).
- Résultat : **1 367 537 vols**, **1 363 255 legs entrants**, **1 345 132 vols modelables**.

**Visuel :** schéma de jointure ou tableau des volumes.

**Notes orales (60 s) :**
> « Le point délicat, c'est que les vols sont en heure locale et la météo en UTC. Si on se trompe, on joint la météo d'une heure fausse. J'ai donc converti chaque vol selon le fuseau de son aéroport, en gérant l'heure d'été. Ensuite, j'ai reconstruit la rotation de l'avion : le vol précédent du même appareil, pour savoir s'il arrive déjà en retard. »

---

## Slide 9 — EDA : vue d'ensemble

**Kicker :** 07 / Comprendre

**Titre :** **Où et quand les retards apparaissent-ils ?**

**À afficher :**
- **DFW** le plus touché (**27,1 %**) ; **ATL** le moins (**19,9 %**).
- Compagnies : **Frontier 30,2 %**, **American 30,0 %** … **Republic 14,1 %**.
- **20 h** = créneau le plus à risque (**32,6 %**) ; **vendredi** 25,5 % ; **juillet** 33,5 %.
- Message : les retards sont **structurés**, donc prévisibles en partie.

**Visuel :** `reports/figures/eda_airports.png` + `reports/figures/eda_carriers.png`.

**Notes orales (45 s) :**
> « L'exploration montre que le retard n'est pas aléatoire : il dépend de l'aéroport, de la compagnie, de l'heure, du jour et de la saison. C'est cette structure que le modèle va apprendre. »

---

## Slide 10 — EDA : météo

**Kicker :** 08 / Comprendre

**Titre :** **La météo compte, mais moins que l'exploitation**

**À afficher :**
- Précipitations : **21,1 %** de retards à 0 mm → **48,2 %** au-delà de 3 mm.
- Rafales : **19,8 %** sous 20 km/h → **33,4 %** au-delà de 50 km/h.
- Corrélation la plus forte : **pluie prévue sur 3 h** (ρ = 0,140), puis précipitations (0,131), pression (−0,112).
- **Association descriptive**, pas causalité.

**Visuel :** `reports/figures/eda_weather.png` + `reports/figures/eda_heatmap.png`.

**Notes orales (45 s) :**
> « La météo a un effet net : on passe de 21 % de retards sans pluie à 48 % avec plus de 3 mm. Mais les corrélations restent modestes : la météo explique une partie, pas tout. Le reste vient de l'exploitation. »

---

## Slide 11 — EDA : causes déclarées

**Kicker :** 09 / Comprendre

**Titre :** **75 % des minutes de retard viennent de l'exploitation, pas de la météo**

**À afficher :**
| Cause déclarée | Part |
|---|---|
| Avion entrant en retard (`late_aircraft`) | **39,8 %** |
| Compagnie (`carrier`) | **35,7 %** |
| Réseau / contrôle aérien (`NAS`) | **18,1 %** |
| Météo (`weather`) | **6,3 %** |
| Sûreté (`security`) | **0,1 %** |

- ⚠️ Causes **déclarées après le vol** → **jamais** utilisées comme variables prédictives.
- Cohérence avec le modèle : la **marge après le vol entrant** est le facteur n°1.

**Visuel :** camembert de l'onglet *Situations extrêmes* (capture) ou graphique généré.

**Notes orales (45 s) :**
> « Ce graphique est un bon exemple de rigueur. Les causes sont déclarées après le vol : on ne peut donc pas les utiliser pour prédire. Mais elles éclairent le résultat : 75 % des minutes viennent de l'exploitation, et le facteur n°1 du modèle est justement la marge après l'avion entrant. »

---

## Slide 12 — Feature engineering

**Kicker :** 10 / Features

**Titre :** **46 variables, toutes disponibles à T−2 h**

**À afficher :**
| Famille | Exemples | Nb |
|---|---|---|
| Horaire & calendrier | heure, jour, mois, pointe, jours fériés | 6 |
| Vol | distance, durée programmée | 2 |
| Météo **prévue** | température, pluie 3 h, rafales, visibilité, orage… | 20 |
| Historique de retards | route/compagnie/aéroport, jours antérieurs | 5 |
| État de l'aéroport | départs déjà effectués dans les 3 h avant T | 3 |
| Rotation de l'avion | retard du vol précédent, escale, **marge** | 6 |
| Catégorielles | compagnie, origine, destination, statut du vol précédent | 4 |

- **42 numériques + 4 catégorielles = 46 features**.
- Taux historiques **lissés** et calculés sur des jours **strictement antérieurs**.

**Visuel :** tableau des 6 familles + schéma de la chronologie T−2 h.

**Notes orales (60 s) :**
> « Chaque variable a été choisie parce qu'elle est disponible deux heures avant le départ. Pour l'historique, je calcule les taux de retard sur les jours précédents uniquement, jamais le jour même. Pour la rotation, je reconstruis ce que l'on sait de l'avion entrant à l'instant T. »

---

## Slide 13 — Le garde-fou anti-fuite

**Kicker :** 11 / Rigueur

**Titre :** **Interdire au modèle de regarder le futur**

**À afficher :**
- Colonnes **post-vol interdites** : `arr_delay`, `arr_del15`, `taxi_out`, causes `post_*`, `actual_*`…
- Préfixes bannis : `arr_`, `post_`, `actual_`, `obs_`, `taxi_`.
- **`assert_no_leakage()`** vérifie chaque liste de features avant entraînement.
- **Tests automatisés** : modifier le futur ne change pas les features passées.
- Résultat : un modèle **déployable**, pas un modèle qui triche.

**Visuel :** extrait de `config.py` (POST_FLIGHT_COLUMNS) + schéma « passé / futur ».

**Notes orales (60 s) :**
> « C'est le point que je veux le plus défendre. En prédiction, la tentation est d'utiliser le retard réel ou les causes : le modèle serait parfait… et inutile. J'ai donc codé un garde-fou : certaines colonnes sont interdites, et des tests vérifient que si je modifie le futur, les variables d'entrée ne changent pas. »

**Transition :** « Voyons le modèle. »

---

## Slide 14 — Protocole ML

**Kicker :** 12 / Modélisation

**Titre :** **Un protocole honnête : split temporel et sélection sur validation**

**À afficher :**
- **Cible** : retard à l'arrivée ≥ 15 min.
- **Horizon** : T = départ programmé − 2 h.
- **Split temporel** (jamais aléatoire) :
  - Entraînement : janv. → 31 août = **887 774 vols**
  - Validation : sept. → oct. = **234 976 vols**
  - Test : nov. → déc. = **222 382 vols**
- **5 modèles** : logreg, Random Forest, HistGradientBoosting, XGBoost, LightGBM.
- **Choix sur la validation** (PR-AUC), **jamais sur le test**.
- **Calibration isotonique** ajustée sur la validation.

**Visuel :** frise chronologique du split + logos des 5 modèles.

**Notes orales (60 s) :**
> « Je n'ai pas fait de split aléatoire : ce serait une faute, car on mélangerait le futur et le passé. J'entraîne jusqu'au 31 août, je valide en septembre-octobre, je teste en novembre-décembre. Le modèle est choisi sur la validation, puis calibré. Le test ne sert qu'une fois, à la fin. »

---

## Slide 15 — Résultats

**Kicker :** 13 / Résultats

**Titre :** **LightGBM retenu : ROC-AUC 0,794, PR-AUC 0,589**

**À afficher :**
| Modèle | PR-AUC validation | ROC-AUC test | PR-AUC test* |
|---|---|---|---|
| **LightGBM** | **0,488** | **0,794** | **0,596** |
| XGBoost | 0,486 | 0,793 | 0,579 |
| HistGB | 0,484 | 0,793 | 0,592 |
| Random Forest | 0,466 | 0,785 | 0,573 |
| LogReg | 0,358 | 0,745 | 0,478 |

\* PR-AUC test du modèle **brut** ; après calibration, le modèle retenu atteint **0,589**.

**Modèle retenu, calibré, sur le test :**
- Precision **0,493** · Recall **0,590** · F1 **0,537**
- **ECE 0,010** : probabilités fiables
- Baseline naïve : PR-AUC **0,195** → le modèle **triple** presque la précision.

**Visuel :** `reports/figures/model_evaluation.png` (ROC, PR, calibration).

**Notes orales (60 s) :**
> « Le modèle retenu est LightGBM. Sur le test, il atteint 0,794 de ROC-AUC et 0,589 de PR-AUC, contre 0,195 pour une baseline qui prédit toujours le taux moyen. La calibration est excellente : l'ECE est de 0,010, donc quand le modèle annonce 40 %, cela se produit dans environ 40 % des cas. »

---

## Slide 16 — Calibration & sous-groupes `(option)`

**Kicker :** 14 / Confiance

**Titre :** **Les probabilités sont fiables, et stables par aéroport**

**À afficher :**
- **ECE = 0,010** (test) : écart moyen entre probabilité annoncée et fréquence observée.
- ROC-AUC par aéroport : **0,774 → 0,821** ; PR-AUC : **0,530 → 0,641**.
- Le modèle est **meilleur sur DEN/DFW** (retards plus marqués) que sur ATL/ORD.
- Taux de base : **26,1 %** (train) → **19,5 %** (test) : dérive assumée.
- Seuils de risque **relatifs au taux d'entraînement** : Faible < 19,6 % · Modéré < 52,2 % · Élevé ≥ 52,2 %.

**Visuel :** courbe de calibration (3ᵉ panneau de `model_evaluation.png`) + tableau par aéroport.

**Notes orales (45 s) :**
> « La calibration est ce qui rend le modèle utilisable : une probabilité n'est utile que si elle est honnête. Elle l'est. On voit aussi que les performances varient selon l'aéroport, ce qui est normal : certains hubs ont des retards plus structurés. »

---

## Slide 17 — Explicabilité

**Kicker :** 15 / Explicabilité

**Titre :** **Pourquoi ce vol ? Les valeurs de Shapley, vol par vol**

**À afficher :**
- **Shapley par échantillonnage de permutations**, modèle-agnostique.
- Propriété d'efficience : `p(vol) − p(référence) = Σ contributions`.
- Top facteurs globaux :
  1. **Marge après le vol entrant**
  2. Heure de départ
  3. Part de départs en retard à l'origine (3 h avant T)
  4. Taux de retard récent de la compagnie
  5. Temps d'escale programmé
- Local : rouge = augmente le risque, vert = le diminue.
- ⚠️ **Associations apprises, pas des causes certaines.**

**Visuel :** `reports/figures/explain_global.png` + `reports/figures/demo_explanation.png`.

**Notes orales (60 s) :**
> « Un opérateur ne peut pas agir sur un chiffre global. J'explique donc chaque vol : quelles variables poussent le risque à la hausse ou à la baisse, et de combien de points de probabilité. C'est additif : la somme des contributions retombe exactement sur la probabilité. »

---

## Slide 18 — What-if

**Kicker :** 16 / Décision

**Titre :** **« Et si les rafales atteignaient 70 km/h ? »**

**À afficher :**
- Scénarios : **rafales, vent moyen, pluie, neige, visibilité, heure de départ**.
- Le modèle recalcule la probabilité ; les autres variables restent figées.
- Exemple : risque de **34 % → 58 %** avec des rafales à 70 km/h et 4 mm de pluie.
- ⚠️ **Simulation du modèle** : ni prévision météo, ni preuve de causalité.
- Usage : tester la **sensibilité** d'un vol avant de décider d'une action.

**Visuel :** courbe de sensibilité aux rafales (onglet What-if) ou `demo_explanation.png`.

**Notes orales (45 s) :**
> « Le what-if permet de répondre à une question concrète : si la météo se dégrade, que devient le risque ? C'est une simulation du modèle, pas une prévision. Cela aide à décider si l'on prépare une marge, un échange d'appareil ou une surveillance renforcée. »

---

## Slide 19 — Les agents

**Kicker :** 17 / Agents

**Titre :** **Deux agents spécialisés, un orchestrateur, zéro invention**

**À afficher :**
```
Question
   ↓
Orchestrateur (routage)
   ├── Agent 1 · Flight & Weather Analyst  → statistiques descriptives
   └── Agent 2 · ML Risk & Decision Advisor → risque, explication, action
   ↓
Réponse + outils appelés + sources
```

- **Mode par défaut : règles déterministes** (reproductible, sans clé API).
- **Option LLM** (Anthropic, tool use) avec garde-fous ; **repli automatique** si échec.
- **Chaque chiffre vient d'un outil** : les appels sont affichés dans l'interface.
- SQL **lecture seule** : un seul `SELECT`/`WITH`, pas d'accès fichier/réseau.

**Visuel :** `reports/figures/dashboard_ai_decision_center.jpeg`.

**Notes orales (60 s) :**
> « Les agents ne sont pas un chatbot qui invente. Le premier interroge les données, le second interroge le modèle. Chaque réponse est tracée : on voit les outils appelés et leur résultat. Le mode par défaut est déterministe, donc reproductible ; le LLM est une option de formulation, pas une source de vérité. »

---

## Slide 20 — Agent 1 : Flight & Weather Analyst

**Kicker :** 18 / Agents

**Titre :** **Agent 1 — répondre avec les données, pas avec des impressions**

**À afficher :**
- **10 outils** : classement aéroports/compagnies, comparaison, retards par heure/mois, pluie, rafales, extrêmes, facteurs, **SQL lecture seule**.
- Exemples de questions :
  - « Quels aéroports ont le plus de retards ? »
  - « Compare JFK et ATL. »
  - « Quelle est la situation pendant les fortes précipitations ? »
- Sortie : chiffres + **source** + éventuel avertissement « association, pas causalité ».

**Visuel :** capture du chat avec pastilles d'outils.

**Notes orales (45 s) :**
> « L'agent 1 est l'analyste. Il répond à des questions descriptives en appelant des fonctions d'analyse : classements, comparaisons, effet de la météo. Il peut même écrire une requête SQL, mais uniquement en lecture seule. »

---

## Slide 21 — Agent 2 : ML Risk & Decision Advisor `(option)`

**Kicker :** 19 / Agents

**Titre :** **Agent 2 — transformer une probabilité en décision**

**À afficher :**
- **6 outils** : `find_flights`, `predict_risk`, `explain_prediction`, `what_if`, `recommend_actions`, `model_card`.
- Sortie type :
  - « 🔴 Risque estimé : **62 %** — niveau **Élevé** »
  - Facteurs + / − en points de probabilité
  - Recommandation : **surveillance prioritaire**, actions concrètes
  - Disclaimer : probabilité, pas certitude
- **Briefing collaboratif** : l'Agent 1 donne le contexte aéroport, l'Agent 2 calcule le risque.

**Visuel :** capture du briefing en deux panneaux.

**Notes orales (45 s) :**
> « L'agent 2 prend un vol précis, calcule le risque, l'explique et propose des actions. Et les deux agents collaborent : dans le briefing, l'analyste apporte le contexte de l'aéroport, puis le conseiller apporte la décision. »

---

## Slide 22 — Streamlit : les 4 espaces

**Kicker :** 20 / Produit

**Titre :** **Un poste de contrôle, pas un notebook**

**À afficher :**
| Espace | Question |
|---|---|
| **Executive Overview** | Où en sont les opérations ? |
| **Flight & Weather Analytics** | Où, quand, dans quelles conditions ? |
| **Predictive Intelligence** | Quel risque pour ce vol, et pourquoi ? |
| **AI Decision Center** | Que faire ? (agents + what-if) |

- Thème sombre « tour de contrôle », cartes KPI, graphiques Plotly.
- Barre latérale : aéroports, compagnies, période.
- **4 captures prêtes** dans `reports/figures/`.

**Visuel :** mosaïque des 4 captures dashboard.

**Notes orales (30 s) :**
> « Le dashboard est organisé comme un poste de contrôle : d'abord la vue d'ensemble, puis le diagnostic, puis la prédiction sur un vol, puis la décision avec les agents. »

---

## Slide 23 — Streamlit : Executive & Analytics

**Kicker :** 21 / Produit

**Titre :** **Comprendre en 5 secondes**

**À afficher :**
- **Executive Overview** : 5 KPI, courbe mensuelle, retards par aéroport, heatmap jour × heure.
- **Flight & Weather Analytics** : 4 onglets — compagnies, heures/jours, météo, situations extrêmes.
- Filtres globaux : aéroport, compagnie, période.
- Lecture immédiate : **où** et **quand** se concentrent les retards.

**Visuel :** `reports/figures/dashboard_executive_overview.jpeg` +
`reports/figures/dashboard_flight_weather_analytics.jpeg`.

**Notes orales (30 s) :**
> « La première page donne les KPI et les tendances. La deuxième permet de diagnostiquer : par compagnie, par heure, par météo, et de repérer les situations extrêmes. »

---

## Slide 24 — Streamlit : Predictive & AI Center

**Kicker :** 22 / Produit

**Titre :** **Du vol précis à la décision assistée**

**À afficher :**
- **Predictive Intelligence** : sélection d'un vol → **jauge de risque**, écart au référentiel, **facteurs SHAP**, importance globale, évaluation du modèle.
- **AI Decision Center** :
  - profils des 2 agents ;
  - **briefing collaboratif** en 2 panneaux ;
  - **chat** avec routage et outils tracés ;
  - **what-if** avec sliders + courbe de sensibilité.
- Rejeu historique : affiche le retard réel **uniquement pour le backtest**.

**Visuel :** `reports/figures/dashboard_predictive_intelligence.jpeg` +
`reports/figures/dashboard_ai_decision_center.jpeg`.

**Notes orales (45 s) :**
> « C'est le cœur de la démo : on choisit un vol, on lit la jauge et les facteurs, puis on passe dans l'AI Decision Center pour lancer le briefing et tester un scénario. Tout est interactif, et chaque chiffre est sourcé. »

---

## Slide 25 — BI & industrialisation

**Kicker :** 23 / Au-delà du modèle

**Titre :** **Un projet reproductible, testé et partageable**

**À afficher :**
- **44 tests automatisés** : intégration, anti-fuite, features, modèle, agents, SQL, what-if, Zoho.
- **Pipeline relançable** : `--from`, `--only`, `--synthetic`.
- **Couche BI Zoho Analytics** : **6 tables agrégées** (jamais le brut), manifeste avec hash/rows/date.
- **Plan B** : démo console `app/demo.py` + captures.
- **Traçabilité** : `reports/` (qualité, EDA, modèle), `model_metrics.json`, modèle `joblib`.

**Visuel :** tableau des 6 tables Zoho + extrait de tests.

**Notes orales (45 s) :**
> « Au-delà du modèle, le projet est industrialisable : 44 tests, un pipeline relançable, et une couche BI qui n'envoie que des agrégats, jamais les 1,3 million de vols bruts. »

---

## Slide 26 — Limites & bonnes pratiques

**Kicker :** 24 / Rigueur

**Titre :** **Ce que le projet ne prétend pas faire**

**À afficher :**
1. **Prévisions historiques recomposées** : pas exactement la prévision émise à T.
2. **Grille météo 9–25 km** : pas un METAR de piste.
3. **Périmètre 2024 / 5 aéroports** : pas de généralisation.
4. **Shapley & what-if** : décrivent le modèle, pas la causalité.
5. **Dérive** : test nov.–déc. (fêtes, hiver), taux de base 26,1 % → 19,5 %.
6. **Causes BTS** : déclaratives, post-vol, EDA uniquement.
7. **Prototype batch** : pas de flux temps réel ni de décision automatisée.

**Visuel :** 7 cartes « limite » ou tableau.

**Notes orales (60 s) :**
> « Un bon projet, c'est aussi savoir dire ce qu'il ne fait pas. La météo est une prévision historique recomposée, pas un METAR de piste. Le périmètre est limité à 2024 et cinq aéroports. Et le what-if ne prouve pas de causalité : il montre la sensibilité du modèle. »

---

## Slide 27 — Conclusion & perspectives

**Kicker :** 25 / Conclusion

**Titre :** **Un chaîne complète, de la donnée brute à la décision explicable**

**À afficher :**
- **Ce qui a été livré** : pipeline, modèle calibré, explications, agents, dashboard, BI, tests.
- **Résultat clé** : **ROC-AUC 0,794 / PR-AUC 0,589 / ECE 0,010**.
- **Valeur** : prioriser la surveillance à T−2 h, avec des raisons et des actions.
- **Perspectives** :
  - météo **temps réel** (METAR/TAF) et statut de vol live ;
  - extension à d'autres aéroports/années ;
  - coûts asymétriques (retard vs action) ;
  - monitoring de dérive + réentraînement ;
  - API et alerting opérationnel.

**Visuel :** schéma « données → modèle → agents → décision » + 3 chiffres clés.

**Notes orales (45 s) :**
> « En résumé, AeroSentinel montre qu'on peut passer d'un dataset public volumineux à un outil d'aide à la décision crédible, à condition d'être rigoureux sur la fuite temporelle, la validation et l'explication. Les perspectives sont claires : temps réel, plus de périmètre, et optimisation économique. »

---

## Slide 28 — Merci / Questions

**Titre :** **Merci de votre attention**

**À afficher :**
- « AeroSentinel AI — From flight data to intelligent decisions. »
- Démo disponible : `streamlit run app/streamlit_app.py`
- Contacts / dépôt / QR code (optionnel)

**Notes orales :**
> « Je vous remercie. Je suis disponible pour vos questions, et je peux lancer une démo en direct si vous le souhaitez. »

---

## Annexes (à garder derrière)

### A1 — Chiffres clés
Tableau complet : volumes, split, métriques, seuils, top features. (Voir `FICHE_MEMO.md`.)

### A2 — Glossaire
Voir `QA_SOUTENANCE.md`.

### A3 — Commandes de reproduction
```bash
pip install -r requirements.txt
python ingestion/ingest_bts.py
python ingestion/ingest_weather_archive.py
python ingestion/ingest_weather_forecast.py
python scripts/run_pipeline.py
streamlit run app/streamlit_app.py
pytest -q tests
```
