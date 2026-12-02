# AeroSentinel AI → Zoho Analytics

Zoho Analytics joue ici le rôle de **couche BI / partage** pour des décideurs qui ne
lancent pas Python. Streamlit reste la couche **décision + agents + SHAP**. On ne remplace
donc pas le dashboard : on ajoute un espace de restitution en self-service.

## 1. Principe

```
Parquet (local)  →  6 CSV agrégés  →  API REST v2 Zoho  →  rapports / dashboards Zoho
                          │
                          └── manifest.json (traçabilité : hash, lignes, date)
```

On n'envoie **jamais** les 1,3 million de vols bruts. Seules des tables agrégées partent,
avec des noms préfixés `AS_` pour éviter toute collision dans ton workspace.

| Clé | Table Zoho | Contenu |
|---|---|---|
| `airport_day` | `AS_Airport_Day` | Jour × aéroport : vols, retards, retard moyen, précipitations, rafales |
| `carrier_day` | `AS_Carrier_Day` | Jour × compagnie × aéroport : volumes et taux de retard |
| `weather_impact` | `AS_Weather_Impact` | Retards par classe de précipitations et de rafales |
| `model_summary` | `AS_Model_Summary` | Métriques du rapport (ROC-AUC, PR-AUC, calibration, baselines) |
| `model_calibration` | `AS_Model_Calibration` | Probabilité prédite vs taux observé, par aéroport et décile |
| `risk_shortlist` | `AS_Risk_Shortlist` | Top 10 vols/jour/aéroport par risque, avec résultat **uniquement pour backtest** |

⚠️ Dans `AS_Risk_Shortlist`, la colonne `observed_delayed_backtest_only` n'existe qu'après
le vol. Elle sert à mesurer la qualité de la shortlist, **pas à prédire**. Dans un vrai
tableau de bord opérationnel, il faut la masquer ou la légender explicitement.

## 2. Mode sans identifiants (recommandé pour commencer)

```bash
python scripts/sync_zoho.py
```

Résultat dans `reports/zoho_export/` : 6 CSV + `manifest.json`. Tu peux déjà les
importer manuellement dans Zoho Analytics (`Data > Import > File`) et construire tes
rapports. Rien n'est envoyé automatiquement.

## 3. Configurer l'envoi automatique

### a. Compte et autorisations

1. Créer un workspace dans [Zoho Analytics](https://www.zoho.com/analytics/).
2. Noter l'**Org ID** et le **Workspace ID** (visibility dans l'interface / API root).
3. Dans la [Zoho API Console](https://api-console.zoho.com/), créer une application
   « Server-based » et générer un **refresh token** avec les droits d'import/écriture
   Analytics (le nom exact du scope dépend de ton offre ; vérifie-le dans la console).
4. Vérifier que ton offre autorise l'API v2 (les offres gratuites peuvent être limitées).

### b. Variables d'environnement

Windows PowerShell :

```powershell
$env:ZOHO_CLIENT_ID       = "1000.xxxx"
$env:ZOHO_CLIENT_SECRET   = "xxxx"
$env:ZOHO_REFRESH_TOKEN   = "1000.xxxx.xxxx"
$env:ZOHO_ORG_ID          = "555xxxxx"
$env:ZOHO_WORKSPACE_ID    = "351xxxxxxxxxxxxx"
```

Bash :

```bash
export ZOHO_CLIENT_ID="1000.xxxx"
export ZOHO_CLIENT_SECRET="xxxx"
export ZOHO_REFRESH_TOKEN="1000.xxxx.xxxx"
export ZOHO_ORG_ID="555xxxxx"
export ZOHO_WORKSPACE_ID="351xxxxxxxxxxxxx"
```

Options :
`ZOHO_ACCOUNTS_HOST` (défaut `accounts.zoho.com` ; utilise `accounts.zoho.eu` pour l'Europe)
et `ZOHO_API_BASE` (défaut `https://analyticsapi.zoho.com/restapi/v2`).

**Ne jamais committer ces valeurs.** Ajoute un fichier `.env` non versionné si tu veux
les conserver localement.

### c. Pousser les tables

```bash
python scripts/sync_zoho.py --push                 # toutes les tables
python scripts/sync_zoho.py --push --only risk_shortlist
python scripts/sync_zoho.py --push --import-type APPEND
```

Par défaut `importType = TRUNCATEADD` : la table est vidée puis remplacée, donc la
synchronisation est idempotente. `APPEND` ajoute les lignes (utile pour un historique).

Ce que fait le script :
1. `POST https://{accounts_host}/oauth/v2/token` avec `grant_type=refresh_token` ;
2. `POST https://analyticsapi.zoho.com/restapi/v2/workspaces/<workspace-id>/data`
   avec `CONFIG={"tableName":...,"fileType":"csv","autoIdentify":"true","importType":...}`,
   le CSV en multipart `FILE`, et les headers `ZANALYTICS-ORGID` +
   `Authorization: Zoho-oauthtoken <access_token>`.

Référence : <https://www.zoho.com/analytics/api/v2/import-data.html>.

## 4. Rapports à construire dans Zoho

1. **Executive delay board** — `AS_Airport_Day` : carte taux de retard par aéroport,
   courbe mensuelle, top 5 des jours les plus perturbés.
2. **Weather & delays** — `AS_Weather_Impact` : barres groupées par classe de vent et
   de précipitations ; légender « association, pas causalité ».
3. **Model trust sheet** — `AS_Model_Summary` + `AS_Model_Calibration` : ROC-AUC/PR-AUC,
   et courbe prédiction vs observation (un modèle calibré suit la diagonale).
4. **Daily watchlist** — `AS_Risk_Shortlist` : top 10 du jour par aéroport, avec la
   colonne de résultat masquée en usage opérationnel.

## 5. Afficher Zoho dans Streamlit (optionnel)

Deux options, à valider selon ton offre Zoho :

- **Recommandé** : garder les rapports dans Zoho et mettre un lien dans le dashboard
  (aucun risque technique).
- **Iframe** : utiliser l'URL « Embed » fournie par Zoho dans un `st.components.v1.iframe`.
  Certains plans exigent une session Zoho ou interdisent l'iframe (en-têtes
  `X-Frame-Options`) : à tester avec ton compte avant de l'intégrer.

Je n'ai pas câblé l'iframe par défaut pour éviter un onglet vide le jour du dépôt.

## 6. Dépannage

| Symptôme | Cause probable | Action |
|---|---|---|
| `Variables d'environnement Zoho manquantes` | `--push` sans credentials | voir section 3b |
| `invalid_refresh_token` | token révoqué / mauvais datacenter | régénérer le token ; ajuster `ZOHO_ACCOUNTS_HOST` |
| `status: failure` à l'import | scope insuffisant ou table protégée | vérifier les droits du client OAuth |
| Colonnes mal typées | `autoIdentify=true` devine mal | déclarer les colonnes dans Zoho puis réimporter |
| Doubles lignes | `APPEND` utilisé plusieurs fois | repasser en `TRUNCATEADD` |

Le manifeste `reports/zoho_export/manifest.json` permet de vérifier exactement quelle
version des tables a été envoyée (hash SHA-256 + horodatage UTC).
