"""Étape 6. Dépréciation IFRS 9 : PD point-in-time, staging, pertes attendues (ECL).

- Point de départ : PD « meilleure estimation » par grade (sans marge de prudence ni
  downturn : IFRS 9 demande une estimation non biaisée, contrairement au prudentiel).
- PD point-in-time conditionnelle au scénario macro Z (modèle à un facteur de Vasicek) :
  PD(Z) = Φ( (Φ⁻¹(PD) − √ρ·Z) / √(1 − ρ) ) ; Z < 0 = conjoncture dégradée.
- PD à vie : risque constant, PD(0, t) = 1 − (1 − PD12)^t.
- Staging : stage 3 = en défaut ; stage 2 = dégradation significative (PD à vie actuelle ≥ 2 ×
  PD à vie à l'octroi ET hausse ≥ 5 points) ou retard ≥ 30 jours (présomption réfragable) ;
  stage 1 sinon.
- ECL = Σ PD marginale × LGD × EAD amortie × actualisation ; 12 mois en stage 1, à vie en stage 2,
  LGD × EAD en stage 3. Pondération des 3 scénarios (favorable / central / adverse).
Le comportement actuel (note actuelle, retard) n'existe pas dans les données : il est simulé
(une partie des futurs défauts est dégradée ou en retard), ce qui est documenté.
"""

import numpy as np
import pandas as pd
from scipy.stats import norm
from ..common import config


def conditionalPd(pdValue, z, rho=config.assetCorrelationScenario):
    pdValue = np.clip(pdValue, 1e-6, 0.999999)
    return norm.cdf((norm.ppf(pdValue) - np.sqrt(rho) * z) / np.sqrt(1 - rho))


def simulateBehaviour(df, seed=config.seed):
    """Note actuelle et retard de paiement (simulés)."""
    rng = np.random.default_rng(seed + 2)
    df = df.copy()
    future = (df["default"] == 1) & (df["defaultObserved"] == 0)  # futurs défauts, encore sains
    down = np.where(future, rng.integers(2, 4, len(df)), rng.choice([-1, 0, 0, 0, 0, 1], len(df)))
    df["gradeCurrent"] = np.clip(df["grade"] + down, 1, config.nGrades)
    df["dpd30"] = (future & (rng.random(len(df)) < 0.5)).astype(int)
    return df


def ecl(book, pdTable, lgdIfrs, rateEir=0.06):
    obs = pd.Timestamp(config.observationDate)
    pdMap = pdTable.set_index("grade")["pdBestEstimate"]
    out = book.copy()
    remYears = ((out["maturity"] - obs).dt.days / 365.25).clip(lower=0)
    ageYears = ((obs - out["origination"]).dt.days / 365.25).clip(lower=0)
    life0 = (ageYears + remYears).clip(lower=1 / 12)
    pd0, pdNow = out["grade"].map(pdMap), out["gradeCurrent"].map(pdMap)
    out["pdLifeOrigination"] = 1 - (1 - pd0) ** life0
    out["pdLifeCurrent"] = 1 - (1 - pdNow) ** remYears.clip(lower=1 / 12)
    sicr = (out["pdLifeCurrent"] >= config.sicrRelative * out["pdLifeOrigination"]) & (
        out["pdLifeCurrent"] - out["pdLifeOrigination"] >= config.sicrAbsolute
    )
    out["stage"] = np.where(out["defaultObserved"] == 1, 3, np.where(sicr | (out["dpd30"] == 1), 2, 1))
    out["lgd"] = out["lgdSegment"].map(lgdIfrs)
    res = {}
    for name, (z, _w) in config.ifrs9Scenarios.items():
        p12 = conditionalPd(pdNow.values, z)
        e = np.zeros(len(out))
        for i, (st, rem, ead0, lgd) in enumerate(zip(out["stage"], remYears, out["ead"], out["lgd"])):
            if st == 3:
                e[i] = lgd * ead0
                continue
            horizon = min(1.0, rem) if st == 1 else rem
            nY = int(np.ceil(horizon)) if horizon > 0 else 0
            surv, tot = 1.0, 0.0
            for k in range(1, nY + 1):
                frac = min(1.0, horizon - (k - 1))
                marg = surv * (1 - (1 - p12[i]) ** frac)
                eadK = ead0 * max(0.0, 1 - (k - 1) / max(rem, 1e-9))  # amortissement linéaire
                tot += marg * lgd * eadK / (1 + rateEir) ** (k - 0.5)
                surv -= marg
            e[i] = tot
        res[name] = e
        out[f"ecl{name.capitalize()}"] = e
    out["ecl"] = sum(w * out[f"ecl{n.capitalize()}"] for n, (z, w) in config.ifrs9Scenarios.items())
    return out
