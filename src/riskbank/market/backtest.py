"""Étape 3. Backtesting de la VaR 99 % (art. 366 CRR, FRTB).

- Exception : perte du jour > VaR calculée la veille (VaR « hors échantillon »).
- Kupiec (POF) : le nombre d'exceptions est-il compatible avec 1 % ? LR ~ χ²(1).
- Christoffersen : les exceptions sont-elles indépendantes (pas de grappes) ? LR ~ χ²(1).
- Feux de Bâle sur 250 jours : vert 0-4, orange 5-9, rouge ≥ 10 exceptions ; facteur
  multiplicateur 3 + add-on (0 ; 0,40 à 0,85 ; 1).
"""

import numpy as np
from scipy.stats import chi2

baselAddon = {0: 0, 1: 0, 2: 0, 3: 0, 4: 0, 5: 0.40, 6: 0.50, 7: 0.65, 8: 0.75, 9: 0.85}


def kupiec(exceptions, p=0.01):
    n, x = len(exceptions), int(np.sum(exceptions))
    pi = x / n
    if x == 0:
        lr = -2 * n * np.log(1 - p)
    else:
        lr = -2 * ((n - x) * np.log(1 - p) + x * np.log(p) - (n - x) * np.log(1 - pi) - x * np.log(pi))
    return {"n": n, "exceptions": x, "tauxObserve": pi, "lrKupiec": lr, "pValeurKupiec": 1 - chi2.cdf(lr, 1)}


def christoffersen(exceptions):
    e = np.asarray(exceptions).astype(int)
    a, b = e[:-1], e[1:]
    n00, n01 = np.sum((a == 0) & (b == 0)), np.sum((a == 0) & (b == 1))
    n10, n11 = np.sum((a == 1) & (b == 0)), np.sum((a == 1) & (b == 1))
    pi0 = n01 / max(n00 + n01, 1)
    pi1 = n11 / max(n10 + n11, 1)
    pi = (n01 + n11) / max(n00 + n01 + n10 + n11, 1)

    def ll(p, k0, k1):
        return (k0 * np.log(1 - p) if k0 and p < 1 else 0) + (k1 * np.log(p) if k1 and p > 0 else 0)

    lr = -2 * (ll(pi, n00 + n10, n01 + n11) - ll(pi0, n00, n01) - ll(pi1, n10, n11))
    return {"n11": int(n11), "lrIndependance": lr, "pValeurIndependance": 1 - chi2.cdf(lr, 1)}


def trafficLight(nExceptions250):
    zone = "vert" if nExceptions250 <= 4 else ("orange" if nExceptions250 <= 9 else "rouge")
    mult = 3 + baselAddon.get(nExceptions250, 1.0)
    return zone, mult
