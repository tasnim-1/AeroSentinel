# 🎙️ Script oral — AeroSentinel AI

> **Conseil** : ne lis pas mot à mot. Apprends la structure et les 10 chiffres. Les phrases ci-dessous sont là pour te donner un rythme et des formulations sûres.

---

# Version longue — 12 à 15 minutes

## 0. Ouverture (30 s) — Slide 1

> « Bonjour à toutes et à tous. Je vais vous présenter **AeroSentinel AI**, un projet de Data & Intelligence Artificielle appliqué au transport aérien.
>
> La question centrale est simple : **deux heures avant le départ d'un vol, quel est son risque d'arriver en retard de 15 minutes ou plus, pourquoi, et quelle décision peut-on prendre ?**
>
> Pour y répondre, j'ai construit une chaîne complète : des données publiques réelles, un modèle de machine learning calibré, des explications, deux agents intelligents et un dashboard interactif. »

---

## 1. Le problème (1 min) — Slide 3

> « Pourquoi ce sujet ? Sur les cinq plus grands hubs américains en 2024, **23 % des vols** arrivent avec au moins 15 minutes de retard. Le retard moyen est de **9 minutes**, et 10 % des vols dépassent **49 minutes**.
>
> Un retard, ce n'est pas qu'un chiffre : c'est un coût pour la compagnie, des correspondances ratées, des passagers mécontents, et parfois une réaction en chaîne sur les vols suivants.
>
> Le problème, c'est que les outils classiques sont **descriptifs** : ils constatent le retard une fois qu'il a eu lieu. Le besoin opérationnel, c'est d'**anticiper** : quels vols surveiller en priorité, deux heures avant le départ ? »

---

## 2. L'idée (1 min) — Slide 4

> « L'idée d'AeroSentinel, c'est de ne pas s'arrêter à une probabilité. Un modèle qui dit "62 % de risque" sans expliquer ni proposer d'action n'aide personne.
>
> La plateforme repose donc sur **trois piliers** :
> - **Prédire** : une probabilité calibrée de retard à l'arrivée ;
> - **Expliquer** : les facteurs qui poussent le risque à la hausse ou à la baisse ;
> - **Décider** : un niveau de risque, des pistes de surveillance et des simulations what-if.
>
> Le périmètre est volontairement clair : **l'année 2024**, **cinq aéroports** — Atlanta, Chicago O'Hare, Dallas, Denver et New York JFK — et **deux familles de données** : les vols BTS et la météo Open-Meteo. »

---

## 3. Les données (2 min) — Slides 5 à 8

> « Les données viennent de trois sources. **BTS On-Time** fournit douze fichiers mensuels, **7 millions de lignes** et 110 colonnes ; j'en garde 26. **Open-Meteo Archive** fournit la météo observée, et **Open-Meteo Historical Forecast** la météo prévue.
>
> Cette distinction est cruciale. La météo observée n'est pas disponible deux heures avant le vol : si je l'utilisais, le modèle tricherait. Je l'utilise donc uniquement pour l'analyse rétrospective. Le modèle, lui, utilise la **prévision**.
>
> J'ai ensuite audité la qualité : douze mois sur douze, zéro doublon, zéro trou horaire, zéro valeur hors bornes physiques en météo, zéro échec de conversion UTC. Les cas extrêmes sont conservés : un retard de 2 400 minutes existe réellement.
>
> La partie la plus technique est l'**intégration**. Les vols sont en heure locale, la météo en UTC. J'ai converti chaque vol selon le fuseau de son aéroport, en gérant les changements d'heure. Puis j'ai joint la météo **exactement** sur l'heure UTC de départ. Enfin, j'ai reconstruit la **rotation de l'avion** : le vol précédent du même appareil, pour savoir s'il arrive déjà en retard.
>
> Résultat : **1 367 537 vols**, **1 363 255 vols entrants** reconstitués, et **1 345 132 vols** utilisables pour le modèle, stockés en Parquet avec un catalogue DuckDB. »

---

## 4. L'analyse exploratoire (1 min 30) — Slides 9 à 11

> « Avant de modéliser, j'ai cherché à comprendre. Les retards sont très structurés : **DFW** est le plus touché avec **27 %**, **ATL** le moins avec **20 %**. Frontier est à **30 %**, Republic à **14 %**. Le créneau de **20 heures** est le plus à risque, avec **33 %** de retards.
>
> La météo a un effet net : on passe de **21 %** de retards sans pluie à **48 %** au-delà de 3 millimètres. Mais les corrélations restent modestes — la pluie prévue sur trois heures a un coefficient de Spearman de **0,14**. La météo explique une partie, pas tout.
>
> Et surtout, il y a ce graphique que je veux souligner : les causes déclarées. **75 % des minutes de retard** viennent de l'exploitation — l'avion entrant en retard et la compagnie — contre **6 %** pour la météo. Mais attention : ces causes sont déclarées **après** le vol. Je ne les utilise donc **jamais** comme variables prédictives. Elles éclairent le résultat, elles ne le produisent pas. »

