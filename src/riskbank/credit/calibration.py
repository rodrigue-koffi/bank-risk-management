"""Étape 3. Classes de risque, PD long terme et marge de prudence.

1. Grades : 7 classes de score, bornes fixées sur l'échantillon de développement.
2. PD par grade, deux mesures :
   - PD « cohortes » (retenue) : moyenne, sur les cohortes annuelles 2018-2025, du taux
     de défaut à un an (crédits sains au 1er janvier, défaut dans l'année). C'est la
     moyenne de long terme (LRA) exigée par l'art. 180 CRR ;
   - PD « à l'octroi » (contrôle) : défaut dans les 12 mois suivant l'octroi.
3. Marge de prudence (EBA GL/2017/16) :
   - catégorie C (erreur d'estimation) : écart entre la borne haute de Wilson à 90 % et la PD ;
   - catégorie A (déficiences de données) : +10 % relatif, car la chronologie est reconstituée.
4. PD réglementaire = max(plancher 0,05 %, (LRA + MoC C) × (1 + MoC A)), rendue croissante par grade.
"""

import numpy as np
import pandas as pd
from scipy.stats import norm
from ..common import config


def gradeCuts(scoreTrain):
    qs = np.linspace(0, 1, config.nGrades + 1)[1:-1]
    return np.quantile(scoreTrain, qs)


def assignGrade(score, cuts):
    # grade 1 = meilleur risque (score le plus haut)
    return config.nGrades - np.searchsorted(cuts, score, side="right")


def wilsonUpper(k, n, conf):
    if n == 0:
        return np.nan
    z = norm.ppf(conf)
    p = k / n
    den = 1 + z**2 / n
    return (p + z**2 / (2 * n) + z * np.sqrt(p * (1 - p) / n + z**2 / (4 * n**2))) / den


def calibrate(df, coh):
    c = coh.merge(df[["id", "grade"]], on="id")
    annual = c.groupby(["grade", "cohort"]).agg(n=("defaultInYear", "size"), d=("defaultInYear", "sum")).reset_index()
    annual["dr"] = annual["d"] / annual["n"]
    pooled = c.groupby("grade").agg(nObs=("defaultInYear", "size"), nDef=("defaultInYear", "sum"))
    t = pd.DataFrame(index=range(1, config.nGrades + 1))
    t.index.name = "grade"
    t["pdCohortsLRA"] = annual.groupby("grade")["dr"].mean()
    t["nObs"] = pooled["nObs"]
    t["nDef"] = pooled["nDef"]
    orig = df.groupby("grade").agg(n=("default12mFromOrigination", "size"), d=("default12mFromOrigination", "sum"))
    t["pdOrigination12m"] = orig["d"] / orig["n"]
    t["wilsonUpper90"] = [wilsonUpper(t.loc[g, "nDef"], t.loc[g, "nObs"], config.mocConfidence) for g in t.index]
    t["mocC"] = (t["wilsonUpper90"] - t["nDef"] / t["nObs"]).clip(lower=0)
    t["pdBestEstimate"] = t["pdCohortsLRA"].clip(lower=config.pdFloor)
    raw = (t["pdCohortsLRA"] + t["mocC"]) * (1 + config.mocAddonA)
    t["pdRegulatory"] = np.maximum.accumulate(raw.clip(lower=config.pdFloor).values)  # croissante par grade
    t["pdBestEstimate"] = np.maximum.accumulate(t["pdBestEstimate"].values)
    return t.reset_index(), annual
