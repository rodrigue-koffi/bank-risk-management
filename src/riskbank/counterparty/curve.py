"""Étape 1. Courbe des taux sans risque EIOPA (France) et volatilité historique des taux.

Les taux EIOPA sont des taux zéro-coupon en composition annuelle : P(0,T) = (1 + r_T)^(−T).
Interpolation monotone (PCHIP) des taux continus y(T) = ln(1 + r_T) entre les piliers 1-5-10-20-30 ans,
extrapolation plate hors bornes. Une interpolation linéaire des taux zéro donnerait des forwards
discontinus aux piliers (en dents de scie), ce qui fausserait θ(t) dans Hull-White.
Taux forward instantané f(0,t) = −∂ln P(0,t)/∂t par différence finie.
"""

import numpy as np
import pandas as pd
from scipy.interpolate import PchipInterpolator
from ..common import config
from ..common.dataQuality import DataQualityReport
from ..common.logger import getLogger

log = getLogger("counterparty.curve")
pillars = np.array([1, 5, 10, 20, 30], dtype=float)
rateColumns = ["rate_1y", "rate_5y", "rate_10y", "rate_20y", "rate_30y"]  # noms d'origine du fichier EIOPA


def loadHistory():
    h = pd.read_csv(config.dataDir / "rates" / "eiopaRfrFranceHistorique.csv", parse_dates=["reference_date"])
    h = h.rename(columns={"reference_date": "referenceDate"}).sort_values("referenceDate")
    dq = DataQualityReport()
    dq.checkCompleteness(h, "taux EIOPA", rateColumns)
    dq.checkUnique(h, "taux EIOPA", "referenceDate")
    for c in rateColumns:
        dq.checkRange(h[c], "taux EIOPA", c, low=-0.02, high=0.10)
    dq.finalize("ratesDataQuality")
    return h


class Curve:
    def __init__(self, zeroRates):
        self.continuous = np.log(1 + np.asarray(zeroRates, dtype=float))
        self.interpolator = PchipInterpolator(pillars, self.continuous, extrapolate=False)

    def zero(self, t):
        t = np.clip(np.asarray(t, dtype=float), pillars[0], pillars[-1])  # plat hors bornes
        return self.interpolator(t)

    def discount(self, t):
        t = np.asarray(t, dtype=float)
        return np.exp(-self.zero(t) * t)

    def forward(self, t, h=1e-4):
        t = np.asarray(t, dtype=float)
        return -(np.log(self.discount(t + h)) - np.log(self.discount(np.maximum(t - h, 0)))) / (t + h - np.maximum(t - h, 0))


def buildCurve():
    h = loadHistory()
    row = h.iloc[-1] if config.curveDate is None else h.set_index("referenceDate").loc[config.curveDate]
    curve = Curve(row[rateColumns].values)
    # σ Hull-White ≈ volatilité normale annualisée du taux court, proxy = taux 1 an (variations mensuelles)
    sigma = h["rate_1y"].diff().dropna().std() * np.sqrt(12)
    log.info(f"Courbe au {pd.Timestamp(row['referenceDate']).date()} ; σ normale du taux 1 an = {sigma * 1e4:.0f} pb/an")
    return curve, sigma, pd.Timestamp(row["referenceDate"]), h
