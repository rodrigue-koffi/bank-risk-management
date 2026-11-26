"""Étape 2. Grille de score : discrétisation, WoE / IV, régression logistique.

Méthode standard des grilles de score :
- discrétisation sur des bornes métier fixes pour les variables continues, regroupement des
  modalités rares (< 5 %) pour les qualitatives ;
- Weight of Evidence : WoE = ln(%bons / %mauvais) ; Information Value = Σ (%bons − %mauvais)·WoE ;
- sélection : IV ≥ 0,05, puis retrait pas à pas des variables de signe incohérent ou non
  significatives (p > 10 %) ;
- régression logistique sur les WoE : coefficients attendus NÉGATIFS (WoE élevé = bon risque) ;
- score = base + pdo/ln2 · ln(cote) : 600 points ⇔ cote 20:1, +20 points ⇔ cote doublée.
"""

import numpy as np
import pandas as pd
import statsmodels.api as sm
from ..common import config

numericBins = {"age": [0, 25, 30, 35, 45, 120], "amount": [0, 1500, 2500, 4000, 7000, 1e9], "duration": [0, 12, 18, 24, 36, 100]}
pMax = 0.10
# Le sexe est EXCLU : critère interdit en tarification/octroi (directive 2004/113/CE, arrêt Test-Achats).
categoricalVars = ["checking", "savings", "housing", "purpose", "job"]


def binVariables(df):
    out = pd.DataFrame(index=df.index)
    for v, edges in numericBins.items():
        out[v] = pd.cut(df[v], edges, right=True).astype(str)
    for v in categoricalVars:
        s = df[v].astype(str)
        freq = s.value_counts(normalize=True)
        out[v] = s.where(s.map(freq) >= 0.05, "autres")
    return out


def woeTable(binned, y):
    rows = []
    good, bad = (y == 0).sum(), (y == 1).sum()
    for v in binned.columns:
        t = pd.crosstab(binned[v], y)
        t.columns = ["good", "bad"]
        pg = (t["good"] + 0.5) / good  # correction +0,5 : pas de log(0)
        pb = (t["bad"] + 0.5) / bad
        woe = np.log(pg / pb)
        iv = (pg - pb) * woe
        for k in t.index:
            rows.append(
                dict(
                    variable=v,
                    bin=k,
                    n=int(t.loc[k].sum()),
                    bad=int(t.loc[k, "bad"]),
                    badRate=t.loc[k, "bad"] / t.loc[k].sum(),
                    woe=woe[k],
                    ivBin=iv[k],
                )
            )
    w = pd.DataFrame(rows)
    w["iv"] = w.groupby("variable")["ivBin"].transform("sum")
    return w


def applyWoe(binned, w):
    out = pd.DataFrame(index=binned.index)
    for v in binned.columns:
        m = w[w.variable == v].set_index("bin")["woe"]
        out[v] = binned[v].map(m).fillna(0.0)
    return out


def fit(df, trainMask):
    binned = binVariables(df)
    w = woeTable(binned[trainMask], df.loc[trainMask, "default"])
    iv = w.groupby("variable")["iv"].first().sort_values(ascending=False)
    keep = list(iv[iv >= config.ivMin].index)
    X = applyWoe(binned, w)[keep]
    model = sm.Logit(df.loc[trainMask, "default"], sm.add_constant(X[trainMask])).fit(disp=0)
    # retrait itératif des variables de signe incohérent (coefficient > 0 sur un WoE)
    # puis retrait pas à pas des variables non significatives (p-valeur > 10 %)
    while True:
        b, pv = model.params.drop("const"), model.pvalues.drop("const")
        if (b > 0).any():
            worst = b.idxmax()
        elif (pv > pMax).any():
            worst = pv.idxmax()
        else:
            break
        keep.remove(worst)
        model = sm.Logit(df.loc[trainMask, "default"], sm.add_constant(X.loc[trainMask, keep])).fit(disp=0)
    pdValue = model.predict(sm.add_constant(X[keep]))
    factor = config.scorePdo / np.log(2)
    offset = config.scoreBase - factor * np.log(config.scoreOdds)
    score = offset + factor * np.log((1 - pdValue) / pdValue)
    return dict(model=model, woe=w, iv=iv, keep=keep, X=X[keep], pdScore=pdValue, score=score)
