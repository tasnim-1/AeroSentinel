# AeroSentinel AI — guide de démo visuelle

Objectif : en 3 minutes, montrer un produit Data & AI complet — données réelles 2024,
prédiction calibrée, explications SHAP et deux agents qui collaborent.

## 1. Lancer l'application

```bash
# depuis la racine du projet
python -m streamlit run app/streamlit_app.py --server.port 8510
```

Ouvrir `http://localhost:8510`. Le thème sombre « tour de contrôle » est appliqué
automatiquement (`.streamlit/config.toml` + `app/ui.py`).

Si un bandeau **DONNÉES SYNTHÉTIQUES** apparaît, le dépôt utilise le jeu de test :
le présenter explicitement comme une démonstration technique, pas comme un résultat réel.

## 2. Captures prêtes à l'emploi

![Executive Overview](../reports/figures/dashboard_executive_overview.jpeg)

![Flight & Weather Analytics](../reports/figures/dashboard_flight_weather_analytics.jpeg)

![Predictive Intelligence](../reports/figures/dashboard_predictive_intelligence.jpeg)

![AI Decision Center — deux agents](../reports/figures/dashboard_ai_decision_center.jpeg)

## 3. Déroulé recommandé

1. **Executive Overview** — lire les 5 cartes KPI : volume, taux de retard ≥ 15 min,
   retard moyen, annulations, déroutements. Expliquer que le retard est mesuré à l'arrivée.
2. **Flight & Weather Analytics** — montrer les retards par compagnie, puis l'effet des
   précipitations et des rafales. Dire explicitement : « association descriptive, pas causalité ».
3. **Predictive Intelligence** — choisir un vol, lire la jauge, l'écart au taux de référence,
   puis les facteurs SHAP (rouge = augmente le risque, vert = le diminue).
4. **AI Decision Center** — montrer les deux cartes d'agents, cliquer sur
   **▶ Lancer le briefing** : l'Agent 1 donne le contexte de l'aéroport, l'Agent 2 calcule
   le risque, explique et recommande. Ensuite poser dans le chat :
   - « Compare JFK et ATL »
   - « Quelle est la situation pendant les périodes de fortes précipitations ? »
   - « JFK, Delta, 15 juillet 2024 à 16h30 : et si les rafales atteignaient 70 km/h ? »
5. **Onglet What-if** — faire varier les rafales et montrer la courbe de sensibilité.

## 4. Ce qu'il faut dire pour être rigoureux

- La prédiction est faite **2 h avant le départ** avec la météo **prévue** disponible à cet
  instant (`weather_forecast`), pas avec les observations finales (`weather_archive`).
- Les colonnes connues seulement après le vol (causes déclarées, retard réel, etc.) sont
  interdites comme variables prédictives ; un garde-fou est testé automatiquement.
- Les données sont divisées **dans le temps** : entraînement jusqu'en août, validation
  septembre–octobre, test novembre–décembre. Aucun mélange aléatoire.
- Les probabilités sont **calibrées** ; les facteurs SHAP sont des associations apprises,
  pas des causes certaines.
- Le what-if est une **simulation du modèle**, ni une prévision météo, ni une preuve de causalité.
- Les agents n'inventent aucun chiffre : chaque réponse affiche les outils appelés.

## 5. Vérification rapide avant le dépôt

```bash
python -m pytest -q tests        # 44 tests
python app/demo.py               # démo console + figure SHAP (plan B si Streamlit bloque)
```

Rapports utiles : `reports/model_report.md`, `reports/eda_report.md`,
`reports/quality_report.md`, `reports/figures/model_evaluation.png`.
