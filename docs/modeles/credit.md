# Dossier de modélisation : Risque de crédit

Portefeuille de prêts à la consommation · Approche IRB avancée (retail) · IFRS 9 · Stress test
Code : `src/riskbank/credit/` · Paramètres : `common/config.py` · Résultats : `outputs/tables/credit*.csv`

---

## 1. Objet et usage du modèle

| Usage | Paramètre | Exigence |
|---|---|---|
| Octroi (décision accepter / refuser) | score | pouvoir discriminant, stabilité |
| Fonds propres (pilier 1) | PD, LGD, EAD réglementaires | PD de long terme + marge de prudence, LGD downturn, planchers CRR3 |
| Dépréciation comptable | PD point-in-time, LGD, EAD | estimation **non biaisée**, prospective, pondérée par scénarios (IFRS 9 § 5.5.17) |
| Stress test, appétence au risque | PD conditionnelle à un choc macro | cohérence avec les scénarios du comité |

Un même score alimente trois PD distinctes. La PD réglementaire intègre la moyenne de long terme, la marge de prudence et le plancher. La PD IFRS 9 est une meilleure estimation conditionnelle à la conjoncture. La PD de stress est conditionnelle à un scénario défavorable.

---

## 2. Données

### 2.1 Source
German Credit (UCI, Hofmann 1994), version à 10 variables : âge, sexe, catégorie d'emploi, logement, épargne, compte courant, montant, durée (mois), objet, cible bon/mauvais. On compte **1 000 dossiers et 300 mauvais payeurs (30 %)**.
La base est publique, sous licence CC BY 4.0, et c'est une référence académique. Son taux de défaut est celui d'un portefeuille *subprime*.

### 2.2 Ce qui est simulé, et pourquoi

Le jeu public ne contient **ni date, ni recouvrement, ni comportement après l'octroi**. Pour construire une chaîne réaliste, on reconstitue ces éléments par des tirages aléatoires (graine 2026), sans toucher à la cible :

| Élément | Règle de simulation | Fichier |
|---|---|---|
| Date d'octroi | millésime 2016-2025, avec une production croissante (poids de 0,7 à 1,6), puis un jour uniforme dans l'année | `data.py` |
| Échéance | octroi + durée × 30,44 jours | `data.py` |
| Date de défaut (mauvais payeurs) | uniforme entre l'octroi + 3 mois et l'échéance ; si elle tombe **après le 31/12/2025**, le défaut n'est pas encore observé et le crédit est sain dans le portefeuille vivant | `data.py` |
| Recouvrements | taux brut Beta(5,4) pour les propriétaires et Beta(2,5) pour les autres ; durée de 6 à 36 mois | `lgdEad.py` |
| Note actuelle et retard | les futurs défauts se dégradent de 2 ou 3 grades, la moitié d'entre eux est en retard de plus de 30 jours ; pour les autres, une migration de ±1 grade | `ifrs9.py` |

### 2.3 Contrôles qualité (`outputs/tables/creditDataQuality.csv`)
Les contrôles portent sur :
- l'unicité des identifiants et la complétude des variables clés ;
- les bornes : âge entre 18 et 100 ans, montant > 0, durée entre 1 et 120 mois ;
- une cible binaire et un taux de défaut plausible.

Les douze contrôles sont au vert. « Pas d'épargne » et « pas de compte courant » sont des **modalités** (`none`) et non des valeurs manquantes : l'absence de compte est une information.

### 2.4 Échantillons

| Échantillon | Définition | Effectif | Taux de mauvais |
|---|---|---:|---:|
| Développement | 70 % aléatoire des millésimes 2016-2022 | 399 | 33,1 % |
| Test | 30 % complémentaire | 189 | 25,4 % |
| Hors-temps (OOT) | millésimes 2023-2025 | 412 | 29,1 % |

---

## 3. Grille de score (`scorecard.py`)

### 3.1 Discrétisation
- Les variables continues sont découpées selon des bornes métier fixes :
  - âge : 25 / 30 / 35 / 45 ans ;
  - montant : 1 500 / 2 500 / 4 000 / 7 000 ;
  - durée : 12 / 18 / 24 / 36 mois.
- Pour les variables qualitatives, les modalités de moins de 5 % sont regroupées dans « autres ».

Pourquoi discrétiser ?
- On capte les relations non linéaires, par exemple un risque en U selon l'âge.
- Le modèle devient robuste aux valeurs extrêmes.
- La grille devient lisible par le métier : chaque modalité vaut un nombre de points.

