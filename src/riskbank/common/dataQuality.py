"""Contrôles qualité des données (BCBS 239 : exactitude, complétude, actualité).

Chaque contrôle renvoie une ligne : jeu de données, contrôle, statut (OK / ALERTE / BLOQUANT),
détail. Un contrôle BLOQUANT arrête la chaîne : on ne calcule pas un risque sur une donnée fausse.
"""

import pandas as pd
from .io import saveTable
from .logger import getLogger

log = getLogger("dataQuality")


class DataQualityError(Exception):
    pass


class DataQualityReport:
    def __init__(self):
        self.rows = []

    def add(self, dataset, check, ok, detail, blocking=False):
        status = "OK" if ok else ("BLOQUANT" if blocking else "ALERTE")
        self.rows.append({"jeuDeDonnees": dataset, "controle": check, "statut": status, "detail": detail})
        if not ok:
            (log.error if blocking else log.warning)(f"{dataset} | {check} | {detail}")

    def checkCompleteness(self, df, dataset, columns, maxMissingPct=0.0, blocking=True):
        for c in columns:
            pct = 100 * df[c].isna().mean()
            self.add(dataset, f"complétude {c}", pct <= maxMissingPct, f"{pct:.2f} % manquants", blocking)

    def checkUnique(self, df, dataset, key):
        dup = int(df[key].duplicated().sum())
        self.add(dataset, f"unicité {key}", dup == 0, f"{dup} doublons", True)

    def checkRange(self, s, dataset, name, low=None, high=None, blocking=True):
        bad = 0
        if low is not None:
            bad += int((s < low).sum())
        if high is not None:
            bad += int((s > high).sum())
        self.add(dataset, f"bornes {name} [{low}, {high}]", bad == 0, f"{bad} valeurs hors bornes", blocking)

    def checkJumps(self, s, dataset, name, maxAbsLogReturn=0.25):
        import numpy as np

        r = np.log(s).diff().abs()
        n = int((r > maxAbsLogReturn).sum())
        self.add(dataset, f"sauts {name} > {maxAbsLogReturn:.0%}", n == 0, f"{n} variations suspectes", False)

    def checkFreshness(self, lastDate, dataset, asOf, maxDays):
        lag = (pd.Timestamp(asOf) - pd.Timestamp(lastDate)).days
        self.add(dataset, "actualité", lag <= maxDays, f"dernière donnée {pd.Timestamp(lastDate).date()} ({lag} j)", False)

    def finalize(self, name):
        t = pd.DataFrame(self.rows)
        saveTable(t, name)
        nBlock = int((t["statut"] == "BLOQUANT").sum())
        log.info(
            f"Qualité des données {name} : {len(t)} contrôles, {int((t['statut'] == 'ALERTE').sum())} alertes, {nBlock} bloquants"
        )
        if nBlock:
            raise DataQualityError(f"{nBlock} contrôle(s) bloquant(s), voir {name}.csv")
        return t
