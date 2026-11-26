"""Paramètres centralisés : toutes les hypothèses du projet sont ici, et seulement ici."""

from pathlib import Path

rootDir = Path(__file__).resolve().parents[3]
dataDir = rootDir / "data" / "raw"
outDir = rootDir / "outputs"
figDir = outDir / "graphes"
tabDir = outDir / "tables"
seed = 2026

# ---------------- Crédit
observationDate = "2025-12-31"  # date d'arrêté du portefeuille
vintageYears = (2016, 2025)  # années d'octroi simulées
cohortYears = (2018, 2025)  # cohortes annuelles (1er janvier → 31 décembre)
trainVintages = (2016, 2022)  # développement + test ; 2023-2025 = hors temps (OOT)
nGrades = 5
scoreBase, scoreOdds, scorePdo = 600, 20, 20  # 600 points ⇔ cote 20:1, +20 points ⇔ cote ×2
ivMin = 0.05  # variable candidate si IV ≥ 5 %
pdFloor = 0.0005  # plancher PD 0,05 % (CRR3, art. 160 et 163)
mocConfidence = 0.90  # MoC catégorie C : borne haute d'un intervalle à 90 %
mocAddonA = 0.10  # MoC catégorie A : +10 % relatif (données reconstituées)
lgdFloorUnsecured = 0.30  # plancher LGD retail non garanti (CRR3)
lgdDownturnAddon = 0.08  # +8 points pour la LGD downturn (EBA GL 2019/03, approche simplifiée)
recoveryDiscountRate = 0.05  # actualisation des récupérations (taux contractuel + 5 %)
workoutCost = 0.05  # coûts internes et externes de recouvrement (en % de l'EAD)
assetCorrelationScenario = 0.15  # ρ du facteur systémique (Vasicek) pour PD PIT et stress
ifrs9Scenarios = {"favorable": (0.8, 0.20), "central": (0.0, 0.55), "adverse": (-1.5, 0.25)}  # (Z, poids)
sicrRelative = 2.0  # stage 2 si PD à vie actuelle ≥ 2 × PD à vie à l'octroi
sicrAbsolute = 0.05  # … et hausse absolue ≥ 5 points
stressScenarios = {"central": 0.0, "adverse": -2.0, "sévère": -3.0}

# ---------------- Marché
marketStart, marketEnd = "2015-01-01", "2026-11-17"
positionsUsd = {"XAUUSD": 10e6, "BRENT": 5e6, "EURUSD": 8e6, "GBPUSD": -4e6, "USDJPY": 6e6}
varLevel, esLevel, varWindow = 0.99, 0.975, 250
ewmaLambda = 0.94
mcSims = 20000
liqHorizons = {"XAUUSD": 20, "BRENT": 20, "EURUSD": 10, "GBPUSD": 10, "USDJPY": 10}  # FRTB (jours)

# ---------------- Appétence au risque (limites fixées par le comité des risques, en USD / unités du portefeuille)
riskLimits = {
    "marketVar99_1d": 900_000,  # VaR historique 99 % 1 jour (USD)
    "marketStressLoss": 6_000_000,  # perte du pire scénario de stress (USD)
    "counterpartyPfePeak": 1_000_000,  # pic de PFE 97,5 % après compensation et collatéral
    "counterpartyCva": 150_000,  # CVA après compensation, sans collatéral
    "creditCostOfRiskPct": 45.0,  # perte attendue à 1 an / EAD saine, scénario adverse (%)
}
alertThreshold = 0.80  # alerte dès 80 % de consommation d'une limite

# ---------------- Contrepartie
curveDate = None  # None = dernière date disponible
hwMeanReversion = 0.05
exposureSims = 5000
exposureStepMonths = 1
cdsSpread = 0.0120  # contrepartie BBB : 120 pb
recoveryCva = 0.40
mporDays = 10  # marge de sécurité (CSA quotidien)
pfeLevel = 0.975
swaps = [  # (nom, sens : +1 payeur fixe / -1 receveur, notionnel, maturité en années, fréquence fixe)
    ("IRS payeur 10 ans", +1, 50e6, 10, 1),
    ("IRS receveur 5 ans", -1, 30e6, 5, 1),
    ("IRS payeur 7 ans", +1, 20e6, 7, 1),
]