### 3.2 Weight of Evidence et Information Value

$$\text{WoE}_k = \ln\frac{\%\text{bons}_k}{\%\text{mauvais}_k}, \qquad \text{IV} = \sum_k (\%\text{bons}_k - \%\text{mauvais}_k)\,\text{WoE}_k$$

Une correction de +0,5 est ajoutée aux effectifs pour éviter ln 0. Repères usuels de l'IV : < 0,02 inutile, 0,02-0,1 faible, 0,1-0,3 moyen, > 0,3 fort.

| Variable | IV | Retenue |
|---|---:|:---:|
| Compte courant | 0,84 | Oui |
| Durée | 0,49 | Oui |
| Montant | 0,29 | Oui |
| Logement | 0,15 | Non (non significative en présence des autres) |
| Épargne | 0,15 | Oui |
| Objet | 0,09 | Non (p > 10 %) |
| Emploi | 0,05 | Non (p > 10 %) |
| Âge | 0,05 | Oui |
| Sexe | | **exclu par principe** (non-discrimination) |

L'IV du compte courant dépasse 0,5. Ce niveau a conduit à vérifier l'absence de fuite d'information : la variable est disponible à la date d'octroi. La modalité « pas de compte courant » est la **moins** risquée (9,6 % de mauvais payeurs), particularité connue de cette base, généralement attribuée à des clients bancarisés dans un autre établissement.

### 3.3 Régression logistique

$$\ln\frac{PD}{1-PD} = \alpha + \sum_j \beta_j\,\text{WoE}_j$$

Sur des WoE, tous les $\beta_j$ doivent être **négatifs** : un WoE élevé signale un bon risque, donc une PD plus faible.
La sélection retire pas à pas, d'abord toute variable de signe positif, puis la variable dont la p-valeur est la plus élevée au-dessus de 10 %.

| Variable | β | Écart-type | p-valeur |
|---|---:|---:|---:|
| Constante | −0,74 | 0,13 | < 0,001 |
| Compte courant | −1,00 | 0,15 | < 0,001 |
| Durée | −0,78 | 0,22 | < 0,001 |
| Montant | −0,65 | 0,29 | 0,023 |
| Épargne | −0,74 | 0,36 | 0,042 |
| Âge | −1,34 | 0,57 | 0,018 |

### 3.4 Mise à l'échelle du score

$$\text{Score} = \text{offset} + \text{facteur}\cdot\ln\frac{1-PD}{PD}, \quad \text{facteur} = \frac{PDO}{\ln 2}, \quad \text{offset} = 600 - \text{facteur}\cdot\ln 20$$

Ainsi, 600 points correspondent à une cote de 20 bons pour 1 mauvais, et chaque tranche de +20 points (PDO) double la cote.
Les points de chaque modalité sont dans `creditScorecardPoints.csv`. Par exemple, pour le compte courant : « aucun » vaut 150 points et « faible » 86 points.

---

## 4. Échelle de notation et calibration de la PD (`calibration.py`)

### 4.1 Grades
Les 5 classes sont définies par les quintiles du score de l'échantillon de développement ; les bornes sont ensuite figées.
Le grade 1 correspond au meilleur risque. La monotonie de la PD par grade est vérifiée automatiquement.

### 4.2 PD de long terme par cohortes annuelles (méthode retenue)

Pour chaque année $y$ de 2018 à 2025 :
- **population** : crédits octroyés avant le 1er janvier $y$, non échus et non en défaut à cette date ;
- **événement** : défaut entre le 1er janvier et le 31 décembre $y$.

