"""Étape 1. Données de marché et P&L du portefeuille.

Portefeuille de négociation en USD (positions en valeur, signe = sens) :
or (XAUUSD), Brent, EURUSD, GBPUSD (vendeur), USDJPY.
Le WTI est écarté : son prix négatif du 20/04/2020 rend les rendements inexploitables
(choix documenté plutôt que bricolage de la série).

P&L quotidien en USD, réévaluation complète :
- actif coté en USD (or, Brent, EURUSD, GBPUSD) : P&L = position × (P_t / P_{t−1} − 1) ;
- USDJPY (prix = JPY par USD, position longue USD contre JPY) : P&L = position × (1 − P_{t−1} / P_t),
  car le gain est réalisé en JPY puis converti en USD.
"""

import pandas as pd
from ..common import config
from ..common.dataQuality import DataQualityReport
from ..common.logger import getLogger

log = getLogger("market.data")


def loadPrices():
    d = config.dataDir / "market"
    gold = pd.read_csv(d / "xauusdDaily.csv", parse_dates=["date"]).set_index("date")["XAUUSD"]
    brent = pd.read_csv(d / "brentDaily.csv", parse_dates=["date"]).set_index("date")["BRENT"]
    fx = pd.read_csv(d / "fxDailyPerUsd.csv", parse_dates=["date"]).set_index("date")
    prices = pd.DataFrame(
        {
            "XAUUSD": gold,
            "BRENT": brent,
            "EURUSD": 1 / fx["EUR_per_USD"],
            "GBPUSD": 1 / fx["GBP_per_USD"],
            "USDJPY": fx["JPY_per_USD"],
        }
    )
    prices = prices.loc[config.marketStart : config.marketEnd]
    # calendrier commun : jours où l'or est coté ; les autres séries sont reportées au plus d'un jour ouvré
    prices = prices.ffill(limit=1).dropna()
    prices = prices[~prices.index.duplicated()]

    dq = DataQualityReport()
    dq.checkCompleteness(prices, "marché", list(prices.columns))
    for c in prices:
        dq.checkRange(prices[c], "marché", c, low=1e-9)
        dq.checkJumps(prices[c], "marché", c)
    dq.checkFreshness(prices.index.max(), "marché", config.marketEnd, maxDays=10)
    dq.add("marché", "profondeur d'historique", len(prices) > 5 * config.varWindow, f"{len(prices)} jours", True)
    dq.finalize("marketDataQuality")
    log.info(f"Prix chargés : {prices.index.min().date()} → {prices.index.max().date()}, {len(prices)} jours")
    return prices


def returnsAndPnl(prices):
    rel = prices / prices.shift(1)
    factorReturns = rel - 1
    factorReturns["USDJPY"] = 1 - 1 / rel["USDJPY"]  # rendement en USD d'une position longue USDJPY
    factorReturns = factorReturns.dropna()
    pos = pd.Series(config.positionsUsd)
    pnl = factorReturns[pos.index] * pos
    pnl["portefeuille"] = pnl.sum(axis=1)
    return factorReturns[pos.index], pnl