---

## 5. Les features et l'anti-fuite (2 min) — Slides 12 et 13

> « Le cœur de la rigueur, c'est le **feature engineering**. J'ai construit **46 variables**, toutes disponibles à **T moins deux heures** : l'horaire, la compagnie, la distance, la météo prévue, l'historique de retards, l'état de l'aéroport et la rotation de l'avion.
>
> Pour l'historique, je calcule les taux de retard sur des jours **strictement antérieurs** : jamais le jour du vol. Pour l'aéroport, je regarde les vols déjà partis dans les trois heures qui précèdent T. Pour la rotation, je reconstruis ce que l'on sait de l'avion entrant **à l'instant T** : déjà atterri, en vol, pas encore parti.
>
> Et j'ai ajouté un **garde-fou anti-fuite**. Les colonnes comme le retard réel, les causes déclarées, le temps de roulage ou les observations météo sont **interdites**. Une fonction vérifie chaque liste de features avant l'entraînement, et des tests automatisés vérifient que si je modifie le futur, les variables passées ne changent pas.
>
> C'est ce qui distingue un modèle **déployable** d'un modèle qui triche. »

---

## 6. Le modèle (2 min) — Slides 14 et 15

> « Le protocole est volontairement honnête. La cible est le retard à l'arrivée supérieur ou égal à 15 minutes. Le découpage est **temporel**, jamais aléatoire : j'entraîne de janvier au **31 août**, soit **887 774 vols** ; je valide en septembre-octobre, **234 976 vols** ; je teste en novembre-décembre, **222 382 vols**.
>
> Pourquoi ? Parce qu'en production, on prédit le futur avec un modèle entraîné sur le passé. Un split aléatoire mélangerait les deux et donnerait une performance artificielle.
>
> J'ai comparé **cinq modèles** : régression logistique, Random Forest, HistGradientBoosting, XGBoost et LightGBM. Le choix se fait sur la **validation**, jamais sur le test. **LightGBM** est retenu, puis calibré par régression isotonique.
>
> Sur le test, il atteint **0,794 de ROC-AUC** et **0,589 de PR-AUC**. Pour situer : une baseline qui prédit toujours le taux moyen obtient **0,195** de PR-AUC. Le modèle fait donc presque **trois fois mieux** qu'une règle naïve.
>
> La calibration est excellente : l'**ECE est de 0,010**. Concrètement, quand le modèle annonce 40 % de risque, cela se produit dans environ 40 % des cas. C'est ce qui rend la probabilité utilisable pour décider. »

---

## 7. L'explicabilité (1 min 30) — Slides 16 et 17

> « Un opérateur ne peut pas agir sur un chiffre global. J'explique donc **chaque vol** avec des **valeurs de Shapley**, estimées par échantillonnage de permutations. L'avantage : c'est modèle-agnostique, et additif. La somme des contributions retombe exactement sur la probabilité.
>
> Les facteurs dominants sont : la **marge après le vol entrant**, l'**heure de départ**, la **part de départs en retard à l'origine trois heures avant T**, le **taux de retard récent de la compagnie** et le **temps d'escale**.
>
> C'est cohérent avec l'analyse des causes : l'exploitation domine. Mais je le répète : ce sont des **associations apprises**, pas des causes certaines.
>
> J'ajoute un **what-if** : on modifie les rafales, la pluie, la visibilité ou l'heure, et le modèle recalcule le risque. C'est une **simulation du modèle**, ni une prévision météo, ni une preuve de causalité. Cela sert à tester la sensibilité d'un vol avant de décider. »

---

## 8. Les agents (1 min 30) — Slides 19 à 21

> « Pour rendre tout cela utilisable, j'ai construit **deux agents** et un orchestrateur.
>
> L'**Agent 1, Flight & Weather Analyst**, répond aux questions descriptives : classements, comparaisons, effet de la météo, SQL en lecture seule. Il dispose de dix outils.
>
> L'**Agent 2, ML Risk & Decision Advisor**, prend un vol précis : il le retrouve, calcule le risque, l'explique, propose des actions de surveillance et simule un scénario. Il dispose de six outils.
>
> Le point important : **les agents n'inventent aucun chiffre**. Chaque nombre vient d'un appel d'outil, et l'interface affiche les outils appelés avec leur source. Le mode par défaut est **déterministe**, sans LLM, donc reproductible. Un LLM peut être activé pour la formulation, avec des garde-fous et un repli automatique.
>
> Et les deux agents **collaborent** : dans le briefing, l'analyste donne le contexte de l'aéroport, puis le conseiller donne le risque et la décision. »

---

## 9. Le dashboard (1 min 30) — Slides 22 à 24

