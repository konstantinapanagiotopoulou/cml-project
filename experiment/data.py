"""Linear data-generating process, with common random draws across gamma."""

from dataclasses import dataclass
import numpy as np


@dataclass(frozen=True)
class SimulationData:
    """Store observables and oracle quantities; oracle values never train models."""

    x: np.ndarray
    treatment: np.ndarray
    outcome: np.ndarray
    propensity: np.ndarray
    mu0: np.ndarray
    mu1: np.ndarray
    noise: np.ndarray


def generate_data(n: int, gamma: float, seed: int, *, tau: float = 2.0,
                  assignment_strength: float = 1.0) -> SimulationData:
    """Generate ten independent standard-normal covariates and binary treatment.

    The first five covariates are confounders; the last five are outcome-only.
    Each block's sum is divided by sqrt(5), giving population variance one.
    Treatment follows sigmoid(a * confounder_score), and Y(1) = Y(0) + tau.
    Reusing a seed across gamma holds X, treatment, and noise exactly fixed.
    Normalization is analytical, not estimated separately in each dataset.
    """
    if n < 1 or not np.isfinite(gamma) or gamma < 0:
        raise ValueError('n must be positive and gamma finite and nonnegative.')
    rng = np.random.default_rng(seed)
    x = rng.standard_normal((n, 10))
    confounder_score = x[:, :5].sum(axis=1) / np.sqrt(5)
    outcome_only_score = x[:, 5:].sum(axis=1) / np.sqrt(5)
    logits = assignment_strength * confounder_score
    propensity = np.exp(-np.logaddexp(0, -logits))
    treatment = rng.binomial(1, propensity)
    noise = rng.standard_normal(n)
    mu0 = confounder_score + gamma * outcome_only_score
    mu1 = mu0 + tau
    outcome = mu0 + tau * treatment + noise
    return SimulationData(x, treatment, outcome, propensity, mu0, mu1, noise)