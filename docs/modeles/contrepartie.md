# Dossier de modélisation : Risque de contrepartie

Swaps de taux en EUR · Hull-White 1F · EE / PFE / EEPE · CVA / DVA · SA-CCR
Code : `src/riskbank/counterparty/` · Résultats : `outputs/tables/counterparty*.csv` · Courbe au **31/07/2026**

---

## 1. Portefeuille et contrepartie

| Opération | Sens | Notionnel | Maturité | Taux fixe (au pair) |
|---|---|---:|---:|---:|
| IRS 10 ans | payeur fixe | 50 M | 10 ans | 3,14 % |
| IRS 5 ans | receveur fixe | 30 M | 5 ans | 2,98 % |
| IRS 7 ans | payeur fixe | 20 M | 7 ans | 3,05 % |

La contrepartie est un corporate noté BBB, avec un CDS à 120 pb et un taux de recouvrement de 40 %.
Les trois opérations relèvent d'**un seul accord de compensation** (convention ISDA). Deux variantes sont étudiées : sans CSA, puis avec un CSA à seuil nul et appel de marge quotidien.
Le portefeuille est **directionnel** : 70 M de swaps payeurs contre 30 M de swaps receveurs. La banque gagne si les taux montent.

---

## 2. Courbe des taux (`curve.py`)

- La courbe est la courbe sans risque EIOPA pour la France (piliers 1, 5, 10, 20 et 30 ans), exprimée en taux zéro-coupon en composition annuelle.
- Conversion en taux continus : $y(T) = \ln(1+r_T)$.
- Interpolation **PCHIP** (monotone, de classe C¹), plate hors bornes. Une interpolation linéaire donnerait des forwards en dents de scie (décision D13).
- Forward instantané : $f(0,t) = -\partial_t \ln P(0,t)$, calculé par différence finie.
- Contrôles qualité : complétude, unicité des dates, taux compris entre −2 % et 10 %. Les 11 contrôles sont au vert.

---

## 3. Modèle de Hull-White à un facteur (`hullWhite.py`)

$$dr_t = (\theta(t) - a\,r_t)\,dt + \sigma\,dW_t \quad \text{(probabilité risque-neutre)}$$

**Décomposition** : $r_t = x_t + \varphi(t)$, où $x$ est un processus d'Ornstein-Uhlenbeck centré, avec $x_0 = 0$.

$$\varphi(t) = f(0,t) + \frac{\sigma^2}{2a^2}(1-e^{-at})^2$$

Ce choix de $\theta(t)$ fait **reproduire exactement la courbe initiale** au modèle.

**Simulation exacte** (sans biais de discrétisation) :
$$x_{t+\Delta} = x_t e^{-a\Delta} + \sigma\sqrt{\tfrac{1-e^{-2a\Delta}}{2a}}\,Z$$

**Prix zéro-coupon en formule fermée** :
$$P(t,T) = \frac{P(0,T)}{P(0,t)}\exp\Big(B f(0,t) - \tfrac{\sigma^2}{4a}(1-e^{-2at})B^2 - B\,r_t\Big),\quad B = \frac{1-e^{-a(T-t)}}{a}$$

**Paramètres** :
- $a = 5\,\%$ ;
- $\sigma = 64$ pb par an, soit la volatilité normale historique du taux 1 an EIOPA en variations mensuelles annualisées.

**Contrôle d'absence d'arbitrage (test de martingale)** : $\mathbb E[e^{-\int_0^T r_s ds}]$ doit égaler $P(0,T)$.

| T | P(0,T) courbe | Monte-Carlo | Écart |
|---:|---:|---:|---:|
| 1 an | 0,9725 | 0,9725 | 0,2 pb |
| 5 ans | 0,8632 | 0,8631 | −0,4 pb |
| 10 ans | 0,7327 | 0,7325 | −2,5 pb |

Les écarts restent dans le bruit Monte-Carlo (5 000 trajectoires) et l'erreur de la règle des trapèzes au pas mensuel.

---

## 4. Valorisation et expositions (`exposure.py`)

### 4.1 Valeur d'un swap payeur
$$V(t) = N\Big[(1 - P(t,T_n)) - K\sum_{T_i>t}\tau_i P(t,T_i)\Big]$$
La jambe variable est valorisée au pair aux dates de refixation. Le coupon couru est négligé (simplification documentée).
Le taux K est le taux au pair, de sorte que $V(0) = 0$. Le test `testParSwapHasZeroValue` le vérifie.

### 4.2 Mesures

| Mesure | Définition | Usage |
|---|---|---|
| EE(t) | $\mathbb E[\max(V_t,0)]$ | CVA |
| PFE(t) | quantile 97,5 % de $\max(V_t,0)$ | limites de contrepartie |
| EPE | moyenne de EE sur 1 an | |
| EEE(t) | $\max_{s\le t} EE(s)$ (non décroissante) | prudence face au renouvellement des opérations |
| **EEPE** | moyenne de EEE sur 1 an | EAD en modèle interne = α·EEPE, α = 1,4 |

