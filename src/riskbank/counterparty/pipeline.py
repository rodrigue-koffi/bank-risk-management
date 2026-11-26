"""Chaîne complète du risque de contrepartie : courbe → Hull-White → expositions → CVA → SA-CCR."""

import json
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from ..common import config
from ..common.io import saveFig, saveTable, saveJson, palette
from ..common.logger import getLogger
from . import curve as curveModule, hullWhite, exposure, cvaSaccr

log = getLogger("counterparty")


def martingaleTest(model, times, nSims=config.exposureSims):
    """Contrôle du modèle : E[exp(−∫r)] doit redonner P(0,T) (absence d'arbitrage, calage exact)."""
    x = model.simulateX(times, nSims, config.seed + 3)
    r = x + model.phi(times)[None, :]
    integ = np.concatenate([np.zeros((nSims, 1)), np.cumsum((r[:, 1:] + r[:, :-1]) / 2 * np.diff(times), axis=1)], axis=1)
    mc = np.exp(-integ).mean(axis=0)
    rows = []
    for T in [1, 2, 5, 7, 10]:
        j = np.argmin(np.abs(times - T))
        rows.append(
            {
                "maturite": T,
                "prixCourbe": model.curve.discount(T),
                "prixMonteCarlo": mc[j],
                "ecartPb": 1e4 * (mc[j] - model.curve.discount(T)),
            }
        )
    return pd.DataFrame(rows), r


def run(verbose=True):
    curve, sigma, curveDate, hist = curveModule.buildCurve()
    model = hullWhite.HullWhite(curve, config.hwMeanReversion, sigma)
    times, values, valuesMpor, fixedRates = exposure.simulateExposures(model, config.swaps)
    mt, rPaths = martingaleTest(model, times)
    saveTable(mt, "counterpartyMartingaleTest")

    trades = pd.DataFrame(
        [
            {
                "operation": s[0],
                "sens": "payeur fixe" if s[1] > 0 else "receveur fixe",
                "notionnel": s[2],
                "maturiteAns": s[3],
                "tauxFixe": k,
                "valeurT0": values[i, :, 0].mean(),
            }
            for i, (s, k) in enumerate(zip(config.swaps, fixedRates))
        ]
    )
    saveTable(trades, "counterpartyTrades")
    prof = exposure.profiles(times, values, valuesMpor)
    profT = pd.DataFrame(
        {
            "t": times,
            **{f"ee_{k}": v["ee"] for k, v in prof.items() if isinstance(v, dict)},
            **{f"pfe_{k}": v["pfe"] for k, v in prof.items() if isinstance(v, dict)},
            "ene": prof["ene"],
        }
    )
    profT.columns = [c.replace("_s", "S").replace("_c", "C") for c in profT.columns]
    saveTable(profT, "counterpartyProfiles")

    rows = []
    for k, label in [
        ("sansCompensation", "Sans compensation"),
        ("compensation", "Compensation"),
        ("compensationCollateral", "Compensation + collatéral (MPOR 10 j)"),
    ]:
        p = prof[k]
        rows.append(
            {
                "perimetre": label,
                "epe1an": p["epe"],
                "eepe": p["eepe"],
                "pfePic": p["pfePic"],
                "tPicAns": p["tPic"],
                "cva": cvaSaccr.cva(times, p["ee"], curve),
            }
        )
    meas = pd.DataFrame(rows)
    dva = cvaSaccr.cva(times, -prof["ene"], curve, spread=0.0060)  # spread propre de la banque : 60 pb
    saveTable(meas, "counterpartyMeasures")

    # sensibilité de la CVA au spread de la contrepartie
    sens = pd.DataFrame(
        [
            {"spreadPb": s * 1e4, "cva": cvaSaccr.cva(times, prof["compensation"]["ee"], curve, spread=s)}
            for s in [0.006, 0.012, 0.024, 0.048]
        ]
    )
    saveTable(sens, "counterpartyCvaSensitivity")

    v0 = values.sum(axis=0)[:, 0].mean()
    sa = pd.DataFrame(
        [
            {"methode": "SA-CCR non margé", **cvaSaccr.saccr(config.swaps, v0)},
            {"methode": "SA-CCR margé (VM quotidienne)", **cvaSaccr.saccr(config.swaps, v0, margined=True, collateral=v0)},
        ]
    )
    sa["bucketsD"] = sa["bucketsD"].astype(str)
    imm = pd.DataFrame(
        [
            {"methode": "Modèle interne (1,4 × EEPE) non margé", "ead": 1.4 * prof["compensation"]["eepe"]},
            {"methode": "Modèle interne (1,4 × EEPE) margé", "ead": 1.4 * prof["compensationCollateral"]["eepe"]},
        ]
    )
    eadT = pd.concat([sa, imm], ignore_index=True)
    saveTable(eadT, "counterpartyEad")

    netNotional = sum(s[1] * s[2] for s in config.swaps)
    summary = {
        "dateCourbe": str(curveDate.date()),
        "sigmaHullWhitePb": sigma * 1e4,
        "a": config.hwMeanReversion,
        "tauxFixes": dict(zip([s[0] for s in config.swaps], fixedRates)),
        "ecartMaxMartingalePb": float(mt["ecartPb"].abs().max()),
        "mesures": meas.set_index("perimetre").to_dict("index"),
        "dva": dva,
        "cvaNetteDva": meas.loc[1, "cva"] - dva,
        "reductionPfeCompensation": 1 - meas.loc[1, "pfePic"] / meas.loc[0, "pfePic"],
        "reductionPfeCollateral": 1 - meas.loc[2, "pfePic"] / meas.loc[1, "pfePic"],
        "eadSaccrNonMarge": sa.loc[0, "ead"],
        "eadSaccrMarge": sa.loc[1, "ead"],
        "eadImmNonMarge": imm.loc[0, "ead"],
        "eadImmMarge": imm.loc[1, "ead"],
        "notionnelNetDirectionnel": netNotional,
    }
    saveJson(summary, "counterpartySummary")
    makeFigures(curve, curveDate, hist, times, rPaths, prof, meas, eadT, values)
    if verbose:
        print(json.dumps(summary, indent=2, ensure_ascii=False, default=float))
        print(mt.round(5).to_string())
        print(eadT.round(0).to_string())
    return summary