> « Le tout est exposé dans **Streamlit**, avec un thème sombre de tour de contrôle et quatre espaces.
>
> **Executive Overview** : cinq KPI, l'évolution mensuelle, les retards par aéroport et une heatmap jour par heure.
>
> **Flight & Weather Analytics** : quatre onglets pour diagnostiquer par compagnie, par heure, par météo, et repérer les situations extrêmes.
>
> **Predictive Intelligence** : on choisit un vol, et on lit la jauge de risque, l'écart au taux de référence, les facteurs SHAP et l'évaluation du modèle.
>
> **AI Decision Center** : les deux agents, le briefing collaboratif, le chat avec routage automatique et l'onglet what-if avec les sliders et la courbe de sensibilité.
>
> Tout est interactif, filtré par aéroport, compagnie et période. »

---

## 10. Limites et conclusion (2 min) — Slides 26 et 27

> « Pour finir, je veux être transparent sur les limites.
>
> Les prévisions météo historiques sont des **meilleures estimations recomposées**, pas exactement la prévision émise deux heures avant le vol. La grille météo fait 9 à 25 kilomètres : ce n'est pas un METAR de piste. Le périmètre est limité à **2024 et cinq aéroports**. Les contributions Shapley et le what-if décrivent le **modèle**, pas la causalité. Et la période de test, novembre-décembre, inclut les fêtes et l'hiver : le taux de base passe de **26,1 % à l'entraînement** à **19,5 % sur le test**, ce qui peut créer une dérive.
>
> Ce que le projet démontre, c'est qu'on peut partir de données publiques volumineuses et construire une **chaîne complète et crédible** : ingestion, qualité, features sans fuite, modèle calibré, explications, agents et dashboard.
>
> Les perspectives sont claires : météo **temps réel**, extension du périmètre, prise en compte des **coûts asymétriques**, monitoring de dérive, et API pour l'alerting opérationnel.
>
> Je vous remercie. Je suis disponible pour vos questions, et je peux lancer une démonstration en direct. »

---

# Version courte — 3 minutes (pitch)

> « AeroSentinel AI répond à une question opérationnelle : **deux heures avant le départ, quel est le risque de retard à l'arrivée, pourquoi, et que faire ?**
>
> J'utilise les vols BTS 2024 — **1,37 million de vols** sur cinq hubs — et deux météos Open-Meteo : l'observée pour comprendre, la prévue pour prédire. Le pipeline va de l'ingestion au dashboard : qualité, intégration UTC, features, modèle, explications, agents.
>
> La difficulté principale, c'est la **fuite temporelle**. Le modèle n'a le droit d'utiliser que ce qui est connu à **T−2 h** : pas le retard réel, pas les causes déclarées. Un garde-fou et des tests l'interdisent. Le découpage est **temporel** : train janvier-août, validation septembre-octobre, test novembre-décembre.
>
> Le modèle retenu est **LightGBM**, calibré. Sur le test : **ROC-AUC 0,794**, **PR-AUC 0,589** contre 0,195 pour une baseline naïve, et une **ECE de 0,010** — donc des probabilités fiables.
>
> Chaque vol est expliqué par des **valeurs de Shapley** : le facteur n°1 est la **marge après le vol entrant**. Le what-if permet de tester « et si les rafales atteignaient 70 km/h ? ».
>
> Enfin, **deux agents** rendent le tout utilisable : un analyste qui interroge les données, un conseiller qui interroge le modèle. Chaque chiffre vient d'un outil tracé : aucune invention.
>
> Le dashboard Streamlit expose quatre espaces : pilotage, diagnostic, prédiction et décision.
>
> Les limites sont assumées : prévisions historiques recomposées, grille météo large, périmètre 2024 / cinq aéroports, et what-if non causal. Le projet est un **prototype d'aide à la décision**, pas un système de décision automatique. Merci. »

---

# Phrases de secours (si tu bloques)

- « Je reviens à la question centrale : quel risque, pourquoi, que faire ? »
- « Le chiffre important ici, c'est… »
- « Ce point est détaillé dans le rapport, je peux y revenir après. »
- « Je préfère être transparent : cette limite est assumée. »
- « Je peux montrer cela en direct dans le dashboard. »

---

# Transitions prêtes à l'emploi

| Après | Phrase |
|---|---|
| Problème | « D'où l'idée d'AeroSentinel. » |
| Idée | « Voyons les données qui rendent cela possible. » |
| Données | « Une fois les données propres, il faut construire des variables sans fuite. » |
| Features | « Voyons maintenant le modèle et sa validation. » |
| Modèle | « Un bon chiffre ne suffit pas : il faut l'expliquer. » |
| Explicabilité | « Et pour décider, il faut pouvoir simuler. » |
| What-if | « Tout cela est mis entre les mains de deux agents. » |
| Agents | « Et exposé dans un dashboard. » |
| Dashboard | « Je termine par les limites et les perspectives. » |
