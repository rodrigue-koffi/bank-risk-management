import numpy as np
import pytest
from riskbank.counterparty import curve as curveModule, hullWhite, exposure, cvaSaccr
from riskbank.common import config


@pytest.fixture(scope="module")
def model():
    c = curveModule.Curve([0.025, 0.026, 0.028, 0.031, 0.031])
    return hullWhite.HullWhite(c, 0.05, 0.007)


def testBondPriceAtZeroMatchesCurve(model):
    r0 = model.phi(0.0)
    assert model.bond(0.0, 5.0, np.array([r0]))[0, 0] == pytest.approx(model.curve.discount(5.0), rel=1e-6)


def testParSwapHasZeroValue(model):
    k = exposure.parRate(model.curve, 10)
    v = exposure.swapValue(model, 0.0, np.array([model.phi(0.0)]), 1e6, 1, 10, k)
    assert abs(v[0]) < 1.0


def testCvaIncreasesWithSpread():
    t = np.linspace(0, 5, 61)
    ee = np.full_like(t, 1e6)
    c = curveModule.Curve([0.02] * 5)
    assert cvaSaccr.cva(t, ee, c, spread=0.02) > cvaSaccr.cva(t, ee, c, spread=0.01)


def testSaccrMarginedBelowUnmargined():
    assert cvaSaccr.saccr(config.swaps, 0.0, margined=True)["ead"] < cvaSaccr.saccr(config.swaps, 0.0)["ead"]