def makeFigures(curve, curveDate, hist, times, rPaths, prof, meas, eadT, values):
    fig, ax = plt.subplots(1, 2, figsize=(8, 3.2))
    t = np.linspace(0.25, 30, 200)
    ax[0].plot(t, curve.zero(t) * 100, color=palette[0], label="Zéro-coupon (continu)")
    ax[0].plot(t, curve.forward(t) * 100, color=palette[1], ls="--", label="Forward instantané")
    ax[0].set_title(f"Courbe EIOPA France au {curveDate.date()}")
    ax[0].set_xlabel("Maturité (ans)")
    ax[0].set_ylabel("%")
    ax[0].legend()
    for c, col in zip(curveModule.rateColumns, palette):
        ax[1].plot(hist["referenceDate"], hist[c] * 100, color=col, lw=1, label=c.replace("rate_", ""))
    ax[1].set_title("Historique des taux EIOPA")
    ax[1].legend(ncol=3, fontsize=7)
    saveFig(fig, "counterparty01Curve")

    fig, ax = plt.subplots(figsize=(6.5, 3.2))
    q = np.quantile(rPaths, [0.025, 0.25, 0.5, 0.75, 0.975], axis=0) * 100
    ax.fill_between(times, q[0], q[4], color=palette[0], alpha=0.15, label="95 %")
    ax.fill_between(times, q[1], q[3], color=palette[0], alpha=0.3, label="50 %")
    ax.plot(times, q[2], color=palette[0], label="médiane")
    ax.set_title("Taux court simulé (Hull-White 1F)")
    ax.set_xlabel("Années")
    ax.set_ylabel("%")
    ax.legend()
    saveFig(fig, "counterparty02RateFan")

    fig, ax = plt.subplots(figsize=(7, 3.4))
    for (k, lab), c in zip(
        [
            ("sansCompensation", "Sans compensation"),
            ("compensation", "Compensation"),
            ("compensationCollateral", "Compensation + collatéral"),
        ],
        palette,
    ):
        ax.plot(times, prof[k]["ee"] / 1e6, color=c, label=f"EE {lab}")
        ax.plot(times, prof[k]["pfe"] / 1e6, color=c, ls="--", lw=0.9)
    ax.set_title("Profils d'exposition : EE (plein) et PFE 97,5 % (pointillé)")
    ax.set_xlabel("Années")
    ax.set_ylabel("M")
    ax.legend()
    saveFig(fig, "counterparty03Profiles")

    fig, ax = plt.subplots(figsize=(7, 3.2))
    for k, s in enumerate(config.swaps):
        ax.plot(times, np.maximum(values[k], 0).mean(axis=0) / 1e6, color=palette[k], label=s[0])
    ax.set_title("EE par opération (sans compensation)")
    ax.set_xlabel("Années")
    ax.set_ylabel("M")
    ax.legend()
    saveFig(fig, "counterparty04EeByTrade")

    fig, ax = plt.subplots(figsize=(6.5, 3.2))
    ax.barh(eadT["methode"], eadT["ead"] / 1e6, color=[palette[3], palette[3], palette[2], palette[2]])
    ax.set_xlabel("EAD (M)")
    ax.set_title("EAD réglementaire : SA-CCR vs modèle interne")
    saveFig(fig, "counterparty05Ead")


if __name__ == "__main__":
    run()
