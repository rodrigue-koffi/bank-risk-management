"""Point d'entrée unique : exécute les trois chaînes de risque puis le tableau de bord des limites.

Usage : python -m riskbank.runAll   (depuis le dossier src, ou après pip install -e .)
"""

import time
from .common.io import saveJson
from .common.logger import getLogger
from .credit import pipeline as creditPipeline
from .market import pipeline as marketPipeline
from .counterparty import pipeline as counterpartyPipeline
from . import riskAppetite

log = getLogger("runAll")


def main():
    start = time.time()
    log.info("=== Début de la campagne de calcul ===")
    credit = creditPipeline.run(verbose=False)
    log.info("Crédit terminé")
    market, _ = marketPipeline.run(verbose=False)
    log.info("Marché terminé")
    counterparty = counterpartyPipeline.run(verbose=False)
    log.info("Contrepartie terminée")
    dash = riskAppetite.dashboard(credit, market, counterparty)
    for _, r in dash.iterrows():
        log.info(f"Limite | {r.risque:<12} | {r.indicateur:<45} | {r.consommation:6.0%} | {r.statut}")
    saveJson(
        {"credit": credit, "market": market, "counterparty": counterparty, "limites": dash.to_dict("records")}, "globalSummary"
    )
    log.info(f"=== Fin de la campagne ({time.time() - start:.0f} s) ===")


if __name__ == "__main__":
    main()
