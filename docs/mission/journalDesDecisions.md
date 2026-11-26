# Journal des décisions

Chaque arbitrage de modélisation est tracé : date (sprint), décision, alternatives écartées, justification.
C'est la première pièce que demande un validateur ou un auditeur.

| # | Sprint | Décision | Alternatives écartées | Justification |
|---|---|---|---|---|
| D01 | 1 | Exclure le **WTI** du portefeuille de marché | Réparer la série, utiliser des rendements arithmétiques | Le prix négatif du 20/04/2020 rend les rendements logarithmiques non définis. Une série « réparée » fausserait la VaR stressée. |
| D02 | 1 | P&L en **réévaluation complète** (variation relative des prix) | Approximation par rendements logarithmiques | Exact pour du delta-one, et gère correctement la position USDJPY (gain en JPY reconverti en USD). |
| D03 | 1 | Le saut du Brent du 21/04/2020 (−64 %) est **conservé**, avec une alerte de qualité | Suppression comme valeur aberrante | C'est un mouvement réel du marché physique. Le supprimer sous-estimerait la VaR stressée. |
| D04 | 1 | GARCH estimé sur le P&L en dizaines de milliers d'USD | Données brutes | Convergence numérique stable de l'optimiseur (variance d'ordre 1-1 000). |
| D05 | 2 | PD de long terme par **cohortes annuelles** ; le taux à 12 mois après l'octroi sert seulement de **contrôle** | Taux à l'octroi seul, panel avec lissage de crédibilité | Les cohortes annuelles sont la méthode standard (art. 180 CRR). Le taux à l'octroi est biaisé : les défauts tardifs des crédits longs y échappent. Le panel avec crédibilité serait trop complexe à justifier pour le gain apporté. |
| D06 | 2 | **5 grades** au lieu de 7 | 7 grades | À 7 grades, deux paires de grades étaient non monotones (classes trop petites pour 1 000 dossiers). À 5 grades, la monotonie est stricte. |
| D07 | 2 | Seuil d'IV à 5 %, puis retrait pas à pas des variables de mauvais signe ou non significatives (p > 10 %) | IV ≥ 2 % sans autre filtre | Grille parcimonieuse : 5 variables au lieu de 9, meilleur Gini hors-temps. |
| D08 | 2 | **Sexe exclu** | Le garder pour le pouvoir prédictif | Critère interdit en octroi et en tarification (directive 2004/113/CE, arrêt Test-Achats). |
| D09 | 2 | Marge de prudence de catégorie C = borne haute de **Wilson** à 90 % | Borne binomiale exacte (Clopper-Pearson) | Plus simple à expliquer, peu différente sur des effectifs de 190 à 280. |
| D10 | 2 | LGD : plancher de 30 % et majoration downturn de +8 points | LGD downturn modélisée sur une période de crise | Pas d'historique de recouvrement réel. Approche simplifiée assumée, qui alimente le constat V-05 du rapport de validation. |
| D11 | 2 | Échantillons : développement / test aléatoires sur les millésimes 2016-2022, hors-temps 2023-2025, plus une **validation croisée à 5 plis** | Une seule partition | Avec environ 400 dossiers en développement, une partition unique est trop bruitée (Gini du test 36 %). La validation croisée donne une mesure stable. |
| D12 | 3 | Stage 2 : PD à vie ≥ 2× celle à l'octroi **et** hausse ≥ 5 points, ou retard > 30 jours | Critère relatif seul | Le double critère évite de basculer en stage 2 les crédits de très bonne qualité pour des hausses non significatives. |
| D13 | 3 | Courbe des taux : interpolation **PCHIP** des taux continus | Interpolation linéaire | L'interpolation linéaire crée des forwards discontinus aux piliers, ce qui fausse θ(t) dans Hull-White. |
| D14 | 3 | σ Hull-White = volatilité historique du taux 1 an (64 pb/an), a = 5 % | Calibration sur des swaptions | Pas de volatilités de swaptions publiques. Limite documentée (constat V-08). |
| D15 | 3 | Collatéral : exposition = max(V(t+MPOR) − V(t), 0) | Pont brownien, modélisation fine des appels | Approche classique et lisible. Suffisante pour illustrer le bénéfice du CSA. |
| D16 | 4 | Limites calibrées par le comité **après** une première campagne de calcul | Limites fixées a priori | Pratique courante : les limites sont fixées au-dessus du niveau courant, avec une marge pour l'activité. |
