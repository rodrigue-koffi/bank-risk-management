# Planning et backlog

Les tickets suivent le format d'un outil de suivi (type Jira) : identifiant, description, critère d'acceptation, statut.

## Sprint 1 : Socle et risque de marché

| Ticket | Description | Critère d'acceptation | Statut |
|---|---|---|---|
| RISK-01 | Arborescence du projet, packaging, `config.py` unique | aucun chemin ni paramètre codé en dur hors `config.py` | Fait |
| RISK-02 | Journalisation console et fichier (`outputs/logs/run.log`) | chaque exécution est tracée et horodatée | Fait |
| RISK-03 | Contrôles qualité des données (complétude, bornes, sauts, actualité, unicité) | un contrôle bloquant arrête la chaîne | Fait |
| RISK-04 | Chargement des prix, P&L en réévaluation complète, cas de l'USDJPY | P&L en USD testé sur un choc connu | Fait |
| RISK-05 | VaR historique, EWMA, Monte-Carlo (normale, Student), GARCH | 5 méthodes comparées à la même date | Fait |
| RISK-06 | Backtesting hors échantillon, Kupiec, Christoffersen, feux de Bâle | 1 000 jours, 3 modèles | Fait |
| RISK-07 | VaR stressée, stress historiques et hypothétiques, ES FRTB | fenêtre stressée identifiée automatiquement | Fait |

## Sprint 2 : Risque de crédit (prudentiel)

| Ticket | Description | Critère d'acceptation | Statut |
|---|---|---|---|
| RISK-08 | Reconstitution de la chronologie (octroi, échéance, défaut) | hypothèses documentées, graine fixée | Fait |
| RISK-09 | Discrétisation, WoE/IV, régression logistique | coefficients tous négatifs et significatifs à 10 % | Fait |
| RISK-10 | Exclusion des variables interdites (sexe) | revue conformité | Fait |
| RISK-11 | Échelle de notation et PD par cohortes annuelles, contrôle par le taux à l'octroi | grades monotones | Fait |
| RISK-12 | Marge de prudence (catégories A et C), plancher de PD | conforme aux orientations EBA GL/2017/16 | Fait |
| RISK-13 | LGD workout, downturn, plancher ; EAD amortie | LGD par segment | Fait |
| RISK-14 | RWA retail (formule IRB), perte attendue | test unitaire sur une valeur calculée à la main | Fait |

## Sprint 3 : IFRS 9, stress, contrepartie

| Ticket | Description | Critère d'acceptation | Statut |
|---|---|---|---|
| RISK-15 | PD point-in-time (Vasicek), staging, ECL multi-scénarios | 3 stages, 3 scénarios pondérés | Fait |
| RISK-16 | Stress test de crédit et stress inversé | Z critique pour l'épuisement des fonds propres | Fait |
| RISK-17 | Courbe EIOPA, Hull-White 1F calé sur la courbe | test de martingale < 5 pb | Fait |
| RISK-18 | Valorisation des swaps, EE / PFE / EEPE, compensation, collatéral | 3 périmètres comparés | Fait |
| RISK-19 | CVA / DVA, sensibilité au spread | CVA croissante avec le spread (test) | Fait |
| RISK-20 | SA-CCR comparé à la méthode des modèles internes | rapport documenté | Fait |

## Sprint 4 : Validation, gouvernance, restitution

| Ticket | Description | Critère d'acceptation | Statut |
|---|---|---|---|
| RISK-21 | Validation : Gini développement / test / hors-temps / validation croisée, PSI, test binomial | rapport de validation | Fait |
| RISK-22 | Tableau de bord des limites (vert / orange / rouge) | 5 indicateurs | Fait |
| RISK-23 | Tests unitaires et intégration continue | `pytest` et `ruff` au vert | Fait |
| RISK-24 | Dossiers de modélisation et cartographie réglementaire | relecture | Fait |
| RISK-25 | Note au comité des risques | 1 page de messages clés + annexes | Fait |
| RISK-26 | *Backlog* : FHS en VaR de pilotage, wrong-way risk, test PLA FRTB | priorisé au comité | À faire |
