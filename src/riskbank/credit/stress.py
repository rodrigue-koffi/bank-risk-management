"""Étape 7. Stress test crédit et stress test inversé.

Choc macro uniforme Z (Vasicek) appliqué aux PD 12 mois des encours sains :
- central Z = 0, adverse Z = −2 (≈ 1 an sur 40), sévère Z = −3 (≈ 1 sur 700).
On recalcule la perte attendue (PD stressée × LGD downturn × EAD), les RWA et le
coût du risque. Le stress inversé cherche le Z qui épuise EL + fonds propres (8 % RWA), par la méthode de Brent.
"""

import numpy as np
import pandas as pd
from scipy.optimize import brentq
from .ifrs9 import conditionalPd
from .capital import rwa
from ..common import config


def runStress(perf):
    rows = []
    for name, z in config.stressScenarios.items():
        pdS = conditionalPd(perf["pdReg"].values, z)
        loss = (pdS * perf["lgdReg"] * perf["ead"]).sum()
        r = rwa(pdS, perf["lgdReg"].values, perf["ead"].values).sum()
        rows.append(
            {
                "scenario": name,
                "Z": z,
                "pdMoyennePonderee": np.average(pdS, weights=perf["ead"]),
                "perteAttendue": loss,
                "coutDuRisquePct": 100 * loss / perf["ead"].sum(),
                "rwa": r,
            }
        )
    return pd.DataFrame(rows)


def reverseStress(perf):
    """Quel choc Z épuise exactement le capital ? Perte stressée = EL (couverte par les provisions)
    + exigence de fonds propres (8 % des RWA, couvre la perte inattendue)."""
    from scipy.stats import norm

    el = (perf["pdReg"] * perf["lgdReg"] * perf["ead"]).sum()
    budget = el + 0.08 * rwa(perf["pdReg"].values, perf["lgdReg"].values, perf["ead"].values).sum()

    def f(z):
        return (conditionalPd(perf["pdReg"].values, z) * perf["lgdReg"] * perf["ead"]).sum() - budget

    zStar = brentq(f, -10, 3)
    return {
        "budget": budget,
        "budgetPctEad": 100 * budget / perf["ead"].sum(),
        "zCritique": zStar,
        "probabiliteAnnuelle": norm.cdf(zStar),
        "periodeRetourAns": 1 / norm.cdf(zStar),
    }
