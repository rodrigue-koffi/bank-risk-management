# Données : lignage et contrôles

## Lignage
```
data/raw/credit/germanCreditData.xlsx ──► credit.data.load ──► contrôles qualité (12) ──► addChronology (simulation documentée) ──► chaîne crédit
data/raw/market/*.csv                 ──► market.data.loadPrices ──► alignement des calendriers, report ≤ 1 jour ──► contrôles (17) ──► P&L
data/raw/rates/eiopa…csv              ──► counterparty.curve.loadHistory ──► contrôles (11) ──► courbe, σ Hull-White
```

## Contrôles (`common/dataQuality.py`)
| Type | Exemple | Bloquant |
|---|---|:---:|
| Complétude | % de valeurs manquantes par colonne | oui |
| Unicité | identifiant de crédit, date de courbe | oui |
| Bornes | âge 18-100 ans, taux −2 % à 10 %, prix > 0 | oui |
| Sauts | variation journalière supérieure à 25 % (log) | non : alerte, examen manuel |
| Actualité | délai entre la dernière donnée et la date d'arrêté | non : alerte |
| Profondeur | plus de 5 fenêtres de VaR d'historique | oui |

Les rapports sont produits à chaque exécution : `outputs/tables/creditDataQuality.csv`, `marketDataQuality.csv` et `ratesDataQuality.csv`.

## Alertes en cours
| Jeu | Contrôle | Détail | Traitement |
|---|---|---|---|
| Marché | sauts du Brent > 25 % | 5 variations en mars-avril 2020, dont −64 % le 21/04/2020 | conservées : mouvement réel (décision D03) |
