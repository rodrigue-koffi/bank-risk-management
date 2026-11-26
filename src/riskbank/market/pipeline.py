"""Chaîne complète du risque de marché : données → VaR/ES → backtesting → stress → limites."""

import json
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from ..common import config
from ..common.io import saveFig, saveTable, saveJson, palette
from ..common.logger import getLogger
from scipy import stats
from . import data, var, backtest, stress

log = getLogger("market")


def rollingBacktest(factorReturns, pnl, positions, nDays=1000, garchRefit=20):
    """VaR de J calculée avec les données jusqu'à J−1, comparée au P&L de J."""
    port = pnl["portefeuille"]
    idx = port.index[-nDays:]
    rows, params, sig2 = [], None, None
    covPath = var.ewmaCovariancePath(factorReturns)
    for k, d in enumerate(idx):
        loc = port.index.get_loc(d)
        hist = port.iloc[loc - config.varWindow : loc]
        cov = covPath[factorReturns.index.get_loc(d) - 1]  # prévision faite la veille
        sigma = np.sqrt(positions.values @ cov @ positions.values)
        if k % garchRefit == 0:  # ré-estimation mensuelle, filtrage quotidien entre deux
            garchRes = var.garchVar(port.iloc[max(0, loc - 1000) : loc])
            params = garchRes["params"]
            sig2 = (garchRes["sigma"] / var.garchScale) ** 2
        else:
            sig2 = params["omega"] + params["alpha[1]"] * (port.iloc[loc - 1] / var.garchScale) ** 2 + params["beta[1]"] * sig2
        nu = params["nu"]
        qT = -stats.t.ppf(1 - config.varLevel, nu) * np.sqrt((nu - 2) / nu)
        rows.append(
            {
                "date": d,
                "pnl": port.iloc[loc],
                "varHistorique": var.historicalVar(hist.values),
                "varEwma": stats.norm.ppf(config.varLevel) * sigma,
                "varGarch": qT * np.sqrt(sig2) * var.garchScale,
            }
        )
    return pd.DataFrame(rows).set_index("date")


