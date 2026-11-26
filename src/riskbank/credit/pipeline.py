"""Chaîne complète du risque de crédit : données → score → PD → LGD/EAD → RWA → IFRS 9 → stress → validation."""

import json
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from sklearn.metrics import roc_curve
from ..common import config
from ..common.io import saveFig, saveTable, saveJson, palette
from . import data, scorecard, calibration, lgdEad, capital, ifrs9, stress, validation


def pointsTable(fit):
    """Points de la grille : chaque modalité reçoit −(β·WoE + α/n)·facteur + offset/n."""
    factor = config.scorePdo / np.log(2)
    offset = config.scoreBase - factor * np.log(config.scoreOdds)
    p, n = fit["model"].params, len(fit["keep"])
    w = fit["woe"][fit["woe"].variable.isin(fit["keep"])].copy()
    w["coef"] = w["variable"].map(p)
    w["points"] = (-(w["coef"] * w["woe"] + p["const"] / n) * factor + offset / n).round(0)
    # signe : WoE positif (bon risque) × coef négatif → contribution positive au score
    w["points"] = (offset / n + factor * (-(p["const"] / n) - w["coef"] * w["woe"])).round(0)
    return w[["variable", "bin", "n", "badRate", "woe", "iv", "points"]]


def crossValidatedGini(df, inTrain, k=5):
    """Refit complet (WoE + sélection + logit) sur 4 plis, Gini sur le 5e."""
    idx = np.where(inTrain)[0]
    fold = np.random.default_rng(config.seed + 20).permutation(len(idx)) % k
    ginis = []
    for f in range(k):
        tr = pd.Series(False, index=df.index)
        tr.iloc[idx[fold != f]] = True
        te = pd.Series(False, index=df.index)
        te.iloc[idx[fold == f]] = True
        r = scorecard.fit(df, tr)
        ginis.append(validation.discrimination(df.loc[te, "default"], -r["score"][te])["Gini"])
    return ginis


