"""Étape 5. Exigence en fonds propres IRB (retail, « autres expositions »), art. 154 CRR.

R = 0,03·(1 − e^{−35·PD})/(1 − e^{−35}) + 0,16·[1 − (1 − e^{−35·PD})/(1 − e^{−35})]
K = LGD · [ Φ( (Φ⁻¹(PD) + √R · Φ⁻¹(0,999)) / √(1 − R) ) − PD ]     (pas d'ajustement de maturité en retail)
RWA = 12,5 · K · EAD ;   perte attendue EL = PD · LGD · EAD.
Pour un défaut (PD = 100 %) : K = max(0, LGD downturn − meilleure estimation de la perte) ; ici 0 par simplicité.
"""

import numpy as np
from scipy.stats import norm


def retailCorrelation(pdValue):
    w = (1 - np.exp(-35 * pdValue)) / (1 - np.exp(-35))
    return 0.03 * w + 0.16 * (1 - w)


def capitalK(pdValue, lgd):
    pdValue = np.clip(pdValue, 1e-6, 0.999999)
    R = retailCorrelation(pdValue)
    return lgd * (norm.cdf((norm.ppf(pdValue) + np.sqrt(R) * norm.ppf(0.999)) / np.sqrt(1 - R)) - pdValue)


def rwa(pdValue, lgd, ead):
    return 12.5 * capitalK(pdValue, lgd) * ead
