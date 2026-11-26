# Lettre de mission : Refonte du dispositif de mesure des risques

**Client** : Banque Fictive du Centre (BFC), Direction des Risques (établissement fictif, cadre pédagogique)
**Commanditaire** : Directeur des Risques (CRO)
**Fonction** : chargé d'études risques
**Durée** : 8 semaines, 4 sprints de 2 semaines
**Comité de pilotage** : toutes les deux semaines ; restitution finale au **comité des risques**

## 1. Contexte

La revue de l'inspection générale a relevé trois faiblesses dans le dispositif de mesure des risques :

1. Les outils de mesure sont **dispersés** : un tableur par risque, des chemins de fichiers codés en dur et aucune piste d'audit.
2. La **VaR historique** de la salle des marchés n'a **pas été backtestée** depuis 2023.
3. La banque ne dispose **ni de mesure d'exposition future ni de CVA** sur ses dérivés de taux, alors que le superviseur demande une estimation SA-CCR.

Pour le crédit, le modèle de score des prêts à la consommation date de plusieurs années. La PD est calibrée sur un taux de défaut mesuré à l'octroi, sans moyenne de long terme ni marge de prudence, ce qui n'est pas conforme aux orientations de l'EBA (GL/2017/16).

## 2. Objectifs

| # | Objectif | Critère de réussite |
|---|---|---|
| O1 | Un outil unique, reproductible et testé pour les trois risques | une commande régénère tous les résultats ; tests automatiques en intégration continue |
| O2 | Crédit : grille de score, PD/LGD/EAD réglementaires, RWA, ECL IFRS 9, stress | PD calibrée sur cohortes annuelles + MoC ; Gini hors-temps ≥ 40 % |
| O3 | Marché : VaR/ES multi-méthodes, backtesting, stress, ES FRTB | tests de Kupiec et de Christoffersen, feux de Bâle |
| O4 | Contrepartie : EE, PFE, EEPE, CVA, SA-CCR | modèle de taux sans arbitrage (test de martingale < 5 pb) |
| O5 | Gouvernance : contrôles qualité des données, limites, documentation, validation | dossier de modélisation et rapport de validation par risque |

## 3. Périmètre

**Inclus** :
- le portefeuille de prêts à la consommation (1 000 dossiers) ;
- le portefeuille de négociation delta-one (or, pétrole Brent, change) ;
- les swaps de taux avec une contrepartie corporate BBB, dans un accord de compensation unique.

**Exclus** :
- les produits optionnels ;
- le risque de taux du portefeuille bancaire (IRRBB, traité dans la mission ALM) ;
- le risque opérationnel ;
- la CVA réglementaire (SA-CVA / BA-CVA) : seule la CVA comptable est estimée.

## 4. Livrables

| Livrable | Emplacement |
|---|---|
| Code source et tests | `src/`, `tests/` |
| Résultats (graphes, tables, journaux) | `outputs/` |
| Dossiers de modélisation (crédit, marché, contrepartie) | `docs/modeles/` |
| Rapport de validation (constats, sévérité, plan d'action) | `docs/validation/rapportValidation.md` |
| Cartographie réglementaire | `docs/reglementation.md` |
| Note au comité des risques | `presentation/noteComiteDesRisques.pdf` |

## 5. Organisation

- **Sprint 1** : données et contrôles qualité, socle technique, risque de marché.
- **Sprint 2** : risque de crédit (score, calibration, LGD/EAD, RWA).
- **Sprint 3** : IFRS 9, stress de crédit, risque de contrepartie.
- **Sprint 4** : validation, limites, documentation, comité.

Le détail figure dans [`planningSprints.md`](planningSprints.md). Les arbitrages sont tracés dans [`journalDesDecisions.md`](journalDesDecisions.md).

## 6. Hypothèses et dépendances

- Données publiques uniquement : les éléments absents (dates, recouvrements, comportement) sont **simulés** et documentés comme tels.
- Les limites de risque sont fixées par le comité des risques (`config.riskLimits`). Le projet les applique sans les définir.
- Toute modification d'hypothèse passe par `config.py` et par une entrée dans le journal des décisions.
