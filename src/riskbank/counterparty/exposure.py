"""Étape 3. Valorisation des swaps et profils d'exposition.

Swap de taux vanille, jambe fixe annuelle, jambe variable valorisée au pair aux dates de refixation :
  V_payeur(t) = N·[ (1 − P(t,T_n)) − K·Σ_{T_i > t} τ_i·P(t,T_i) ]   (coupon couru négligé, simplification documentée)
K = taux de swap au pair à l'origine (valeur nulle à la date de conclusion).

Mesures (Bâle, art. 272 CRR) :
  EE(t) = E[max(V(t), 0)] ; PFE_97,5(t) = quantile 97,5 % de max(V(t), 0) ;
  EPE = moyenne temporelle de EE sur 1 an ; EEE(t) = max_{s ≤ t} EE(s) ; EEPE = moyenne de EEE sur 1 an.
Compensation (netting) : exposition = max(Σ V_k, 0) au lieu de Σ max(V_k, 0).
Collatéral (CSA, seuil nul, appel quotidien) : la banque détient C = V(t) ; la contrepartie fait défaut et
la position est liquidée après la marge de sécurité (MPOR) δ = 10 jours ouvrés :
  exposition collatéralisée = max(V(t + δ) − V(t), 0).
"""

import numpy as np
from ..common import config


def parRate(curve, maturity, freq=1):
    pay = np.arange(1, int(maturity * freq) + 1) / freq
    return (1 - curve.discount(maturity)) / (np.sum(curve.discount(pay)) / freq)


def swapValue(model, t, r, notional, direction, maturity, fixed, freq=1):
    pay = np.arange(1, int(maturity * freq) + 1) / freq
    pay = pay[pay > t + 1e-9]
    if len(pay) == 0:
        return np.zeros(len(r))
    p = model.bond(t, pay, r)
    annuity = (p / freq).sum(axis=1)
    return direction * notional * ((1 - p[:, -1]) - fixed * annuity)


def simulateExposures(model, swaps, nSims=config.exposureSims, stepMonths=config.exposureStepMonths, seed=config.seed):
    horizon = max(s[3] for s in swaps)
    times = np.arange(0, horizon * 12 + 1, stepMonths) / 12
    x = model.simulateX(times, nSims, seed)
    rng = np.random.default_rng(seed + 7)
    delta = config.mporDays / 252
    fixedRates = [parRate(model.curve, s[3], s[4]) for s in swaps]
    values = np.zeros((len(swaps), nSims, len(times)))
    valuesMpor = np.zeros_like(values)
    for j, t in enumerate(times):
        r = x[:, j] + model.phi(t)
        xd = model.stepX(x[:, j], delta, rng.standard_normal(nSims))
        rd = xd + model.phi(t + delta)
        for k, (_name, direction, notional, maturity, freq) in enumerate(swaps):
            values[k, :, j] = swapValue(model, t, r, notional, direction, maturity, fixedRates[k], freq)
            valuesMpor[k, :, j] = swapValue(model, t + delta, rd, notional, direction, maturity, fixedRates[k], freq)
    return times, values, valuesMpor, fixedRates


def profiles(times, values, valuesMpor, level=config.pfeLevel):
    net = values.sum(axis=0)
    netMpor = valuesMpor.sum(axis=0)
    expoGross = np.maximum(values, 0).sum(axis=0)
    expoNet = np.maximum(net, 0)
    expoColl = np.maximum(netMpor - net, 0)
    out = {}
    for name, e in [("sansCompensation", expoGross), ("compensation", expoNet), ("compensationCollateral", expoColl)]:
        ee = e.mean(axis=0)
        pfe = np.quantile(e, level, axis=0)
        oneYear = times <= 1 + 1e-9
        eee = np.maximum.accumulate(ee)
        out[name] = {
            "ee": ee,
            "pfe": pfe,
            "epe": ee[oneYear].mean(),
            "eepe": eee[oneYear].mean(),
            "pfePic": pfe.max(),
            "tPic": times[pfe.argmax()],
        }
    out["ene"] = np.minimum(net, 0).mean(axis=0)  # exposition négative attendue (pour la DVA)
    out["netMean"] = net.mean(axis=0)
    return out