**Compensation** : l'exposition vaut $\max(\sum_k V_k, 0)$ au lieu de $\sum_k \max(V_k, 0)$.

**Collatéral avec marge de sécurité (MPOR)** : la banque détient $C_t = V_t$. Si la contrepartie fait défaut, la position n'est liquidée qu'après un délai δ de 10 jours ouvrés, d'où :
$$E^{coll}_t = \max(V_{t+\delta} - V_t, 0)$$

### 4.3 Résultats

| Périmètre | EPE 1 an | EEPE | Pic de PFE | Date du pic | CVA |
|---|---:|---:|---:|---:|---:|
| Sans compensation | 800 k | 800 k | 6,96 M | 3 ans | 96 k |
| Compensation | 324 k | 327 k | 6,35 M | 5 ans | 69 k |
| Compensation + collatéral | 142 k | 149 k | **0,80 M** | 0,5 an | **8 k** |

**Lecture des profils** :
- **Profil en dents de scie** : chaque paiement de coupon fixe fait chuter la valeur du swap.
- **Profil en bosse** : la diffusion des taux fait monter l'exposition, puis l'amortissement des flux restants la fait redescendre.
- **La compensation agit davantage sur l'EE (−59 %) que sur le pic de PFE (−9 %).** Dans les scénarios extrêmes de hausse des taux, les swaps payeurs (70 M) dominent et le receveur (30 M) ne compense plus grand-chose.
- **Le collatéral réduit le pic de PFE de 87 %.** L'exposition résiduelle ne correspond plus qu'au risque sur 10 jours, ce qui en fait le levier principal.

---

## 5. CVA et DVA (`cvaSaccr.py`)

$$CVA = (1-R)\sum_i EE(t_i)\,P(0,t_i)\,[S(t_{i-1}) - S(t_i)], \quad S(t) = e^{-\lambda t}, \quad \lambda = \frac{s}{1-R}$$

La relation $\lambda = s/(1-R)$ est le *credit triangle*. Avec s = 120 pb et R = 40 %, on obtient λ = 2 % par an.

| Spread | 60 pb | 120 pb | 240 pb | 480 pb |
|---|---:|---:|---:|---:|
| CVA (compensée) | 36 k | 69 k | 127 k | 218 k |

La CVA est quasi linéaire en spread tant que les probabilités de défaut restent faibles. La concavité apparaît ensuite : la probabilité de survie s'effondre.

La **DVA** (risque de défaut propre à la banque, spread de 60 pb, exposition négative attendue) s'élève à 52 k, et la CVA nette de la DVA à 17 k.
La DVA est comptabilisée en IFRS 13, mais elle est **retirée des fonds propres prudentiels** (art. 33 CRR) : on ne crée pas de capital à partir de sa propre dégradation.

**Hypothèse d'indépendance** : on suppose l'exposition indépendante du défaut de la contrepartie, c'est-à-dire **sans wrong-way risk**. Pour une contrepartie dont la qualité de crédit se dégrade quand les taux baissent, la CVA serait sous-estimée (constat V-09).

---

## 6. SA-CCR comparé au modèle interne

**SA-CCR** (CRR2, art. 274-280), classe taux, une seule devise :

| Étape | Non margé | Margé |
|---|---:|---:|
| Notionnel ajusté, bucket 1-5 ans (receveur, δ = −1) | −133 M | −40 M (× MF 0,3) |
| Notionnel ajusté, bucket > 5 ans (payeurs, δ = +1) | +512 M | +153 M |
| Notionnel effectif (agrégation à 1,4) | 429 M | 129 M |
| AddOn = 0,5 % × notionnel effectif | 2,15 M | 0,64 M |
| Coût de remplacement (RC) | 0 | 0 |
| **EAD = 1,4 × (RC + multiplicateur × AddOn)** | **3,00 M** | **0,90 M** |

Le notionnel ajusté vaut $d = N \cdot SD$, avec la durée de supervision $SD = (1 - e^{-0{,}05\,M})/0{,}05$. Le facteur de maturité margé vaut MF = 1,5 √(10/250) = 0,3.

**Modèle interne** : EAD = 1,4 × EEPE, soit **0,46 M** non margé et **0,21 M** margé.

**SA-CCR est 6,6 fois plus conservateur** en non margé. Trois raisons :
1. L'AddOn est calibré pour un portefeuille quelconque, avec un facteur de supervision de 0,5 % et des corrélations fixes.
2. Le multiplicateur ne reconnaît pas l'absence de valeur de marché à l'origine.
3. L'EEPE ne regarde que la première année, où des swaps au pair exposent peu.

C'est l'argument économique en faveur d'une homologation en modèle interne (IMM) pour les grandes salles. Ce bénéfice est toutefois limité depuis Bâle III final, l'output floor plafonne ce bénéfice à 72,5 % de l'approche standard.
