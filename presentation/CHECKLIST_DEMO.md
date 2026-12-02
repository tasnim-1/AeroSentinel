# ✅ Checklist démo — AeroSentinel AI

## 1. Avant la soutenance (J-1)

Depuis la racine du projet :

```powershell
# Se placer dans le projet
cd "C:\Users\PC\Desktop\projetfed\aerosentinel-ai"

# (si besoin) activer l'environnement
.\.venv\Scripts\Activate.ps1

# Vérifier les tests
python -m pytest -q tests

# Vérifier que le modèle et les données sont là
Test-Path data\processed\features_dataset.parquet
Test-Path models\aerosentinel_model.joblib

# Lancer le dashboard une première fois
python -m streamlit run app\streamlit_app.py --server.port 8510
```

- [ ] Ouvrir `http://localhost:8510` et vérifier les 4 espaces.
- [ ] Vérifier qu'aucun bandeau **DONNÉES SYNTHÉTIQUES** n'apparaît.
- [ ] Sélectionner un vol « Élevé » et un vol « Faible » (note les noms).
- [ ] Tester « Compare JFK et ATL ».
- [ ] Tester le what-if rafales 70 km/h.
- [ ] Lancer `python app\demo.py` (plan B).
- [ ] Avoir les 4 captures ouvertes dans un dossier.

---

## 2. Déroulé de démo (3 minutes)

| Temps | Action | Ce que tu dis |
|---|---|---|
| 0:00 | **Executive Overview** | « 1,37 M de vols, 23 % de retards, DFW le plus touché. » |
| 0:30 | **Flight & Weather Analytics** | « La pluie fait passer de 21 % à 48 % ; attention, association. » |
| 1:00 | **Predictive Intelligence** | « Je choisis ce vol : jauge, écart au référentiel, facteurs SHAP. » |
| 1:45 | **AI Decision Center → briefing** | « L'agent 1 donne le contexte, l'agent 2 le risque et l'action. » |
| 2:20 | **Chat** : « Compare JFK et ATL » | « Routage automatique, outils tracés. » |
| 2:40 | **What-if** rafales 70 km/h | « Simulation du modèle, pas une prévision météo. » |

---

## 3. Ce qu'il faut montrer absolument

1. **La jauge** + le **niveau** (Faible/Modéré/Élevé).
2. **Les facteurs SHAP** rouge/vert.
3. **Le briefing en deux panneaux** (coopération des agents).
4. **Les pastilles d'outils** sous la réponse (preuve de traçabilité).
5. **Le what-if** avec la courbe de sensibilité.

---

## 4. Pannes probables & solutions

### Streamlit ne démarre pas
```powershell
python -m pip install -r requirements.txt
python -m streamlit run app\streamlit_app.py --server.port 8510
```

### « Aucune donnée intégrée »
```powershell
python scripts\run_pipeline.py            # données réelles déjà présentes
# ou, sans réseau :
python scripts\run_pipeline.py --root C:\tmp\aero_demo --synthetic
```

### « Modèle absent »
```powershell
python scripts\run_pipeline.py --from train
```

### Le bandeau « DONNÉES SYNTHÉTIQUES » apparaît
> Tu es sur le jeu de test. Ne présente pas les chiffres comme réels : dis-le explicitement, ou repasse sur les données réelles.

### Le chat ne répond pas
> Vérifie que le modèle et les features sont chargés. En dernier recours, utilise `app\demo.py` ou les captures.

### Le what-if plante
> Vérifie que le vol sélectionné est une ligne `is_modeling_row`. Sinon, choisis un autre vol.

### Problème de réseau / API
> Le mode par défaut est **sans LLM** : aucune connexion nécessaire. Zoho est en dry-run par défaut.

---

## 5. Plan B (si tout plante)

```powershell
python app\demo.py
```

Puis montre :
- `reports/figures/dashboard_executive_overview.jpeg`
- `reports/figures/dashboard_flight_weather_analytics.jpeg`
- `reports/figures/dashboard_predictive_intelligence.jpeg`
- `reports/figures/dashboard_ai_decision_center.jpeg`
- `reports/figures/model_evaluation.png`
- `reports/figures/explain_global.png`
- `reports/figures/demo_explanation.png`

---

## 6. Dernière minute

- [ ] Mode avion / notifications coupées.
- [ ] Police lisible, zoom du navigateur à 100 %.
- [ ] Terminal déjà ouvert dans le bon dossier.
- [ ] Fiche mémo imprimée ou sur téléphone.
- [ ] Bouteille d'eau.
- [ ] Sourire : tu connais ton projet mieux que personne.
