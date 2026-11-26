"""Étape 8. Validation du modèle (pouvoir discriminant, calibration, stabilité).

- Discrimination : AUC, Gini = 2·AUC − 1, KS ; sur développement, test et hors temps (OOT).
- Calibration : test binomial par grade (le nombre de défauts observés est-il compatible
  avec la PD ?) et test de Hosmer-Lemeshow simplifié.
- Stabilité : PSI des scores développement vs OOT (< 0,10 stable, 0,10-0,25 à surveiller, > 0,25 instable).
"""

import numpy as np
import pandas as pd
from scipy.stats import binom, chi2
from sklearn.metrics import roc_auc_score, roc_curve


def discrimination(y, s):
    auc = roc_auc_score(y, s)
    fpr, tpr, _ = roc_curve(y, s)
    return {"n": len(y), "tauxDefaut": float(np.mean(y)), "AUC": auc, "Gini": 2 * auc - 1, "KS": float(np.max(tpr - fpr))}


def binomialTest(calib, conf=0.95):
    t = calib[["grade", "nObs", "nDef", "pdBestEstimate", "pdRegulatory"]].copy()
    t["tauxObserve"] = t["nDef"] / t["nObs"]
    # p-value unilatérale : P(X ≥ nDef | PD) ; rejet si < 5 % (PD sous-estimée)
    t["pValeurBE"] = 1 - binom.cdf(t["nDef"] - 1, t["nObs"], t["pdBestEstimate"])
    t["pValeurReg"] = 1 - binom.cdf(t["nDef"] - 1, t["nObs"], t["pdRegulatory"])
    t["verdict"] = np.where(t["pValeurReg"] < 1 - conf, "PD réglementaire sous-estimée", "OK")
    return t


def hosmerLemeshow(calib):
    o, n, p = calib["nDef"], calib["nObs"], calib["pdBestEstimate"]
    stat = (((o - n * p) ** 2) / (n * p * (1 - p))).sum()
    dof = len(calib)
    return {"statHL": stat, "ddl": dof, "pValeur": 1 - chi2.cdf(stat, dof)}


def psi(expected, actual, bins):
    e = np.histogram(expected, bins)[0] / len(expected)
    a = np.histogram(actual, bins)[0] / len(actual)
    e, a = np.clip(e, 1e-4, None), np.clip(a, 1e-4, None)
    contrib = (a - e) * np.log(a / e)
    return float(contrib.sum()), pd.DataFrame({"bin": range(1, len(e) + 1), "dev": e, "oot": a, "contribution": contrib})
