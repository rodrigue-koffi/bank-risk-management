"""Étape 4. EAD et LGD.

EAD : prêts amortissables, encours linéaire = montant × durée restante / durée.
      Pas de hors-bilan dans le jeu de données : CCF non applicable (documenté).
LGD « workout » sur les défauts observés (recouvrements simulés) :
      LGD = 1 − Σ récupérations actualisées / EAD au défaut + coûts de recouvrement.
      Segmentation : propriétaire (garantie implicite, meilleur recouvrement) / autres.
LGD réglementaire = max(plancher 30 %, LGD long terme + add-on downturn de 8 points).
LGD IFRS 9 = LGD long terme, sans downturn ni plancher (estimation la plus probable).
"""

import numpy as np
import pandas as pd
from ..common import config


def ead(df):
    obs = pd.Timestamp(config.observationDate)
    ref = df["defaultDate"].fillna(obs)
    elapsed = ((ref - df["origination"]).dt.days / 30.44).clip(lower=0)
    remaining = (df["duration"] - elapsed).clip(lower=0)
    return df["amount"] * remaining / df["duration"]


def simulateRecoveries(df, seed=config.seed):
    rng = np.random.default_rng(seed + 1)
    d = df[df["defaultObserved"] == 1].copy()
    own = d["housing"] == "own"
    # taux de récupération brut : Beta, meilleur pour les propriétaires
    rr = np.where(own, rng.beta(5, 4, len(d)), rng.beta(2, 5, len(d)))
    months = rng.integers(6, 36, len(d))  # durée du recouvrement
    pv = rr / (1 + config.recoveryDiscountRate) ** (months / 12)
    d["recoveryRate"] = rr
    d["workoutMonths"] = months
    d["lgdWorkout"] = (1 - pv + config.workoutCost).clip(0, 1)
    d["segment"] = np.where(own, "propriétaire", "locataire / gratuit")
    return d


def lgdTable(rec, eadAtDefault):
    rec = rec.assign(ead=eadAtDefault.loc[rec.index])
    g = rec.groupby("segment").apply(
        lambda x: pd.Series(
            {
                "nDefauts": len(x),
                "lgdLongTerme": np.average(x["lgdWorkout"], weights=x["ead"].clip(lower=1)),
                "lgdMoyenneSimple": x["lgdWorkout"].mean(),
            }
        ),
        include_groups=False,
    )
    g["lgdDownturn"] = g["lgdLongTerme"] + config.lgdDownturnAddon
    g["lgdReglementaire"] = g["lgdDownturn"].clip(lower=config.lgdFloorUnsecured)
    g["lgdIfrs9"] = g["lgdLongTerme"]
    return g.reset_index()