def run(verbose=True):
    log = {}
    df = data.addChronology(data.load())
    y0, y1 = config.trainVintages
    inTrain = df["vintage"].between(y0, y1).to_numpy()
    u = np.random.default_rng(config.seed + 10).random(len(df))
    isDev = pd.Series(inTrain & (u < 0.7), index=df.index)
    isTest = pd.Series(inTrain & (u >= 0.7), index=df.index)
    isOot = pd.Series(~inTrain, index=df.index)
    df["sample"] = np.where(isDev, "développement", np.where(isTest, "test", "hors-temps"))

    # --- 2. Grille de score
    fit = scorecard.fit(df, isDev)
    df["pdScore"], df["score"] = fit["pdScore"], fit["score"]
    saveTable(fit["iv"].rename("IV").reset_index().rename(columns={"index": "variable"}), "creditIv")
    coefs = pd.DataFrame({"coef": fit["model"].params, "stdErr": fit["model"].bse, "pValue": fit["model"].pvalues})
    saveTable(coefs.reset_index().rename(columns={"index": "variable"}), "creditLogitCoefficients")
    saveTable(pointsTable(fit), "creditScorecardPoints")

    # --- 3. Grades et calibration
    cuts = calibration.gradeCuts(df.loc[isDev, "score"])
    df["grade"] = calibration.assignGrade(df["score"], cuts)
    coh = data.cohorts(df)
    calib, annual = calibration.calibrate(df, coh)
    calib["scoreMin"] = [cuts[config.nGrades - g - 1] if g < config.nGrades else -np.inf for g in calib["grade"]]
    saveTable(calib, "creditPdCalibration")
    saveTable(annual, "creditCohortDefaultRates")
    portCoh = coh.groupby("cohort")["defaultInYear"].agg(["size", "sum", "mean"]).reset_index()
    portCoh.columns = ["cohorte", "nSains", "nDefauts", "tauxDefaut"]
    saveTable(portCoh, "creditCohortsPortfolio")

    # --- 4. EAD / LGD
    df["ead"] = lgdEad.ead(df)
    rec = lgdEad.simulateRecoveries(df)
    lgdT = lgdEad.lgdTable(rec, df["ead"])
    saveTable(lgdT, "creditLgd")
    df["lgdSegment"] = np.where(df["housing"] == "own", "propriétaire", "locataire / gratuit")
    lgdReg = lgdT.set_index("segment")["lgdReglementaire"]
    lgdIfrs = lgdT.set_index("segment")["lgdIfrs9"]

    # --- 5. Capital : portefeuille vivant à la date d'arrêté
    obs = pd.Timestamp(config.observationDate)
    # encours vivant : sains non échus + défauts encore en recouvrement (défaut < 24 mois)
    inWorkout = (df["defaultObserved"] == 1) & (df["defaultDate"] > obs - pd.DateOffset(months=24))
    book = df[((df["maturity"] > obs) & (df["defaultObserved"] == 0)) | inWorkout].copy()
    book = book[~((book["defaultObserved"] == 1) & (book["ead"] <= 0))]
    perf = book[book["defaultObserved"] == 0].copy()
    perf["pdReg"] = perf["grade"].map(calib.set_index("grade")["pdRegulatory"])
    perf["lgdReg"] = perf["lgdSegment"].map(lgdReg)
    perf["K"] = capital.capitalK(perf["pdReg"].values, perf["lgdReg"].values)
    perf["rwa"] = 12.5 * perf["K"] * perf["ead"]
    perf["el"] = perf["pdReg"] * perf["lgdReg"] * perf["ead"]
    byGrade = (
        perf.groupby("grade")
        .agg(
            n=("id", "size"),
            ead=("ead", "sum"),
            pd=("pdReg", "first"),
            lgdMoy=("lgdReg", "mean"),
            rwa=("rwa", "sum"),
            el=("el", "sum"),
        )
        .reset_index()
    )
    byGrade["densiteRwa"] = byGrade["rwa"] / byGrade["ead"]
    saveTable(byGrade, "creditRwaByGrade")
    defBook = book[book["defaultObserved"] == 1]
    cap = {
        "eadSaine": perf["ead"].sum(),
        "eadDefaut": defBook["ead"].sum(),
        "rwa": perf["rwa"].sum(),
        "densiteRwa": perf["rwa"].sum() / perf["ead"].sum(),
        "exigenceFP8pct": 0.08 * perf["rwa"].sum(),
        "perteAttendue": perf["el"].sum(),
    }

    # --- 6. IFRS 9
    book = ifrs9.simulateBehaviour(book)
    bk = ifrs9.ecl(book, calib, lgdIfrs)
    st = (
        bk.groupby("stage")
        .agg(
            n=("id", "size"),
            ead=("ead", "sum"),
            ecl=("ecl", "sum"),
            eclFavorable=("eclFavorable", "sum"),
            eclCentral=("eclCentral", "sum"),
            eclAdverse=("eclAdverse", "sum"),
        )
        .reset_index()
    )
    st["tauxCouverture"] = st["ecl"] / st["ead"]
    saveTable(st, "creditIfrs9Stages")
    cap["eclTotal"] = bk["ecl"].sum()
    # comparaison prudentielle : shortfall/excess = EL réglementaire (sains + défauts) − provisions
    elDefaut = (defBook["lgdSegment"].map(lgdReg) * defBook["ead"]).sum()
    cap["elReglementaireTotal"] = cap["perteAttendue"] + elDefaut
    cap["shortfallMoinsProvisions"] = cap["elReglementaireTotal"] - cap["eclTotal"]

    # --- 7. Stress
    stT = stress.runStress(perf)
    saveTable(stT, "creditStress")
    rev = stress.reverseStress(perf)

    # exports ligne à ligne (piste d'audit, réutilisables par d'autres outils)
    keepCols = [
        "id",
        "vintage",
        "origination",
        "maturity",
        "defaultDate",
        "default",
        "defaultObserved",
        "default12mFromOrigination",
        "status",
        "sample",
        "score",
        "pdScore",
        "grade",
        "ead",
        "lgdSegment",
    ]
    saveTable(df[keepCols + ["age", "amount", "duration", "checking", "savings", "housing", "purpose", "job"]], "creditPortfolio")
    saveTable(rec[["id", "recoveryRate", "workoutMonths", "lgdWorkout", "segment"]], "creditRecoveries")
    saveTable(bk[["id", "grade", "gradeCurrent", "dpd30", "stage", "ead", "lgd", "ecl"]], "creditLiveBook")

    # --- 8. Validation
    disc = []
    for name, m in [("développement", isDev), ("test", isTest), ("hors-temps", isOot)]:
        d = validation.discrimination(df.loc[m, "default"], -df.loc[m, "score"])
        d["echantillon"] = name
        disc.append(d)
    # petit échantillon : on complète par une validation croisée 5 plis sur les millésimes de développement
    cv = crossValidatedGini(df, inTrain)
    disc.append(
        {
            "echantillon": "validation croisée 5 plis (moyenne)",
            "n": int(inTrain.sum()),
            "tauxDefaut": float(df.loc[inTrain, "default"].mean()),
            "AUC": (1 + np.mean(cv)) / 2,
            "Gini": float(np.mean(cv)),
            "KS": np.nan,
            "GiniEcartType": float(np.std(cv)),
        }
    )
    disc = pd.DataFrame(disc)[["echantillon", "n", "tauxDefaut", "AUC", "Gini", "KS", "GiniEcartType"]]
    saveTable(disc, "creditValidationDiscrimination")
    bt = validation.binomialTest(calib)
    saveTable(bt, "creditValidationBinomial")
    hl = validation.hosmerLemeshow(calib)
    bins = np.quantile(df.loc[isDev, "score"], np.linspace(0, 1, 11))
    bins[0], bins[-1] = -np.inf, np.inf
    psiV, psiT = validation.psi(df.loc[isDev, "score"], df.loc[isOot, "score"], bins)
    saveTable(psiT, "creditValidationPsi")

    # --- Figures
    makeFigures(df, fit, calib, annual, isDev, isTest, isOot, byGrade, st, stT, psiT)

    log.update(
        dict(
            nCredits=len(df),
            tauxMauvais=float(df["default"].mean()),
            variables=fit["keep"],
            nDev=int(isDev.sum()),
            nTest=int(isTest.sum()),
            nOot=int(isOot.sum()),
            gradesMonotones=bool(calib["pdCohortsLRA"].is_monotonic_increasing),
            capital=cap,
            reverseStress=rev,
            hosmerLemeshow=hl,
            psi=psiV,
            discrimination=disc.set_index("echantillon").to_dict("index"),
            tauxDefautCohortesMoyen=float(portCoh["tauxDefaut"].mean()),
            tauxDefautOctroi12m=float(df["default12mFromOrigination"].mean()),
        )
    )
    saveJson(log, "creditSummary")
    if verbose:
        print(json.dumps(log, indent=2, ensure_ascii=False, default=float))
    return log