def run(verbose=True):
    prices = data.loadPrices()
    factorReturns, pnl = data.returnsAndPnl(prices)
    positions = pd.Series(config.positionsUsd)
    port = pnl["portefeuille"]
    asOf = port.index[-1]
    win = factorReturns.iloc[-config.varWindow :]
    pnlWin = port.iloc[-config.varWindow :]

    # --- VaR / ES à la date d'arrêté
    cov = var.ewmaCovariance(factorReturns)
    param = var.parametricVar(cov, positions)
    mc = var.monteCarloVar(cov, positions, win)
    garch = var.garchVar(port.iloc[-1500:])
    measures = pd.DataFrame(
        [
            {
                "methode": "Historique (250 j)",
                "var99": var.historicalVar(pnlWin.values),
                "es975": var.historicalEs(pnlWin.values),
            },
            {"methode": "Paramétrique EWMA (normale)", "var99": param["var"], "es975": param["es"]},
            {"methode": "Monte-Carlo normale", "var99": mc["normale"]["var"], "es975": mc["normale"]["es"]},
            {"methode": f"Monte-Carlo Student (ν = {mc['nu']:.1f})", "var99": mc["student"]["var"], "es975": mc["student"]["es"]},
            {"methode": "GARCH(1,1)-t", "var99": garch["var"], "es975": np.nan},
        ]
    )
    measures["var99_10j"] = measures["var99"] * np.sqrt(10)
    saveTable(measures, "marketVarMeasures")
    log.info("VaR 99 % 1 j : " + ", ".join(f"{m} {v:,.0f}" for m, v in zip(measures.methode, measures.var99)))

    # contributions (Euler) et VaR autonome par position
    contrib = pd.DataFrame(
        {
            "position": positions,
            "varAutonome": [var.historicalVar(pnl[c].iloc[-config.varWindow :].values) for c in positions.index],
            "varComposante": param["componentVar"],
        }
    )
    contrib["partVar"] = contrib["varComposante"] / param["var"]
    contrib.loc["Diversification"] = [np.nan, param["var"] - contrib["varAutonome"].sum(), np.nan, np.nan]
    saveTable(contrib.reset_index(names="facteur"), "marketVarContributions")
    corr = win.corr()
    saveTable(corr.reset_index(names="facteur"), "marketCorrelation")

    # --- Backtesting
    bt = rollingBacktest(factorReturns, pnl, positions)
    rows = []
    for m in ["varHistorique", "varEwma", "varGarch"]:
        exc = (-bt["pnl"] > bt[m]).astype(int)
        k, c = backtest.kupiec(exc.values), backtest.christoffersen(exc.values)
        n250 = int(exc.iloc[-250:].sum())
        zone, mult = backtest.trafficLight(n250)
        rows.append({"modele": m, **k, **c, "exceptions250j": n250, "feuBale": zone, "multiplicateur": mult})
        bt["exception" + m[0].upper() + m[1:]] = exc
    btT = pd.DataFrame(rows)
    saveTable(btT, "marketBacktesting")

    # --- Stress
    sv = stress.stressedVar(port)
    hs, hy = stress.historicalStress(prices, positions), stress.hypotheticalStress(positions)
    stressT = pd.concat([hs, hy], ignore_index=True)
    saveTable(stressT, "marketStressTests")
    esFrtb, frtbT = stress.frtbEs(factorReturns, positions, (sv["debut"], sv["fin"]))
    saveTable(frtbT, "marketFrtbEs")

    # --- Limites
    worstStress = -stressT["total"].min()
    limits = pd.DataFrame(
        [
            {"indicateur": "VaR historique 99 % 1 j", "valeur": measures.var99[0], "limite": config.riskLimits["marketVar99_1d"]},
            {"indicateur": "Pire perte de stress", "valeur": worstStress, "limite": config.riskLimits["marketStressLoss"]},
        ]
    )

    summary = {
        "dateArrete": str(asOf.date()),
        "positions": config.positionsUsd,
        "grossExposure": float(positions.abs().sum()),
        "var99Historique": measures.var99[0],
        "es975Historique": measures.es975[0],
        "var99Ewma": param["var"],
        "var99Garch": garch["var"],
        "nuStudent": mc["nu"],
        "garchParams": garch["params"].to_dict(),
        "sVar": sv["sVar"],
        "sVarFenetre": [str(sv["debut"].date()), str(sv["fin"].date())],
        "esFrtb": esFrtb,
        "pireStress": worstStress,
        "pireStressNom": stressT.loc[stressT["total"].idxmin(), "scenario"],
        "capitalBale25": None,
    }
    # exigence Bâle 2.5 simplifiée : m·max(VaR_t, moy60 VaR) √10 + m_s·max(sVaR, moy60 sVaR) √10
    mult = btT.loc[btT.modele == "varHistorique", "multiplicateur"].iloc[0]
    v60 = bt["varHistorique"].iloc[-60:].mean()
    summary["capitalBale25"] = mult * np.sqrt(10) * max(bt["varHistorique"].iloc[-1], v60) + 3 * np.sqrt(10) * sv["sVar"]
    summary["multiplicateur"] = mult
    saveJson(summary, "marketSummary")

    makeFigures(prices, pnl, measures, contrib, bt, btT, sv, stressT, garch, corr)
    if verbose:
        print(json.dumps(summary, indent=2, ensure_ascii=False, default=float))
        print(btT.round(3).to_string())
        print(stressT.round(0).to_string())
    return summary, limits


