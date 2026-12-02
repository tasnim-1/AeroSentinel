# ❓ QA Soutenance — AeroSentinel AI

> **Stratégie** : réponds en 2–4 phrases, donne **un chiffre**, puis reviens à la question métier.
> Si tu ne sais pas : « Je n'ai pas traité ce point ; en revanche, ce que je peux dire, c'est… »

---

## A. Données & périmètre

### 1. Pourquoi seulement 5 aéroports et 2024 ?
> « Pour garder un périmètre maîtrisé et comparable : cinq hubs majeurs, une année complète, douze mois BTS. Cela permet de valider la démarche sans prétendre à une généralisation. Les perspectives incluent l'extension à d'autres aéroports et années. »

### 2. Pourquoi BTS + Open-Meteo ?
> « BTS est la référence publique des vols et des retards aux États-Unis. Open-Meteo fournit une météo horaire gratuite, avec deux API : l'archive (observations) et les prévisions historiques. C'est ce qui permet de respecter l'horizon T−2 h. »

### 3. Quelle est la différence entre météo observée et météo prévue ?
> « L'observée, c'est ce qui s'est réellement produit (réanalyse ERA5). Elle n'est pas disponible avant le vol : je l'utilise seulement pour l'EDA. La prévue, c'est la prévision historique : elle est disponible à T−2 h, donc c'est elle qui alimente le modèle. »

### 4. Comment avez-vous géré les fuseaux horaires ?
> « Chaque vol est converti de l'heure locale de son aéroport vers UTC, avec gestion de l'heure d'été : les heures ambiguës deviennent NaT, les heures inexistantes sont décalées. La jointure météo se fait ensuite exactement sur l'heure UTC de départ. »

### 5. Comment la météo est-elle jointe aux vols ?
> « Jointure exacte sur `(aéroport d'origine, heure UTC du départ programmé)`. Pas d'arrondi, pas d'intervalle : sinon on introduirait un décalage. La couverture obtenue est de 99,95 %. »

