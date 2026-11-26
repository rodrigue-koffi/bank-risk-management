# Journal des versions

Format : [Keep a Changelog](https://keepachangelog.com/fr/1.1.0/) ; versions sémantiques.

## [1.0.0] Sprint 4 : Restitution au comité
### Ajouté
- Tableau de bord d'appétence au risque (`riskAppetite.py`) et campagne complète (`runAll.py`).
- Validation du modèle de crédit : validation croisée à 5 plis, PSI, test binomial, Hosmer-Lemeshow.
- Rapport de validation, dossiers de modélisation, note au comité des risques.
- Intégration continue GitHub Actions (ruff, pytest, campagne complète).

## [0.3.0] Sprint 3 : IFRS 9 et contrepartie
### Ajouté
- IFRS 9 : PD point-in-time de Vasicek, staging (double critère SICR et retard de plus de 30 jours), ECL sur 3 scénarios.
- Stress test de crédit et stress inversé (méthode de Brent).
- Contrepartie : courbe EIOPA (PCHIP), Hull-White 1F exact, EE/PFE/EEPE, collatéral avec MPOR, CVA/DVA, SA-CCR.
### Modifié
- Interpolation de la courbe : passage du linéaire au PCHIP (forwards discontinus, décision D13).

## [0.2.0] Sprint 2 : Crédit prudentiel
### Ajouté
- Grille de score WoE/logit, échelle de notation, PD par cohortes annuelles, MoC A et C, plancher de PD.
- LGD workout (downturn, plancher), EAD amortie, RWA retail, perte attendue.
### Modifié
- 7 grades ramenés à 5 (monotonie, décision D06) ; le sexe est retiré des variables candidates (D08).

## [0.1.0] Sprint 1 : Socle et marché
### Ajouté
- Structure du paquet, `config.py`, journalisation, contrôles qualité des données.
- VaR historique, EWMA, Monte-Carlo (normale, Student), GARCH(1,1)-t ; ES 97,5 %.
- Backtesting (Kupiec, Christoffersen, feux de Bâle), VaR stressée, stress, ES FRTB.
