# 🎤 Guide de présentation — AeroSentinel AI

Ce dossier contient **tout le matériel** pour ta soutenance :

| Fichier | À quoi il sert |
|---|---|
| `DOSSIER_COMPLET.md` | **Tout le projet expliqué** de bout en bout (données, pipeline, modèle, agents, limites, code) |
| `SLIDES.md` | Le contenu **slide par slide** (texte à mettre, visuel à insérer, notes orales) |
| `SCRIPT_ORAL.md` | Le **script complet** à réciter (version 12 min + version 3 min + transitions) |
| `QA_SOUTENANCE.md` | **40 questions** du jury + questions pièges, chiffres clés, glossaire |
| `FICHE_MEMO.md` | **1 page A4** à garder sous les yeux pendant la présentation |
| `CHECKLIST_DEMO.md` | Commandes, vérifications et plan B pour la démo live |
| `AeroSentinel_AI_Soutenance.pptx` | Le **PowerPoint prêt à présenter** (26 slides, notes orateur incluses) |
| `AeroSentinel_AI_Soutenance.pdf` | La **même présentation en PDF** (secours, impression, partage) |
| `preview/` | Les **26 slides en images PNG** (secours si PowerPoint bugue) |
| `generate_pptx.py` | Script qui régénère le PowerPoint (puis export PDF/images depuis PowerPoint) |
| `export_preview.ps1` | Exporte le `.pptx` en PDF + 26 images PNG dans `preview/` |

---

## 1. Choisis ton format

### Format recommandé : 12–15 minutes
Le PowerPoint contient **26 slides**, avec les **notes orateur** déjà remplies (mode Présentateur).
`SLIDES.md` est la version détaillée : il ajoute les slides optionnelles et les variantes.

Ordre du PowerPoint :
1. Titre
2. Sommaire
3. Le problème
4. L'idée (3 piliers)
5. Les sources de données
6. L'architecture en 9 étapes
7. Qualité + intégration
8. EDA — aéroports & compagnies
9. EDA — temps (heures, jours, saisons)
10. EDA — météo
11. EDA — causes déclarées
12. Features (46 variables)
13. Garde-fou anti-fuite
14. Protocole ML (split temporel)
15. Résultats
16. Calibration & sous-groupes
17. Explicabilité (Shapley)
18. What-if
19. Les agents (vue d'ensemble)
20. Les outils de chaque agent
21. Streamlit — les 4 espaces
22. Streamlit — predictive & AI center
23. BI & industrialisation
24. Limites
25. Conclusion
26. Merci / questions

### Format court : 5 minutes
Slides : **1 → 3 → 5 → 6 → 13 → 15 → 19 → 21 → 24 → 25**.
Une phrase par slide, puis la démo.

### Format démo : 3 minutes
Pas de slides. Ouvre Streamlit et suis `docs/DEMO.md` :
KPI → Predictive Intelligence → AI Decision Center → briefing → « Compare JFK et ATL » → what-if rafales.

---

## 2. Règle d'or : une idée par slide

- **Titre = message** (pas « Résultats » mais « Le modèle double presque la précision d'une règle naïve »).
- **3 à 5 puces maximum** par slide.
- **1 visuel** par slide (capture, graphique, schéma).
- Les détails vont dans les **notes orales**, pas sur la slide.

---

## 3. Ce que tu dois absolument dire (les 6 messages)

1. **Le problème est opérationnel** : à T−2 h, décider quels vols surveiller.
2. **La donnée est réelle et volumineuse** : 1,37 M de vols, 5 hubs, 2024.
3. **La rigueur anti-fuite** : uniquement ce qui est connu à T−2 h ; validation temporelle.
4. **La performance est honnête** : ROC-AUC 0,794, PR-AUC 0,589 vs 0,195 naïf, ECE 0,010.
5. **L'IA est explicable et actionnable** : SHAP + recommandations + what-if.
6. **Les agents ne hallucinent pas** : chaque chiffre vient d'un outil, tracé dans l'interface.

---

## 4. Les 10 chiffres à connaître par cœur

| Chiffre | Valeur |
|---|---|
| Vols analysés | **1 367 537** (dont 1 345 132 modelables) |
| Taux de retard global | **23,1 %** |
| Retard moyen | **9,0 min** |
| Split train / val / test | **887 774 / 234 976 / 222 382** |
| ROC-AUC test | **0,794** |
| PR-AUC test | **0,589** (baseline 0,195) |
| ECE (calibration) | **0,010** |
| Seuil de décision | **0,239** |
| Facteur n°1 | **marge après vol entrant** |
| Taux de base test | **19,5 %** |

---

## 5. Préparation de la salle (J-1)

- [ ] Ouvrir `AeroSentinel_AI_Soutenance.pptx` et vérifier le mode Présentateur (notes visibles).
- [ ] Copier `AeroSentinel_AI_Soutenance.pdf` sur une clé USB (secours si PowerPoint refuse le fichier).
- [ ] Tester `streamlit run app/streamlit_app.py` **hors ligne**.
- [ ] Vérifier que le bandeau « DONNÉES SYNTHÉTIQUES » **n'apparaît pas** (sinon, tu es sur le jeu de test).
- [ ] Ouvrir les 4 captures dans `reports/figures/` en secours.
- [ ] Lancer `python app/demo.py` une fois (plan B console).
- [ ] Lancer `pytest -q tests` (44 tests).
- [ ] Préparer un vol « Élevé » et un vol « Faible » à montrer.
- [ ] Charger la vidéo/les captures si le réseau ou Streamlit bugue.

---

## 6. Structure narrative (si on te demande « raconte ton projet »)

> **Contexte** → **question** → **données** → **difficulté principale (la fuite temporelle)** → **solution (features T−2 h + validation temporelle)** → **résultat mesuré** → **explication** → **décision** → **limites**.

C'est cette histoire-là que le jury veut entendre, pas une liste de technologies.
