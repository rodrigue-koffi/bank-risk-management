# Dossier de modélisation : Risque de marché

Portefeuille de négociation delta-one · VaR, ES, backtesting, stress, FRTB
Code : `src/riskbank/market/` · Résultats : `outputs/tables/market*.csv` · Date d'arrêté : **12/11/2026**

---

## 1. Portefeuille

| Facteur | Position (USD) | Sens | Commentaire |
|---|---:|---|---|
| XAUUSD (or) | +10 M | acheteur | couverture « valeur refuge » |
| BRENT | +5 M | acheteur | exposition matières premières |
| EURUSD | +8 M | acheteur d'EUR | |
| GBPUSD | −4 M | vendeur de GBP | |
| USDJPY | +6 M | acheteur d'USD contre JPY | |

L'exposition brute est de 33 M USD, l'exposition nette de 25 M USD.

### P&L en réévaluation complète
- Actif coté en USD : $P\&L_t = N\,(P_t/P_{t-1} - 1)$.
- USDJPY (prix exprimé en JPY par USD) : $P\&L_t = N\,(1 - P_{t-1}/P_t)$. Le gain est réalisé en JPY puis reconverti en USD au nouveau cours.

Exemple : sur la position longue USDJPY de 6 M USD, une hausse du dollar de 10 % produit un gain de $6\text{ M}\times(1 - 1/1{,}1) = 545\text{ k}$ USD, et non 600 k. Le test unitaire `testUsdJpyShockSign` contrôle ce calcul.

### Données et qualité
- Prix quotidiens du 02/01/2015 au 12/11/2026, soit 3 075 jours sur le calendrier de l'or.
- Les autres séries sont reportées d'au plus un jour ouvré, ce qui couvre les jours fériés.
- 17 contrôles ont été passés, avec **1 alerte** : 5 variations du Brent supérieures à 25 % en mars-avril 2020, dont −64 % le 21/04/2020. Elles sont **conservées** (décision D03).
- Le WTI est exclu à cause de son prix négatif (décision D01).

---

## 2. VaR et Expected Shortfall (`var.py`)

Conventions : la VaR et l'ES sont des pertes positives, sur un horizon d'un jour.

| Méthode | Principe | Hypothèse clé | VaR 99 % | ES 97,5 % |
|---|---|---|---:|---:|
| Historique (250 j) | quantile empirique des P&L | le passé récent est représentatif | **757 k** | 740 k |
| Paramétrique EWMA | $z_{99}\sqrt{w^\top\Sigma w}$, Σ en EWMA λ = 0,94 | normalité, volatilité qui réagit vite | 503 k | 506 k |
| Monte-Carlo normale | 20 000 tirages, même Σ | normalité | 502 k | 503 k |
| Monte-Carlo Student | ν = 3,6 estimé | queues épaisses | 572 k | 636 k |
| GARCH(1,1)-t | volatilité conditionnelle du lendemain | persistance de la volatilité | 528 k | |

### Pourquoi la VaR historique est-elle la plus élevée ?
Sa fenêtre de 250 jours contient les mouvements extrêmes du pétrole en 2026 (le Brent passe de 135 à 90 $). Les méthodes EWMA et GARCH donnent moins de poids aux chocs de plus de deux mois : avec λ = 0,94, la demi-vie est de 11 jours.

### ES 97,5 % ≈ VaR 99 % : ce n'est pas un hasard
Sous une loi normale, $ES_{97,5} = \sigma\,\varphi(1{,}96)/0{,}025 = 2{,}338\,\sigma$ et $VaR_{99} = 2{,}326\,\sigma$.
Le Comité de Bâle a choisi ce niveau pour que le passage de la VaR à l'ES (FRTB) ne change pas le capital sous normalité, tout en captant les queues épaisses.
La version Student le montre bien : l'ES dépasse la VaR de 11 %.

### Équation GARCH estimée
$$\sigma^2_{t+1} = \omega + 0{,}084\,\varepsilon_t^2 + 0{,}888\,\sigma_t^2, \quad \nu = 6{,}4$$
La persistance α + β = 0,97 est forte : un choc de volatilité met plusieurs semaines à se résorber. C'est le profil classique des matières premières.

### Décomposition d'Euler (`marketVarContributions.csv`)
$$VaR_i = w_i\,\frac{(\Sigma w)_i}{\sigma_P}\,z, \qquad \sum_i VaR_i = VaR$$

| Facteur | VaR autonome | VaR composante | Part |
|---|---:|---:|---:|
| XAUUSD | 413 k | 5 k | 1 % |
| **BRENT** | 600 k | **504 k** | **100 %** |
| EURUSD | 75 k | −3 k | −1 % |
| GBPUSD | 45 k | 1 k | 0 % |
| USDJPY | 134 k | −4 k | −1 % |

La somme des VaR autonomes (1 267 k) dépasse la VaR du portefeuille ; le **bénéfice de diversification** est de 764 k en EWMA.
L'or, faiblement corrélé au Brent (ρ = −0,14 sur 250 jours), ne contribue presque pas. **Conclusion : le risque est concentré sur le pétrole.**

