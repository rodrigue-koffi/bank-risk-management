# Sources des données

| Fichier | Contenu | Source | Licence |
|---|---|---|---|
| `raw/credit/germanCreditData.xlsx` | 1 000 crédits à la consommation, 10 variables (version Kaggle de la base), cible bon/mauvais payeur | UCI Machine Learning Repository, *Statlog (German Credit Data)*, Hofmann (1994) | CC BY 4.0 |
| `raw/market/xauusdDaily.csv` | Or spot (USD/once), clôture quotidienne 2015-2026, reconstruite à partir de bougies d'une minute (journée de cotation 17h New York → 17h New York) | Dépôt public GitHub « Gold-XAUUSD-1m » (prix d'un courtier) | Données publiques |
| `raw/market/brentDaily.csv`, `wtiDaily.csv` | Pétrole Brent et WTI, USD/baril | U.S. EIA, via le dépôt `datasets/oil-prices` | Domaine public (EIA) |
| `raw/market/fxDailyPerUsd.csv` | EUR, GBP, JPY pour 1 USD | Federal Reserve H.10 (FRED), via `datasets/exchange-rates` | Domaine public |
| `raw/rates/eiopaRfrFranceHistorique.csv` | Courbe sans risque EIOPA (France) mensuelle 2023-2026 : 1, 5, 10, 20, 30 ans | EIOPA, Risk-Free Rate term structures | Données publiques EIOPA |

Les dates, le périmètre et les recouvrements du portefeuille de crédit sont **simulés** (le jeu source n'en contient pas) : voir `docs/modeles/credit.md`, section 2.
