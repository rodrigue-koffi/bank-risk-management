# Rapport de validation

**Périmètre** : modèles de crédit (score, PD, LGD, EAD, IFRS 9), de marché (VaR, ES) et de contrepartie (expositions, CVA).
**Référentiel** : orientations EBA sur les modèles IRB (GL/2017/16), guide BCE sur les modèles internes (2024), SR 11-7 (Réserve fédérale), politique de risque de modèle de la BFC.
**Conclusion générale** : **modèles utilisables, sous réserve.** Aucun constat critique. Deux constats élevés doivent être levés avant tout usage réglementaire réel.

## Échelle de sévérité

| Niveau | Définition | Délai de remédiation |
|---|---|---|
| Critique | le modèle ne doit pas être utilisé | immédiat |
| Élevé | biais ou faiblesse significative, usage sous condition | 3 mois |
| Moyen | amélioration nécessaire, impact limité | 6 mois |
| Faible | bonne pratique | prochaine revue |

## Constats

| # | Modèle | Constat | Sévérité | Recommandation |
|---|---|---|:---:|---|
| V-01 | Crédit : données | Chronologie, recouvrements et comportements **simulés** : la calibration de la PD et de la LGD n'est pas représentative d'un portefeuille réel | **Élevé** | Recalibrer sur un historique interne d'au moins 5 ans (art. 180 CRR), en conservant le code à l'identique |
| V-02 | Crédit : score | Sur-apprentissage : Gini de 63 % en développement contre 36 % en test, pour un petit échantillon (399 dossiers) | Moyen | La performance retenue est celle de la validation croisée (50 % ± 8) et du hors-temps (47 %). Enrichir la base avant refonte. |
| V-03 | Crédit : PD | Test binomial réalisé **en échantillon** (PD calibrée sur les mêmes cohortes) | Moyen | Backtesting annuel sur les nouvelles cohortes ; test de Jeffreys (recommandation BCE) |
| V-04 | Crédit : score | Classes peu discriminantes (montant 0-1 500 et 1 500-2 500 : WoE 0,32 et 0,33) ; modalité « autres » de l'épargne à 19 dossiers | Faible | Regrouper les classes de même WoE ; fixer un effectif minimal de 5 % par classe |
| V-05 | Crédit : LGD | Majoration downturn forfaitaire (+8 points) sans identification d'une période de ralentissement | Moyen | Appliquer la méthode EBA GL/2019/03 : identification du ralentissement, puis calibration sur cette période |
| V-06 | Crédit : stress | Capital alloué épuisé par un choc d'occurrence 1 an sur 12 (stress inversé) | **Élevé** (risque, pas modèle) | Remonter au comité : revoir la politique d'octroi des grades 4-5 ou augmenter le capital alloué |
| V-07 | Marché : VaR | VaR historique rejetée par Kupiec (p = 1,1 %) et par le test d'indépendance (p = 4,9 %) ; zone orange | **Élevé** | Passer à une simulation historique filtrée (FHS) ou retenir la VaR EWMA/GARCH comme VaR de pilotage ; nouveau backtesting à 3 mois |
| V-08 | Contrepartie : Hull-White | σ calibré sur l'historique (mesure P) et non sur les volatilités de swaptions (mesure Q) ; a fixé à dire d'expert | Moyen | Calibration sur une matrice de swaptions ; tester a entre 1 % et 10 % |
| V-09 | Contrepartie : CVA | Indépendance entre exposition et défaut (pas de wrong-way risk) | Moyen | Test de sensibilité avec intensité de défaut corrélée aux taux |
| V-10 | Contrepartie : valorisation | Coupon couru ignoré, jambe variable au pair entre deux refixations | Faible | Valorisation complète des flux pour des notionnels importants |
| V-11 | Marché : FRTB | ES simplifiée : pas de calibration sur jeu de facteurs réduit, ni NMRF, ni DRC, ni PLA | Faible (hors périmètre) | Projet FRTB dédié |
| V-12 | Général | Code testé (15 tests), reproductible (graine), journalisé, contrôles qualité bloquants | : (point fort) | Maintenir la couverture de tests à chaque évolution |

## Tests réalisés par la validation

| Test | Résultat |
|---|---|
| Recalcul indépendant de K (PD 1 %, LGD 45 %) | 3,66 % : conforme au test unitaire |
| Allocation d'Euler : Σ VaR composantes = VaR | écart nul (test unitaire) |
| ES 97,5 % ≈ VaR 99 % sous loi normale | 2,338 contre 2,326 (test unitaire) |
| PD conditionnelle de Vasicek : espérance sur Z = PD non conditionnelle | écart < 2 % sur 200 000 tirages |
| Martingale Hull-White | écart ≤ 2,5 pb jusqu'à 10 ans |
| Swap au pair : valeur nulle à l'origine | < 1 unité monétaire pour 1 M de notionnel |
| Monotonie des grades, des taux de couverture IFRS 9 et de la CVA en spread | vérifiée |
| Reproductibilité (deux exécutions successives) | résultats identiques (graine 2026) |