$$DR_{g,y} = \frac{\#\text{défauts}_{g,y}}{\#\text{sains au }1^{er}\text{ janvier}_{g,y}}, \qquad PD^{LRA}_g = \frac{1}{8}\sum_{y=2018}^{2025} DR_{g,y}$$

Il s'agit d'une moyenne **simple** des taux annuels, et non d'une moyenne pondérée par les effectifs : chaque année de la conjoncture pèse autant, c'est l'esprit de la moyenne de long terme (art. 180 CRR).

### 4.3 Mesure de contrôle : défaut dans les 12 mois suivant l'octroi
Cette mesure donne la même PD pour les grades 1 à 4, mais **sous-estime fortement le grade 5** (19 % contre 31 %).
Le grade 5 contient les crédits longs, dont les défauts surviennent tard : la fenêtre de 12 mois après l'octroi ne les voit pas.
C'est l'argument qui justifie de calibrer sur les cohortes.

### 4.4 Marge de prudence (EBA GL/2017/16, § 36-57)

| Catégorie | Origine | Quantification |
|---|---|---|
| A : déficiences de données | chronologie reconstituée | +10 % relatif |
| B : changements de méthode | sans objet (premier modèle) | 0 |
| C : erreur d'estimation | taille finie des échantillons | borne haute de Wilson à 90 % moins le taux observé |

$$PD^{reg}_g = \max\Big(0{,}05\,\%,\ (PD^{LRA}_g + MoC^C_g)\times(1 + MoC^A)\Big)$$

Une dernière étape garantit une PD croissante d'un grade à l'autre.

| Grade | Observations | Défauts | PD LRA | Contrôle à l'octroi | MoC C | **PD réglementaire** |
|---:|---:|---:|---:|---:|---:|---:|
| 1 | 192 | 7 | 4,5 % | 4,6 % | 2,2 pts | **7,4 %** |
| 2 | 234 | 20 | 8,2 % | 9,9 % | 2,6 pts | **11,9 %** |
| 3 | 191 | 31 | 17,5 % | 16,3 % | 3,7 pts | **23,3 %** |
| 4 | 195 | 49 | 23,1 % | 27,2 % | 4,2 pts | **30,0 %** |
| 5 | 278 | 84 | 31,2 % | 19,0 % | 3,6 pts | **38,3 %** |

---

## 5. LGD et EAD (`lgdEad.py`)

### 5.1 EAD
Les crédits sont amortissables et l'encours décroît linéairement : $EAD = \text{montant}\times\frac{\text{durée restante}}{\text{durée}}$.
Le jeu ne contient pas de hors-bilan : le CCF ne s'applique pas. Pour un crédit renouvelable, on aurait $EAD = \text{tiré} + CCF\times\text{non tiré}$.

### 5.2 LGD « workout »

$$LGD_i = 1 - \frac{\sum_t R_{i,t}\,(1+r)^{-t}}{EAD_i} + \text{coûts}$$

On prend un taux d'actualisation de 5 % et des coûts de recouvrement de 5 % de l'EAD. La LGD de long terme est la moyenne **pondérée par l'EAD** au sein de chaque segment (art. 181 CRR).

| Segment | Défauts | LGD long terme | LGD downturn (+8 pts) | **LGD réglementaire** | LGD IFRS 9 |
|---|---:|---:|---:|---:|---:|
| Propriétaire | 154 | 54,0 % | 62,0 % | **62,0 %** | 54,0 % |
| Locataire / logé gratuitement | 99 | 79,4 % | 87,4 % | **87,4 %** | 79,4 % |

Le plancher de LGD de 30 % pour le retail non garanti (CRR3) n'est pas actif ici.

---

## 6. Fonds propres (`capital.py`)

Formule IRB pour la catégorie « autres expositions retail » (art. 154 CRR) :

$$R = 0{,}03\,\frac{1-e^{-35\,PD}}{1-e^{-35}} + 0{,}16\Big(1-\frac{1-e^{-35\,PD}}{1-e^{-35}}\Big)$$

$$K = LGD\Big[\Phi\Big(\frac{\Phi^{-1}(PD) + \sqrt{R}\,\Phi^{-1}(0{,}999)}{\sqrt{1-R}}\Big) - PD\Big], \qquad RWA = 12{,}5\,K\,EAD$$

Il n'y a pas d'ajustement de maturité en retail. K couvre la **perte inattendue** à 99,9 % ; la **perte attendue** $EL = PD\cdot LGD\cdot EAD$ est couverte par les provisions.

| Grade | EAD saine | RWA / EAD | EL |
|---:|---:|---:|---:|
| 1 | 37 k | 103 % | 1,8 k |
| 2 | 81 k | 113 % | 6,2 k |
| 3 | 95 k | 167 % | 15,6 k |
| 4 | 72 k | 177 % | 15,0 k |
| 5 | 216 k | 194 % | 60,6 k |
| **Total** | **502 k** | **167 %** | **99 k** |

À titre de comparaison, la pondération en approche standard est de 75 % pour le retail. Le résultat est cohérent avec un portefeuille dont la PD moyenne dépasse 20 %.

**Comparaison provisions / EL réglementaire** : l'EL réglementaire, sains et défauts confondus, s'élève à 198 k, pour 167 k de provisions IFRS 9.
Le *shortfall* de 31 k est déduit des fonds propres CET1 (art. 36 et 159 CRR).

---

## 7. IFRS 9 (`ifrs9.py`)

### 7.1 PD point-in-time

Le modèle à un facteur de Vasicek, avec $\rho = 15\,\%$, conditionne la PD au facteur systémique $Z$ :

$$PD(Z) = \Phi\Big(\frac{\Phi^{-1}(PD) - \sqrt{\rho}\,Z}{\sqrt{1-\rho}}\Big)$$

Le point de départ est la **PD meilleure estimation** (moyenne de long terme, sans marge de prudence ni plancher). Trois scénarios sont pondérés :

| Scénario | Z | Poids |
|---|---:|---:|
| Favorable | +0,8 | 20 % |
| Central | 0 | 55 % |
| Adverse | −1,5 | 25 % |

La perte attendue pondérée par les scénarios **dépasse** la perte du scénario central, car la PD est une fonction convexe de Z. C'est le biais de non-linéarité qu'IFRS 9 impose de capter (§ B5.5.42).

### 7.2 Staging
| Stage | Critère | Horizon d'ECL |
|---|---|---|
| 1 | aucun des critères ci-dessous | 12 mois |
| 2 | PD à vie actuelle ≥ 2 × PD à vie à l'octroi **et** hausse ≥ 5 points ; ou retard de plus de 30 jours (présomption réfragable) | maturité |
| 3 | en défaut (présomption de défaut à 90 jours) | maturité, LGD × EAD |

### 7.3 Calcul

$$ECL = \sum_{k=1}^{K} \underbrace{S_{k-1}\big(1-(1-PD_{12})^{\Delta_k}\big)}_{\text{PD marginale}}\times LGD\times EAD_k\times(1+TIE)^{-(k-0{,}5)}$$

| Stage | Nombre | EAD | ECL | Couverture |
|---:|---:|---:|---:|---:|
| 1 | 179 | 416 k | 55 k | 13 % |
| 2 | 28 | 86 k | 24 k | 28 % |
| 3 | 83 | 131 k | 88 k | 68 % |

La progression des taux de couverture entre stages (13 % → 28 % → 68 %) est la signature attendue d'un staging cohérent.

---

## 8. Stress test et stress inversé (`stress.py`)

Le choc uniforme sur Z est appliqué à la PD réglementaire, avec la LGD downturn :

| Scénario | Z | PD moyenne | Perte à 1 an | Perte / EAD | RWA |
|---|---:|---:|---:|---:|---:|
| Central | 0 | 26 % | 94 k | 18,8 % | 823 k |
| Adverse | −2 | 56 % | 198 k | 39,5 % | 797 k |
| Sévère | −3 | 70 % | 249 k | 49,6 % | 636 k |

Les RWA diminuent dans le scénario sévère. Au-delà d'une PD d'environ 40 % (maximum de K en retail « autres »), K diminue quand la PD augmente : la perte devient *attendue* (EL) plutôt qu'*inattendue* (K). Le besoin total EL + K, lui, continue d'augmenter.

**Stress inversé** : on cherche le Z tel que la perte stressée égale EL + 8 % × RWA, c'est-à-dire l'épuisement des provisions et des fonds propres alloués.
La méthode de Brent donne **Z\* = −1,41**, soit une probabilité de 8 % par an, ou environ une fois tous les 12 ans. Le niveau de capitalisation alloué à ce portefeuille est donc **insuffisant** au regard de son risque. Ce message va au comité.

---

## 9. Validation (`validation.py`)

| Échantillon | Effectif | AUC | Gini | KS |
|---|---:|---:|---:|---:|
| Développement | 399 | 0,81 | 63 % | 51 % |
| Test | 189 | 0,68 | 36 % | 30 % |
| **Hors-temps** | 412 | 0,74 | **47 %** | 41 % |
| **Validation croisée (5 plis)** | 588 | 0,75 | **50 % ± 8** | |

Lecture :
- L'écart entre développement et test est du **sur-apprentissage d'un petit échantillon**.
- La validation croisée et le hors-temps concordent autour de 47-50 % : c'est la performance réelle.
- Pour des scores de crédit à la consommation, un Gini de 40-60 % est usuel.

**Calibration** : le test binomial par grade est accepté. Il s'agit d'un test en échantillon, la PD ayant été calibrée sur ces mêmes cohortes ; il devra être répété sur les futures cohortes (backtesting annuel).
Hosmer-Lemeshow : p = 0,95.

**Stabilité** : PSI = 0,024 entre le développement et le hors-temps (< 0,10 : stable).

---

## 10. Limites et améliorations

Voir le [rapport de validation](../validation/rapportValidation.md), constats V-01 à V-06.
