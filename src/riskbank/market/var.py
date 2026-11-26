"""Étape 2. VaR et Expected Shortfall : quatre méthodes, mêmes données, résultats comparés.

Convention : la VaR est une perte positive. Horizon 1 jour, VaR 99 %, ES 97,5 % (FRTB).
1. Historique : quantile empirique des 250 derniers P&L (aucune hypothèse de loi).
2. Paramétrique (variance-covariance) : σ_P = √(wᵀ Σ w), Σ estimée par EWMA (λ = 0,94, RiskMetrics) ;
   VaR = z_99 · σ_P. Décomposition d'Euler : VaR_i = w_i · (Σw)_i / σ_P · z, Σ_i VaR_i = VaR.
3. Monte-Carlo : facteurs tirés selon une loi normale puis Student (queues épaisses, ν estimé),
   même matrice de covariance ; P&L linéaire (positions delta-one).
4. GARCH(1,1) à innovations Student sur le P&L du portefeuille : volatilité conditionnelle du lendemain.
"""

import numpy as np
import pandas as pd
from scipy import stats
from arch import arch_model
from ..common import config


def historicalVar(pnl, level=config.varLevel):
    return -np.quantile(pnl, 1 - level)


def historicalEs(pnl, level=config.esLevel):
    q = np.quantile(pnl, 1 - level)
    return -pnl[pnl <= q].mean()


def ewmaCovariancePath(returns, lam=config.ewmaLambda, seedRows=config.varWindow):
    """Trajectoire RiskMetrics à moyenne nulle : Σ_t = λ·Σ_{t−1} + (1 − λ)·r_t r_tᵀ.
    Amorçage par la covariance empirique des seedRows premiers rendements.
    path[t] utilise les rendements jusqu'à t inclus : la prévision pour t + 1 est path[t]."""
    x = returns.values
    path = np.full((len(x), x.shape[1], x.shape[1]), np.nan)
    cov = np.cov(x[:seedRows].T)
    path[seedRows - 1] = cov
    for t in range(seedRows, len(x)):
        cov = lam * cov + (1 - lam) * np.outer(x[t], x[t])
        path[t] = cov
    return path


def ewmaCovariance(returns, lam=config.ewmaLambda):
    """Dernière matrice de la trajectoire EWMA (prévision pour le lendemain de la dernière date)."""
    return pd.DataFrame(ewmaCovariancePath(returns, lam)[-1], index=returns.columns, columns=returns.columns)


def parametricVar(cov, positions, level=config.varLevel):
    w = positions.values
    sigma = np.sqrt(w @ cov.values @ w)
    z = stats.norm.ppf(level)
    component = w * (cov.values @ w) / sigma * z  # Euler
    esNormal = sigma * stats.norm.pdf(stats.norm.ppf(config.esLevel)) / (1 - config.esLevel)
    return {"sigma": sigma, "var": z * sigma, "es": esNormal, "componentVar": pd.Series(component, index=positions.index)}


def monteCarloVar(cov, positions, returnsWindow, nSims=config.mcSims, seed=config.seed):
    rng = np.random.default_rng(seed)
    chol = np.linalg.cholesky(cov.values)
    w = positions.values
    zNormal = rng.standard_normal((nSims, len(w)))
    pnlNormal = (zNormal @ chol.T) @ w
    # Student multivariée : ν estimé par maximum de vraisemblance sur le P&L standardisé
    port = returnsWindow.values @ w
    nu = max(3.0, stats.t.fit(port / port.std(), floc=0)[0])
    chi = rng.chisquare(nu, nSims) / nu
    zT = zNormal / np.sqrt(chi)[:, None] * np.sqrt((nu - 2) / nu)  # variance unitaire
    pnlT = (zT @ chol.T) @ w
    out = {}
    for name, p in [("normale", pnlNormal), ("student", pnlT)]:
        out[name] = {"var": historicalVar(p), "es": historicalEs(p)}
    out["nu"] = nu
    return out


garchScale = 1e4  # P&L exprimé en dizaines de milliers d'USD : variance d'ordre 1-1000, convergence stable


def garchVar(pnlSeries, level=config.varLevel):
    """GARCH(1,1)-t sur le P&L remis à l'échelle (garchScale)."""
    y = pnlSeries / garchScale
    res = arch_model(y, mean="Zero", vol="GARCH", p=1, q=1, dist="t").fit(disp="off")
    f = res.forecast(horizon=1)
    sigma = np.sqrt(f.variance.values[-1, 0])
    nu = res.params["nu"]
    q = stats.t.ppf(1 - level, nu) * np.sqrt((nu - 2) / nu)
    return {
        "sigma": sigma * garchScale,
        "var": -q * sigma * garchScale,
        "params": res.params,
        "condVol": res.conditional_volatility * garchScale,
    }
