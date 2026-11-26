"""Étape 1. Données et chronologie du portefeuille.

Le jeu German Credit ne contient ni date ni recouvrement. On reconstitue une
chronologie simple et documentée :
- chaque crédit reçoit une date d'octroi (2016-2024) et une échéance (octroi + durée) ;
- un « mauvais » crédit fait défaut à une date tirée entre 3 mois après l'octroi
  et son échéance ; si cette date est postérieure à l'arrêté (31/12/2025), le défaut
  n'est pas encore observé : le crédit est sain dans le portefeuille vivant.
Deux mesures du taux de défaut en découlent (voir calibration.py) :
- les COHORTES ANNUELLES : population saine au 1er janvier, défaut dans l'année ;
- le TAUX À L'OCTROI : défaut dans les 12 mois suivant l'octroi (contrôle).
"""

import numpy as np
import pandas as pd
from ..common import config
from ..common.dataQuality import DataQualityReport
from ..common.logger import getLogger

log = getLogger("credit.data")

renameMap = {
    "Age": "age",
    "Sex": "sex",
    "Job": "job",
    "Housing": "housing",
    "Saving accounts": "savings",
    "Checking account": "checking",
    "Credit amount": "amount",
    "Duration": "duration",
    "Purpose": "purpose",
    "Risk": "risk",
}


def load():
    df = pd.read_excel(config.dataDir / "credit" / "germanCreditData.xlsx").rename(columns=renameMap)
    # « NaN » = pas de compte de ce type : c'est une information, pas une donnée manquante
    df["savings"] = df["savings"].fillna("none")
    df["checking"] = df["checking"].fillna("none")
    df["default"] = (df["risk"] == "bad").astype(int)
    df.insert(0, "id", [f"C{i:05d}" for i in range(1, len(df) + 1)])
    dq = DataQualityReport()
    dq.checkUnique(df, "crédit", "id")
    dq.checkCompleteness(df, "crédit", ["age", "amount", "duration", "housing", "purpose", "risk"])
    dq.checkRange(df["age"], "crédit", "age", 18, 100)
    dq.checkRange(df["amount"], "crédit", "amount", 1)
    dq.checkRange(df["duration"], "crédit", "duration", 1, 120)
    dq.add(
        "crédit", "cible binaire good/bad", set(df["risk"].unique()) <= {"good", "bad"}, str(sorted(df["risk"].unique())), True
    )
    dq.add(
        "crédit", "taux de défaut plausible (1-50 %)", 0.01 <= df["default"].mean() <= 0.5, f"{df['default'].mean():.1%}", False
    )
    dq.finalize("creditDataQuality")
    log.info(f"{len(df)} crédits chargés, taux de mauvais payeurs {df['default'].mean():.1%}")
    return df


def addChronology(df, seed=config.seed):
    rng = np.random.default_rng(seed)
    obs = pd.Timestamp(config.observationDate)
    y0, y1 = config.vintageYears
    years = np.arange(y0, y1 + 1)
    w = np.linspace(0.7, 1.6, len(years))
    w /= w.sum()  # production croissante
    vint = rng.choice(years, size=len(df), p=w)
    orig = pd.to_datetime(vint.astype(str) + "-01-01") + pd.to_timedelta(rng.integers(0, 365, len(df)), "D")
    df = df.copy()
    df["vintage"] = vint
    df["origination"] = orig
    df["maturity"] = orig + pd.to_timedelta((df["duration"] * 30.44).round(), "D")
    # date de défaut des mauvais payeurs : uniforme entre octroi + 3 mois et l'échéance
    start = df["origination"] + pd.Timedelta(days=91)
    span = (df["maturity"] - start).dt.days.clip(lower=1)
    dd = start + pd.to_timedelta((rng.random(len(df)) * span).round(), "D")
    df["defaultDate"] = dd.where(df["default"] == 1)
    # un « mauvais » crédit octroyé trop récemment n'a pas encore fait défaut à l'arrêté
    df.loc[df["defaultDate"] > obs, "defaultDate"] = pd.NaT
    df["defaultObserved"] = df["defaultDate"].notna().astype(int)
    df["default12mFromOrigination"] = ((df["defaultDate"] - df["origination"]).dt.days <= 365).fillna(False).astype(int)
    df["status"] = np.where(df["defaultObserved"] == 1, "défaut", np.where(df["maturity"] <= obs, "échu", "en cours"))
    return df


def cohorts(df):
    """Une ligne par (crédit, année de cohorte) : sain et en vie au 1er janvier, défaut dans l'année ?
    Règles : on exclut les crédits octroyés après le 1er janvier, échus avant, ou déjà en défaut.
    Un crédit qui arrive à échéance en cours d'année sans défaut compte comme non-défaut
    (choix conservateur et standard : il était exposé au risque)."""
    rows = []
    y0, y1 = config.cohortYears
    for y in range(y0, y1 + 1):
        start, end = pd.Timestamp(f"{y}-01-01"), pd.Timestamp(f"{y}-12-31")
        alive = (df["origination"] < start) & (df["maturity"] >= start) & ~(df["defaultDate"] < start)
        sub = df.loc[alive, ["id"]].copy()
        sub["cohort"] = y
        sub["defaultInYear"] = ((df.loc[alive, "defaultDate"] >= start) & (df.loc[alive, "defaultDate"] <= end)).astype(int)
        rows.append(sub)
    return pd.concat(rows, ignore_index=True)
