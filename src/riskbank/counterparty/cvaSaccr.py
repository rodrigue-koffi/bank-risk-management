"""Étape 4. CVA et EAD réglementaire (SA-CCR vs méthode des modèles internes).

CVA unilatérale : CVA = (1 − R) · Σ_i EE(t_i)·P(0,t_i) · [S(t_{i−1}) − S(t_i)],
probabilité de survie S(t) = exp(−λt), intensité de défaut λ = spread CDS / (1 − R) (« credit triangle »).
DVA symétrique avec l'exposition négative et le spread propre de la banque.

SA-CCR (CRR2 art. 274-280, classe taux, une monnaie) :
  notionnel ajusté d = N·SD, SD = (e^{−0,05·S} − e^{−0,05·E}) / 0,05 ;
  delta +1 si la position gagne quand le facteur de risque monte (swap payeur), −1 sinon ;
  MF = 1 (non margé, échéance ≥ 1 an) ou 1,5·√(MPOR/250) (margé) ;
  buckets d'échéance < 1 an / 1-5 ans / > 5 ans, agrégation
  EN = √(D1² + D2² + D3² + 1,4·D1·D2 + 1,4·D2·D3 + 0,6·D1·D3) ; AddOn = 0,5 % · EN ;
  multiplicateur = min(1 ; 0,05 + 0,95·exp( (V − C) / (2·0,95·AddOn) )) ;
  RC = max(V − C, 0) ; EAD = 1,4·(RC + multiplicateur·AddOn).
Méthode des modèles internes : EAD = α·EEPE, α = 1,4.
"""

import numpy as np
from ..common import config


def cva(times, ee, curve, spread=config.cdsSpread, recovery=config.recoveryCva):
    lam = spread / (1 - recovery)
    surv = np.exp(-lam * times)
    dPd = np.r_[0, surv[:-1] - surv[1:]]
    return (1 - recovery) * np.sum(ee * curve.discount(times) * dPd)


def saccr(swaps, netValue, margined=False, collateral=0.0):
    buckets = np.zeros(3)
    for _name, direction, notional, maturity, _freq in swaps:
        sd = (1 - np.exp(-0.05 * maturity)) / 0.05
        mf = 1.5 * np.sqrt(config.mporDays / 250) if margined else 1.0
        b = 0 if maturity < 1 else (1 if maturity <= 5 else 2)
        buckets[b] += direction * notional * sd * mf
    d1, d2, d3 = buckets
    en = np.sqrt(d1**2 + d2**2 + d3**2 + 1.4 * d1 * d2 + 1.4 * d2 * d3 + 0.6 * d1 * d3)
    addOn = 0.005 * en
    vc = netValue - collateral
    mult = min(1.0, 0.05 + 0.95 * np.exp(vc / (2 * 0.95 * addOn)))
    rc = max(vc, 0.0)
    return {
        "bucketsD": buckets.tolist(),
        "notionnelEffectif": en,
        "addOn": addOn,
        "multiplicateur": mult,
        "rc": rc,
        "ead": 1.4 * (rc + mult * addOn),
    }
