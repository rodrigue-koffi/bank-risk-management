"""Étape 2. Modèle de Hull-White à un facteur, calé exactement sur la courbe initiale.

dr = (θ(t) − a·r) dt + σ dW (probabilité risque-neutre).
Écriture r(t) = x(t) + φ(t), x processus d'Ornstein-Uhlenbeck centré, x(0) = 0 :
  x(t+Δ) = x(t)·e^{−aΔ} + σ·√((1 − e^{−2aΔ}) / (2a))·Z     (simulation exacte, sans biais de pas)
  φ(t) = f(0,t) + σ²/(2a²)·(1 − e^{−at})²
Prix zéro-coupon en t (formule fermée) :
  P(t,T) = P(0,T)/P(0,t) · exp( B·f(0,t) − σ²/(4a)·(1 − e^{−2at})·B² − B·r(t) ),  B = (1 − e^{−a(T−t)})/a
"""

import numpy as np
from ..common import config


class HullWhite:
    def __init__(self, curve, a, sigma):
        self.curve, self.a, self.sigma = curve, a, sigma

    def b(self, t, T):
        return (1 - np.exp(-self.a * (T - t))) / self.a

    def phi(self, t):
        return self.curve.forward(t) + self.sigma**2 / (2 * self.a**2) * (1 - np.exp(-self.a * t)) ** 2

    def stepX(self, x, dt, z):
        a, s = self.a, self.sigma
        return x * np.exp(-a * dt) + s * np.sqrt((1 - np.exp(-2 * a * dt)) / (2 * a)) * z

    def simulateX(self, times, nSims, seed=config.seed):
        rng = np.random.default_rng(seed)
        x = np.zeros((nSims, len(times)))
        for i in range(1, len(times)):
            x[:, i] = self.stepX(x[:, i - 1], times[i] - times[i - 1], rng.standard_normal(nSims))
        return x

    def bond(self, t, T, r):
        """P(t,T) pour un vecteur de taux courts r(t)."""
        T = np.asarray(T, dtype=float)
        if np.isscalar(T) or T.ndim == 0:
            T = np.array([T])
        B = self.b(t, T)[None, :]
        p0 = self.curve.discount(T)[None, :] / self.curve.discount(t)
        lnA = B * self.curve.forward(t) - self.sigma**2 / (4 * self.a) * (1 - np.exp(-2 * self.a * t)) * B**2
        return p0 * np.exp(lnA - B * np.asarray(r)[:, None])
