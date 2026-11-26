"""Tests unitaires crédit : propriétés que tout validateur vérifierait."""

import numpy as np
import pandas as pd
import pytest
from riskbank.credit import capital, calibration, ifrs9, data


def testRetailCorrelationBounds():
    pdGrid = np.array([0.0003, 0.01, 0.1, 0.5])
    r = capital.retailCorrelation(pdGrid)
    assert np.all((r >= 0.03 - 1e-12) & (r <= 0.16 + 1e-12))
    assert np.all(np.diff(r) < 0)  # corrélation décroissante avec la PD


def testCapitalKnownValue():
    # PD 1 %, LGD 45 % : R = 12,16 %, K ≈ 3,66 % (calcul manuel de la formule retail « autres »)
    assert capital.capitalK(np.array([0.01]), 0.45)[0] == pytest.approx(0.0366, abs=2e-4)


def testWilsonUpperAboveEstimate():
    assert calibration.wilsonUpper(5, 100, 0.9) > 0.05


def testConditionalPdIsMonotoneInZ():
    pd12 = np.array([0.02])
    assert ifrs9.conditionalPd(pd12, -2)[0] > ifrs9.conditionalPd(pd12, 0)[0] > ifrs9.conditionalPd(pd12, 2)[0]


def testConditionalPdAveragesToUnconditional():
    z = np.random.default_rng(0).standard_normal(200_000)
    assert ifrs9.conditionalPd(np.full_like(z, 0.05), z).mean() == pytest.approx(0.05, rel=0.02)


def testCohortsExcludeAlreadyDefaulted():
    df = data.addChronology(data.load())
    coh = data.cohorts(df).merge(df[["id", "defaultDate"]], on="id")
    start = pd.to_datetime(coh["cohort"].astype(str) + "-01-01")
    assert not (coh["defaultDate"] < start).any()