### 6. Pourquoi ne garder que 26 colonnes sur 110 ?
> « Le fichier BTS contient beaucoup de champs redondants ou post-vol. Je garde les identifiants, les horaires, la cible, les causes (pour l'EDA) et les informations de rotation. Les colonnes post-vol sont conservées pour l'analyse mais **interdites** comme features. »

### 7. Comment avez-vous traité les valeurs manquantes ?
> « Les valeurs manquantes d'arrivée sont normales pour les vols annulés ou déroutés : ils sont exclus de l'apprentissage. Pour les features, les modèles à arbres gèrent nativement les NaN ; la régression logistique utilise une imputation médiane avec indicateur. Aucun remplissage ne crée d'information future. »

### 8. Pourquoi conserver des retards de plus de 1 000 minutes ?
> « Ce sont des cas réels, pas des erreurs de saisie. Les supprimer biaiserait l'analyse des queues de distribution. Le modèle apprend avec, et la métrique PR-AUC reste robuste. »

### 9. Comment reconstruisez-vous le vol précédent ?
> « Avec un `merge_asof` backward sur `tail_number` et l'aéroport, tolérance 16 h. On récupère le vol qui atterrit avant le départ du vol courant. Ensuite, on ne garde que l'information **connue à T** : atterri, en vol, pas encore parti, annulé ou dérouté. »

### 10. Combien de données au total ?
> « 7 079 061 lignes BTS brutes, 1 367 537 vols dans le périmètre, 1 345 132 vols modelables. Les fichiers traités font environ 93 Mo pour les vols intégrés et 77 Mo pour les features. »

---

## B. Machine Learning

### 11. Pourquoi la cible « retard ≥ 15 min » ?
> « C'est le seuil standard de l'industrie (BTS `ArrDel15`) : il correspond à un retard suffisamment significatif pour impacter les correspondances et les coûts, sans compter les micro-retards. »

### 12. Pourquoi un split temporel plutôt qu'aléatoire ?
> « Parce qu'en production on prédit le futur avec un modèle entraîné sur le passé. Un split aléatoire mettrait des vols de décembre dans l'entraînement et des vols de janvier dans le test : la performance serait artificiellement optimiste. Ici : train janvier–août, validation septembre–octobre, test novembre–décembre. »

### 13. Pourquoi la PR-AUC plutôt que l'accuracy ?
> « Les retards sont minoritaires (environ 20–26 %). Un modèle qui prédit toujours « pas de retard » aurait 80 % d'accuracy mais serait inutile. La PR-AUC évalue la capacité à retrouver les vrais positifs, ce qui correspond au besoin : repérer les vols à risque. »

### 14. Pourquoi LightGBM ?
> « Il obtient la meilleure PR-AUC sur la validation (0,488), avec un temps d'entraînement raisonnable (69 s). XGBoost et HistGB sont très proches ; le choix est fait sur la validation, jamais sur le test. LightGBM gère bien les variables catégorielles et les NaN. »

### 15. Comment évitez-vous l'overfitting ?
> « Plusieurs garde-fous : split temporel, early stopping pour HistGB, hyperparamètres régularisés (learning rate 0,06, 63 feuilles, min_child_samples 40), sous-échantillonnage pour les modèles coûteux, et surtout évaluation sur une période future jamais vue. »

### 16. Pourquoi calibrer les probabilités ?
> « Un modèle à arbres est souvent mal calibré : il peut annoncer 60 % alors que la fréquence réelle est 45 %. La calibration isotonique, ajustée sur la validation, aligne les probabilités sur les fréquences observées. Résultat : ECE 0,010. »

### 17. Qu'est-ce que l'ECE ?
> « Expected Calibration Error : l'écart moyen, pondéré, entre la probabilité prédite et la fréquence observée, par décile. 0,010 signifie 1 point de pourcentage d'écart moyen : les probabilités sont fiables. »

### 18. 0,79 de ROC-AUC, est-ce bon ?
> « Pour un phénomène aussi bruité que le retard aérien, oui : c'est nettement au-dessus du hasard (0,5) et de la baseline historique de route (0,583). La PR-AUC de 0,589 contre 0,195 pour une prédiction constante montre l'apport réel. »

### 19. Comment gérez-vous le déséquilibre de classes ?
> « Principalement par le choix de la métrique (PR-AUC), le seuil de décision ajusté sur la validation (0,239, qui maximise le F1) et la calibration. Je n'ai pas fait de sur-échantillonnage agressif, pour ne pas déformer les probabilités. »

### 20. Pourquoi le seuil 0,239 et pas 0,5 ?
> « Le seuil 0,5 est arbitraire. Ici, le seuil maximise le F1 sur la validation, ce qui donne un bon compromis précision/rappel : 0,493 de précision et 0,590 de rappel. En production, on pourrait le déplacer selon le coût relatif d'un faux positif et d'un faux négatif. »

### 21. Quelles sont les variables les plus importantes ?
> « La **marge après le vol entrant** domine largement, puis l'heure de départ, le temps d'escale, la part de départs en retard à l'origine sur 3 h, le taux de retard récent de la compagnie et la météo prévue (point de rosée, pluie sur 3 h, température). »

### 22. Pourquoi la marge après le vol entrant domine-t-elle ?
> « Parce que la rotation est le mécanisme central : si l'avion entrant arrive en retard et que l'escale est courte, le retard se propage. C'est cohérent avec les causes déclarées, où `late_aircraft` représente 39,8 % des minutes. Attention : c'est une association apprise, pas une preuve causale. »

### 23. Différence entre importance par permutation et SHAP ?
> « L'importance par permutation mesure la perte de performance quand on mélange une variable : c'est global. SHAP explique une prédiction individuelle en répartissant l'écart à la référence entre les variables. Les deux convergent ici sur la rotation. »

### 24. Comment garantissez-vous l'absence de fuite ?
> « Trois niveaux : (1) une liste de colonnes interdites dans `config.py`, (2) `assert_no_leakage()` appelé avant l'entraînement, (3) des tests qui vérifient que modifier le futur ne change pas les features passées. Les préfixes `arr_`, `post_`, `actual_`, `obs_`, `taxi_` sont bannis. »

### 25. Le modèle est-il causal ?
> « Non, et je ne le prétends pas. Il est prédictif : il apprend des associations. Les contributions Shapley et le what-if décrivent le comportement du modèle, pas des relations causales. »

### 26. Que se passe-t-il si la prévision météo est fausse ?
> « La performance baisse, car la météo est une des familles de features. C'est une limite assumée : les prévisions historiques sont des meilleures estimations recomposées, pas les prévisions exactes émises à T. En production, il faudrait brancher un vrai flux TAF/METAR et monitorer la dérive. »

### 27. Le modèle est-il stable selon les aéroports ?
> « Oui, avec des variations : ROC-AUC de 0,774 à 0,821 selon l'aéroport, PR-AUC de 0,530 à 0,641. DEN et DFW sont plus faciles car les retards y sont plus marqués ; ATL et ORD sont plus diffus. »

### 28. Pourquoi ne pas laisser un LLM prédire directement ?
> « Un LLM n'est pas un modèle statistique fiable pour une probabilité calibrée : il peut inventer. Ici, le LLM est optionnel et sert seulement à **formuler** les réponses ; les chiffres viennent toujours d'outils Python (modèle, données). Le mode par défaut est déterministe. »

### 29. Comment fonctionne le what-if ?
> « On modifie une ou plusieurs entrées de façon cohérente (rafales → rafales max 3 h et plafonnement du vent ; pluie → cumul 3 h et flag pluie ; heure → indicateur de pointe et taux historique), puis on recalcule la probabilité. Les autres variables restent figées. C'est une simulation du modèle. »

### 30. Le système est-il déployable en production ?
> « C'est un prototype complet et reproductible, pas un système temps réel. Il manque un flux météo live, un monitoring de dérive, une API authentifiée et une gestion des coûts. La chaîne est néanmoins prête à être industrialisée. »

---

## C. Agents

### 31. Les agents peuvent-ils inventer des chiffres ?
> « Non, par construction. Chaque réponse est produite à partir d'appels d'outils, et l'interface affiche les outils appelés avec leur source. En mode LLM, un prompt de garde-fou impose la même règle, et un échec d'API bascule automatiquement en mode règles. »

### 32. Mode règles vs mode LLM ?
> « Le mode règles est déterministe, sans clé API, reproductible : c'est le mode par défaut. Le mode LLM (Anthropic, tool use) apporte de la souplesse de formulation, avec les mêmes outils et des garde-fous. En cas d'erreur, repli automatique. »

### 33. Le SQL de l'agent est-il sécurisé ?
> « Oui : une seule requête `SELECT`/`WITH`, mots-clés d'écriture interdits, DuckDB en mémoire avec accès externe désactivé, et limite de 200 lignes. Un test vérifie qu'une requête dangereuse est bloquée. »

### 34. Comment l'orchestrateur choisit-il l'agent ?
> « Par routage : si la question contient un identifiant de vol, une intention prédictive (risque, pourquoi, what-if) ou un triplet aéroport/date/heure, il route vers l'Advisor ; sinon vers l'Analyst. Le briefing enchaîne explicitement les deux. »

### 35. Que se passe-t-il si un outil échoue ?
> « L'erreur est capturée et renvoyée à l'agent, qui doit la dire explicitement. Il ne doit jamais inventer une valeur de remplacement. C'est testé : un vol inconnu produit un message d'erreur, pas une prédiction. »

---

## D. Produit & ingénierie

### 36. Pourquoi Streamlit ?
> « Pour la vitesse de prototypage : un dashboard Python interactif, sans front-end séparé. C'est adapté à une soutenance et à un usage analytique. Pour une production multi-utilisateurs, on passerait plutôt par une API + front dédié. »

### 37. Pourquoi Zoho Analytics ?
> « Pour la couche BI et le partage vers des décideurs qui ne lancent pas Python. On n'envoie que **6 tables agrégées**, jamais le brut, avec un manifeste de traçabilité (hash, lignes, date). Streamlit reste la couche décision/agents. »

### 38. Les tests, c'est quoi exactement ?
> « 44 tests : intégration et fuseaux horaires, anti-fuite, features historiques/ops/rotation, split temporel, modèle, Shapley, what-if, agents, sécurité SQL, Zoho. Ils tournent sur des données synthétiques, sans réseau. »

### 39. Le projet est-il reproductible ?
> « Oui : pipeline en étapes (`--from`, `--only`), dépendances figées dans `requirements.txt`, rapports et métriques générés, modèle sérialisé, données synthétiques pour tester hors ligne. »

### 40. Quelles seraient les prochaines étapes ?
> « Météo temps réel (METAR/TAF), statut de vol live, extension du périmètre, coûts asymétriques pour le seuil, monitoring de dérive, API et alerting. Et une analyse causale/uplift pour passer de la corrélation à l'action. »

---

## E. Questions pièges (et comment les retourner)

### « Votre modèle n'est pas très précis, non ? »
> « Il ne prédit pas un retard certain, il estime une probabilité. Sur un phénomène bruité, 0,79 de ROC-AUC et une calibration à 0,01 sont de bons résultats. Et surtout, la valeur vient de l'explication et de la décision, pas seulement du chiffre. »

### « Pourquoi ne pas avoir utilisé un réseau de neurones ? »
> « Le volume et la structure tabulaire ne le justifiaient pas : les gradient boosting sont l'état de l'art sur ce type de données, plus rapides et plus interprétables. Un réseau profond aurait ajouté de la complexité sans gain démontré. »

### « Vos données météo ne sont pas les vraies prévisions de l'époque ? »
> « Exact, et je le dis explicitement : l'API Historical Forecast fournit des prévisions recomposées. C'est une limite assumée. Pour une vraie production, il faudrait archiver les TAF/METAR émis en temps réel. »

### « Comment savez-vous que le modèle ne triche pas ? »
> « Par le garde-fou anti-fuite, les tests qui modifient le futur, et le split temporel. Si le modèle utilisait le retard réel, le ROC-AUC serait proche de 1 : ce n'est pas le cas, ce qui est rassurant. »

### « Quel est le ROI ? »
> « Je ne l'ai pas chiffré précisément, mais le levier est clair : mieux cibler la surveillance et les actions préventives. Avec des coûts asymétriques, on pourrait optimiser le seuil pour minimiser le coût total (retard évité vs action engagée). »

---

## F. Les 12 chiffres à ne jamais oublier

| Élément | Valeur |
|---|---|
| Vols dans le périmètre | **1 367 537** |
| Vols modelables | **1 345 132** |
| Taux de retard global | **23,1 %** |
| Retard moyen / P90 | **9,0 min / 49 min** |
| Train / Val / Test | **887 774 / 234 976 / 222 382** |
| ROC-AUC test | **0,794** |
| PR-AUC test | **0,589** (baseline 0,195) |
| ECE | **0,010** |
| Seuil | **0,239** |
| Taux de base train / test | **26,1 % / 19,5 %** |
| Facteur n°1 | **marge après vol entrant** |
| Tests | **41** |

---

## G. Glossaire express

| Terme | Définition simple |
|---|---|
| **Cible / target** | Ce que l'on cherche à prédire : ici, retard ≥ 15 min. |
| **Feature** | Variable d'entrée du modèle. |
| **Fuite de données** | Utiliser une information non disponible au moment de la prédiction. |
| **Split temporel** | Découper train/validation/test dans le temps, pas au hasard. |
| **ROC-AUC** | Capacité à classer un vol en retard au-dessus d'un vol à l'heure (0,5 = hasard). |
| **PR-AUC** | Compromis précision/rappel, adapté aux classes minoritaires. |
| **Brier score** | Erreur quadratique moyenne des probabilités (plus bas = mieux). |
| **ECE** | Écart moyen entre probabilité annoncée et fréquence observée. |
| **Calibration** | Rendre les probabilités honnêtes (40 % annoncé ≈ 40 % observé). |
| **Seuil** | Probabilité à partir de laquelle on classe « à risque ». |
| **Shapley** | Répartition additive de la prédiction entre les variables. |
| **What-if** | Simulation : modifier une entrée et recalculer la prédiction. |
| **Baseline** | Modèle de référence naïf (taux moyen, historique de route). |
| **Overfitting** | Apprendre par cœur le passé, mal généraliser. |
| **Dérive (drift)** | Changement de distribution entre entraînement et production. |
| **Parquet** | Format de stockage colonne, compressé et rapide. |
| **DuckDB** | Base SQL analytique embarquée. |
| **Orchestrateur** | Composant qui route la question vers le bon agent. |
| **Tool use** | Capacité d'un LLM à appeler des fonctions externes. |
| **Garde-fou** | Règle qui empêche une action interdite (fuite, SQL dangereux, invention). |