def makeFigures(prices, pnl, measures, contrib, bt, btT, sv, stressT, garch, corr):
    fig, ax = plt.subplots(figsize=(7, 3.4))
    (prices / prices.iloc[0] * 100).plot(ax=ax, lw=0.9)
    ax.set_title("Facteurs de risque (base 100 = janv. 2015)")
    ax.set_xlabel("")
    saveFig(fig, "market01Prices")

    fig, ax = plt.subplots(figsize=(7, 3.2))
    ax.plot(pnl.index, pnl["portefeuille"] / 1e3, lw=0.5, color=palette[0])
    ax.set_title("P&L quotidien du portefeuille (k USD)")
    saveFig(fig, "market02Pnl")

    fig, ax = plt.subplots(figsize=(6.5, 3.2))
    y = np.arange(len(measures))
    ax.barh(y + 0.2, measures["var99"] / 1e3, 0.4, color=palette[0], label="VaR 99 %")
    ax.barh(y - 0.2, measures["es975"] / 1e3, 0.4, color=palette[1], label="ES 97,5 %")
    ax.set_yticks(y, measures["methode"])
    ax.set_xlabel("k USD, 1 jour")
    ax.set_title("VaR et ES selon la méthode (ES non calculée pour GARCH)")
    ax.legend()
    saveFig(fig, "market03VarMethods")

    fig, ax = plt.subplots(figsize=(6.5, 3.2))
    c = contrib.drop("Diversification")
    x = np.arange(len(c))
    ax.bar(x - 0.2, c["varAutonome"] / 1e3, 0.4, label="VaR autonome")
    ax.bar(x + 0.2, c["varComposante"] / 1e3, 0.4, label="VaR composante (Euler)")
    ax.set_xticks(x, c.index)
    ax.set_ylabel("k USD")
    ax.set_title("Contribution des positions")
    ax.legend()
    saveFig(fig, "market04Contributions")

    fig, ax = plt.subplots(figsize=(7.5, 3.6))
    ax.plot(bt.index, bt["pnl"] / 1e3, lw=0.5, color="#888", label="P&L")
    ax.plot(bt.index, -bt["varHistorique"] / 1e3, color=palette[0], lw=1, label="−VaR historique")
    ax.plot(bt.index, -bt["varGarch"] / 1e3, color=palette[2], lw=1, label="−VaR GARCH")
    e = bt[bt["exceptionVarHistorique"] == 1]
    ax.scatter(e.index, e["pnl"] / 1e3, color=palette[1], s=14, zorder=3, label="Exception (hist.)")
    ax.set_title("Backtesting de la VaR 99 % (1 000 derniers jours)")
    ax.set_ylabel("k USD")
    ax.legend(ncol=4, fontsize=8, loc="lower left")
    saveFig(fig, "market05Backtesting")

    fig, ax = plt.subplots(figsize=(7, 3.2))
    ax.plot(sv["rollingVar"].index, sv["rollingVar"] / 1e3, color=palette[3], lw=1)
    ax.axvspan(sv["debut"], sv["fin"], color=palette[1], alpha=0.15, label="Fenêtre stressée")
    ax.set_title("VaR historique 99 % glissante et période de stress")
    ax.set_ylabel("k USD")
    ax.legend()
    saveFig(fig, "market06StressedVar")

    fig, ax = plt.subplots(figsize=(7, 3.6))
    s = stressT.sort_values("total")
    ax.barh(s["scenario"], s["total"] / 1e3, color=[palette[1] if t == "historique" else palette[3] for t in s["type"]])
    ax.set_xlabel("P&L (k USD)")
    ax.set_title("Stress tests (rouge = historique, violet = hypothétique)")
    saveFig(fig, "market07StressTests")

    fig, ax = plt.subplots(figsize=(7, 3))
    ax.plot(garch["condVol"].index, garch["condVol"] / 1e3, color=palette[2], lw=0.8)
    ax.set_title("Volatilité conditionnelle GARCH(1,1) du P&L (k USD)")
    saveFig(fig, "market08Garch")

    fig, ax = plt.subplots(figsize=(4.6, 4))
    ax.imshow(corr.values, cmap="RdBu_r", vmin=-1, vmax=1)
    ax.set_xticks(range(len(corr)), corr.columns, rotation=45)
    ax.set_yticks(range(len(corr)), corr.columns)
    for i in range(len(corr)):
        for j in range(len(corr)):
            ax.text(j, i, f"{corr.values[i, j]:.2f}", ha="center", va="center", fontsize=7)
    ax.set_title("Corrélations des rendements (250 j)")
    ax.grid(False)
    saveFig(fig, "market09Correlation")


if __name__ == "__main__":
    run()