---

## 3. Backtesting (`backtest.py`)

La VaR du jour J est calculée avec les données arrêtées à J−1, puis comparée au P&L de J. La période couvre les 1 000 derniers jours. Le GARCH est ré-estimé tous les 20 jours et filtré chaque jour entre deux estimations.

**Test de Kupiec (proportion d'exceptions)**
$$LR_{POF} = -2\ln\frac{(1-p)^{n-x}p^x}{(1-\hat\pi)^{n-x}\hat\pi^x} \sim \chi^2_1$$

**Test de Christoffersen (indépendance)** : les probabilités d'exception après une exception ($\pi_1$) et après un jour normal ($\pi_0$) sont-elles égales ?

| Modèle | Exceptions / 1 000 | p Kupiec | p indépendance | Exceptions sur 250 j | Feu | Multiplicateur |
|---|---:|---:|---:|---:|:---:|---:|
| VaR historique | 19 | **0,011** (rejet) | **0,049** (rejet) | 6 | orange | 3,5 |
| VaR EWMA | 11 | 0,75 | 0,11 | 3 | vert | 3,0 |
| VaR GARCH-t | 9 | 0,75 | 0,07 | 4 | vert | 3,0 |

**Diagnostic** : la VaR historique ne s'adapte pas aux changements de régime de volatilité. Les exceptions arrivent en grappes, en 2025-2026, lors des hausses de volatilité du pétrole. C'est un défaut structurel connu de la simulation historique non filtrée.

**Recommandation** : simulation historique filtrée (FHS), où les rendements passés sont re-volatilisés par $\sigma_{t}/\sigma_{s}$. On garde la loi empirique et on gagne la réactivité du GARCH.

---

## 4. Stress (`stress.py`)

### VaR stressée (Bâle 2.5)
On recherche, par fenêtre glissante, la période de 250 jours qui maximise la VaR historique du portefeuille **actuel**. Le résultat est la fenêtre du **07/05/2019 au 21/04/2020** (Covid et effondrement du pétrole), avec une **VaR stressée de 1,19 M**.

### Capital Bâle 2.5 simplifié
$$K = m_c\sqrt{10}\max(VaR_{t-1}, \overline{VaR}_{60}) + m_s\sqrt{10}\max(sVaR_{t-1}, \overline{sVaR}_{60})$$
Le résultat est de **19,7 M**, avec $m_c = 3{,}5$ (zone orange) et $m_s = 3$. Le passage en zone orange coûte environ 1,2 M de capital supplémentaire.

### Scénarios
| Scénario | Type | P&L |
|---|---|---:|
| **Choc combiné sévère** (or −15 %, pétrole −35 %, USD +8 %, yen +10 %) | hypothétique | **−4,76 M** |
| Covid (05/03 → 19/03/2020) | historique, 10 jours | −3,62 M |
| Pétrole −35 % | hypothétique | −1,75 M |
| Or −15 % | hypothétique | −1,50 M |
| Chute du pétrole 2015-16 | historique | −1,30 M |
| Dollar fort (sept. 2022) | historique | −1,15 M |
| Invasion de l'Ukraine (2022) | historique | −1,06 M |
| Fuite vers la qualité | hypothétique | −0,92 M |
| Dollar +8 % | hypothétique | −0,28 M |
| Brexit | historique | −0,04 M |

Pour les scénarios historiques, on retient la pire fenêtre de 10 jours ouvrés de chaque épisode.

---

## 5. ES FRTB avec horizons de liquidité

$$ES = \sqrt{\sum_j\Big(ES_T(P,j)\sqrt{\tfrac{LH_j-LH_{j-1}}{T}}\Big)^2},\quad T=10\text{ j}$$

On retient un horizon de 10 jours pour les grandes paires de change et de 20 jours pour l'or et le pétrole (catégories « autres » du FRTB).
L'ES est calculée sur la fenêtre stressée, avec des rendements à 10 jours qui se chevauchent.

| Horizon | Facteurs | ES 10 j | Contribution |
|---:|---|---:|---:|
| 10 j | tous | 3,04 M | 3,04 M |
| 20 j | or, Brent | 3,13 M | 3,13 M |
| | | **ES FRTB** | **4,36 M** |

Simplifications : pas d'ES réduite au jeu de facteurs pertinents, pas de NMRF, pas de DRC, pas de test PLA.

---

## 6. Propriétés des mesures utilisées
- La VaR n'est pas sous-additive, contrairement à l'ES (mesure cohérente au sens d'Artzner) ; l'ES n'est en revanche pas élicitable, d'où la difficulté de la backtester.
- Passer de 1 à 10 jours par $\sqrt{10}$ suppose des rendements i.i.d. et une position constante.
- Simulation historique : ni hypothèse de loi ni de corrélations, mais une dépendance forte à la fenêtre (effet « fantôme » quand un choc sort de la fenêtre).
- Monte-Carlo : indispensable pour les produits non linéaires (options), coûteux en calcul.
