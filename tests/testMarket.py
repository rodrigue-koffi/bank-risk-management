import numpy as np
import pandas as pd
import pytest
from riskbank.market import var, backtest, stress


def testHistoricalVarNormal():
    x = np.random.default_rng(1).standard_normal(200_000)
    assert var.historicalVar(x, 0.99) == pytest.approx(2.326, abs=0.03)
    assert var.historicalEs(x, 0.975) == pytest.approx(2.338, abs=0.03)  # ES 97,5 % ≈ VaR 99 % en loi normale


def testEulerAllocationSumsToVar():
    cov = pd.DataFrame([[0.0004, 0.0001], [0.0001, 0.0009]], index=list("ab"), columns=list("ab"))
    pos = pd.Series({"a": 1e6, "b": -5e5})
    p = var.parametricVar(cov, pos)
    assert p["componentVar"].sum() == pytest.approx(p["var"])


def testKupiecAcceptsCorrectModel():
    e = np.zeros(1000)
    e[::100] = 1  # exactement 1 %
    assert backtest.kupiec(e)["pValeurKupiec"] > 0.9


def testTrafficLight():
    assert backtest.trafficLight(4) == ("vert", 3)
    assert backtest.trafficLight(7)[0] == "orange"
    assert backtest.trafficLight(12) == ("rouge", 4.0)


def testUsdJpyShockSign():
    # dollar +10 % contre yen : une position longue USDJPY de 1 M gagne 1 − 1/1,1
    assert stress.priceShockPnl({"USDJPY": 0.10}, {"USDJPY": 1e6})["USDJPY"] == pytest.approx(1e6 * (1 - 1 / 1.1))
