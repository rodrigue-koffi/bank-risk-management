"""Étape 4. VaR stressée, scénarios de stress et ES réglementaire FRTB.

- VaR stressée (Bâle 2.5) : VaR historique 99 % calculée sur la fenêtre de 250 jours la plus
  défavorable de l'historique pour le portefeuille ACTUEL (recherche glissante).
- Stress historiques : on rejoue sur le portefeuille actuel les variations de prix cumulées
  de périodes de crise réelles (choc à 10 jours ouvrés, pire fenêtre de la période).
- Stress hypothétiques : chocs instantanés définis par le risk management.
- ES FRTB (approche des modèles internes simplifiée) : ES 97,5 % à 10 jours, puis cascade des
  horizons de liquidité : ES = √( Σ_j ( ES_T(P, j) · √((LH_j − LH_{j−1}) / T) )² ),
  ES_T(P, j) = ES des facteurs de liquidité ≥ LH_j, T = 10 jours.
"""

import numpy as np
import pandas as pd
from ..common import config
from .var import historicalEs

historicalScenarios = {
    "Chute du pétrole 2015-16": ("2015-11-01", "2016-02-15"),
    "Brexit (juin 2016)": ("2016-06-15", "2016-07-15"),
    "Covid (mars 2020)": ("2020-02-20", "2020-04-30"),
    "Invasion de l'Ukraine (2022)": ("2022-02-15", "2022-04-15"),
    "Dollar fort / taux (sept. 2022)": ("2022-08-15", "2022-10-31"),
}

hypotheticalScenarios = {  # chocs relatifs sur les prix
    "Or −15 %": {"XAUUSD": -0.15},
    "Pétrole −35 %": {"BRENT": -0.35},
    "Dollar +8 % contre toutes devises": {"EURUSD": -0.08, "GBPUSD": -0.08, "USDJPY": 0.08, "XAUUSD": -0.04},
    "Fuite vers la qualité (or +10 %, yen +10 %, pétrole −25 %)": {"XAUUSD": 0.10, "USDJPY": -0.10, "BRENT": -0.25},
    "Choc combiné sévère": {"XAUUSD": -0.15, "BRENT": -0.35, "EURUSD": -0.08, "GBPUSD": 0.05, "USDJPY": -0.10},
}


def stressedVar(pnlPortfolio):
    roll = pnlPortfolio.rolling(config.varWindow).quantile(1 - config.varLevel).mul(-1)
    end = roll.idxmax()
    start = pnlPortfolio.index[pnlPortfolio.index.get_loc(end) - config.varWindow + 1]
    return {"sVar": roll.max(), "debut": start, "fin": end, "rollingVar": roll}


def priceShockPnl(shocks, positions):
    """P&L d'un choc relatif de prix ; pour USDJPY la position gagne 1 − 1/(1+choc)."""
    total = {}
    for k, pos in positions.items():
        s = shocks.get(k, 0.0)
        total[k] = pos * ((1 - 1 / (1 + s)) if k == "USDJPY" else s)
    return pd.Series(total)


def historicalStress(prices, positions, horizon=10):
    rows = []
    for name, (a, b) in historicalScenarios.items():
        p = prices.loc[a:b]
        best = None
        for i in range(len(p) - horizon):
            shocks = (p.iloc[i + horizon] / p.iloc[i] - 1).to_dict()
            pnl = priceShockPnl(shocks, positions)
            if best is None or pnl.sum() < best[0].sum():
                best = (pnl, p.index[i], p.index[i + horizon])
        rows.append(
            {
                "scenario": name,
                "type": "historique",
                "debut": best[1].date(),
                "fin": best[2].date(),
                **best[0].to_dict(),
                "total": best[0].sum(),
            }
        )
    return pd.DataFrame(rows)


def hypotheticalStress(positions):
    rows = []
    for name, shocks in hypotheticalScenarios.items():
        pnl = priceShockPnl(shocks, positions)
        rows.append({"scenario": name, "type": "hypothétique", **pnl.to_dict(), "total": pnl.sum()})
    return pd.DataFrame(rows)


def frtbEs(factorReturns, positions, stressWindow, horizon=10):
    """ES 97,5 % 10 jours sur fenêtre stressée, chevauchement des rendements à 10 jours."""
    r = factorReturns.loc[stressWindow[0] : stressWindow[1]]
    r10 = (1 + r).rolling(horizon).apply(np.prod, raw=True).dropna() - 1
    lh = pd.Series(config.liqHorizons)
    levels = sorted(set(lh.values))
    total, prev, rows = 0.0, 0, []
    for lvl in levels:
        subset = lh[lh >= lvl].index
        pnl10 = (r10[subset] * positions[subset]).sum(axis=1)
        es = historicalEs(pnl10.values)
        scaled = es * np.sqrt((lvl - prev) / horizon)
        rows.append({"horizonLiquidite": lvl, "facteurs": ", ".join(subset), "es10j": es, "contribution": scaled})
        total += scaled**2
        prev = lvl
    return np.sqrt(total), pd.DataFrame(rows)