def makeFigures(df, fit, calib, annual, isDev, isTest, isOot, byGrade, st, stT, psiT):
    # IV
    fig, ax = plt.subplots(figsize=(6, 3.2))
    iv = fit["iv"].sort_values()
    ax.barh(iv.index, iv.values, color=[palette[0] if v in fit["keep"] else "#bbb" for v in iv.index])
    ax.axvline(config.ivMin, color=palette[1], ls="--", lw=1)
    ax.set_title("Information Value (gris = non retenue)")
    ax.set_xlabel("IV")
    saveFig(fig, "credit01Iv")
    # ROC
    fig, ax = plt.subplots(figsize=(4.6, 4.2))
    for (name, m), c in zip([("Développement", isDev), ("Test", isTest), ("Hors-temps", isOot)], palette):
        fpr, tpr, _ = roc_curve(df.loc[m, "default"], -df.loc[m, "score"])
        g = 2 * np.trapezoid(tpr, fpr) - 1
        ax.plot(fpr, tpr, color=c, label=f"{name} (Gini {g:.0%})")
    ax.plot([0, 1], [0, 1], color="#999", lw=0.8, ls=":")
    ax.set_xlabel("Taux de faux positifs")
    ax.set_ylabel("Taux de vrais positifs")
    ax.legend(loc="lower right")
    ax.set_title("Courbes ROC")
    saveFig(fig, "credit02Roc")
    # Score distribution
    fig, ax = plt.subplots(figsize=(6, 3.2))
    for lab, c, nm in [(0, palette[0], "Bons"), (1, palette[1], "Mauvais")]:
        ax.hist(df.loc[df["default"] == lab, "score"], bins=30, alpha=0.55, color=c, label=nm, density=True)
    ax.set_xlabel("Score")
    ax.set_title("Distribution des scores")
    ax.legend()
    saveFig(fig, "credit03ScoreDistribution")
    # PD par grade
    fig, ax = plt.subplots(figsize=(6, 3.4))
    x = calib["grade"]
    ax.bar(x - 0.2, calib["pdCohortsLRA"] * 100, 0.4, label="PD cohortes (LRA)", color=palette[0])
    ax.bar(x + 0.2, calib["pdRegulatory"] * 100, 0.4, label="PD réglementaire (+MoC)", color=palette[1])
    ax.plot(x, calib["pdOrigination12m"] * 100, "o-", color=palette[2], label="Contrôle : défaut 12 m après octroi")
    ax.set_xlabel("Grade (1 = meilleur)")
    ax.set_ylabel("%")
    ax.set_title("PD par grade")
    ax.legend()
    saveFig(fig, "credit04PdByGrade")
    # cohortes
    fig, ax = plt.subplots(figsize=(6, 3.2))
    piv = annual.pivot(index="cohort", columns="grade", values="dr") * 100
    for g, c in zip([1, (config.nGrades + 1) // 2, config.nGrades], [palette[0], palette[4], palette[1]]):
        ax.plot(piv.index, piv[g], "o-", color=c, label=f"Grade {g}")
    ax.set_title("Taux de défaut annuel par cohorte")
    ax.set_ylabel("%")
    ax.legend()
    saveFig(fig, "credit05Cohorts")
    # RWA
    fig, ax = plt.subplots(figsize=(6, 3.2))
    ax.bar(byGrade["grade"], byGrade["densiteRwa"] * 100, color=palette[3])
    ax.set_xlabel("Grade")
    ax.set_ylabel("RWA / EAD (%)")
    ax.set_title("Densité de RWA par grade")
    saveFig(fig, "credit06RwaDensity")
    # IFRS 9
    fig, ax = plt.subplots(1, 2, figsize=(7.5, 3.2))
    ax[0].bar(st["stage"].astype(str), st["ead"] / 1e3, color=palette[:3])
    ax[0].set_title("Encours par stage (k)")
    ax[1].bar(st["stage"].astype(str), st["tauxCouverture"] * 100, color=palette[:3])
    ax[1].set_title("Taux de couverture ECL (%)")
    saveFig(fig, "credit07Ifrs9")
    # stress
    fig, ax = plt.subplots(figsize=(5.5, 3.2))
    ax.bar(stT["scenario"], stT["coutDuRisquePct"], color=[palette[2], palette[4], palette[1]])
    ax.set_ylabel("Perte / EAD (%)")
    ax.set_title("Stress test : perte attendue à 1 an")
    saveFig(fig, "credit08Stress")
    # PSI
    fig, ax = plt.subplots(figsize=(6, 3))
    ax.bar(psiT["bin"] - 0.2, psiT["dev"] * 100, 0.4, label="Développement")
    ax.bar(psiT["bin"] + 0.2, psiT["oot"] * 100, 0.4, label="Hors-temps")
    ax.set_xlabel("Décile de score (dév.)")
    ax.set_ylabel("%")
    ax.set_title(f"Stabilité (PSI = {psiT['contribution'].sum():.3f})")
    ax.legend()
    saveFig(fig, "credit09Psi")


if __name__ == "__main__":
    run()
