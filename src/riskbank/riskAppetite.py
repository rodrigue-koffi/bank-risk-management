"""Tableau de bord d'appétence au risque : consommation des limites fixées par le comité des risques.

Statut : VERT < 80 % de la limite, ORANGE entre 80 % et 100 % (alerte, plan d'action),
ROUGE ≥ 100 % (dépassement, escalade immédiate au comité).
"""

import pandas as pd
from .common import config
from .common.io import saveTable


def dashboard(credit, market, counterparty):
    stressAdverse = pd.read_csv(config.tabDir / "creditStress.csv").set_index("scenario").loc["adverse", "coutDuRisquePct"]
    coll = counterparty["mesures"]["Compensation + collatéral (MPOR 10 j)"]
    rows = [
        ("Marché", "VaR historique 99 % 1 j", market["var99Historique"], config.riskLimits["marketVar99_1d"]),
        ("Marché", "Pire perte de stress", market["pireStress"], config.riskLimits["marketStressLoss"]),
        ("Contrepartie", "Pic de PFE 97,5 % (compensé, collatéralisé)", coll["pfePic"], config.riskLimits["counterpartyPfePeak"]),
        (
            "Contrepartie",
            "CVA (compensé, non collatéralisé)",
            counterparty["mesures"]["Compensation"]["cva"],
            config.riskLimits["counterpartyCva"],
        ),
        ("Crédit", "Coût du risque, scénario adverse (%)", stressAdverse, config.riskLimits["creditCostOfRiskPct"]),
    ]
    t = pd.DataFrame(rows, columns=["risque", "indicateur", "valeur", "limite"])
    t["consommation"] = t["valeur"] / t["limite"]
    t["statut"] = pd.cut(
        t["consommation"], [-1, config.alertThreshold, 1.0, 1e9], labels=["VERT", "ORANGE", "ROUGE"], right=False
    ).astype(str)
    return saveTable(t, "riskAppetiteDashboard")
