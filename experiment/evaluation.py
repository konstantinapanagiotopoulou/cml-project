"""ATE estimates and Monte Carlo summaries, separate from model fitting."""

import numpy as np
import pandas as pd
import torch

from .models import CausalNetwork, stabilized_propensity


def estimate_effects(model: CausalNetwork, test_x: np.ndarray) -> dict[str, float]:
    """Average raw effects over test covariates; also return targeted adjustment.

    The targeted estimate is mean(mu1 - mu0 + epsilon * [1/p + 1/(1-p)]).
    It uses the same stabilized propensity as the training objective. Test
    outcomes and oracle potential outcomes are never passed to this function.

    Args:
        model: Fitted CPU network; switched to evaluation mode in place.
        test_x: Independent test covariates, shape (n_test, 10); no outcomes.

    Returns:
        dict[str, float]: Mean predicted effect under 'raw', plus 'adjusted'
        when the model has a targeted epsilon parameter. Values are in
        original outcome units.

    Raises:
        FloatingPointError: If an estimated ATE is nonfinite.
    """
    model.eval()
    with torch.no_grad():
        outputs = model(torch.as_tensor(test_x, dtype=torch.float32))
        raw_effect = outputs['mu1'] - outputs['mu0']
        estimates = {'raw': raw_effect.mean().item()}
        if model.epsilon is not None:
            propensity = stabilized_propensity(outputs['logits'])
            adjusted = raw_effect + model.epsilon * (1 / propensity + 1 / (1 - propensity))
            estimates['adjusted'] = adjusted.mean().item()
    if not all(np.isfinite(value) for value in estimates.values()):
        raise FloatingPointError('Nonfinite test-set ATE estimate.')
    return estimates


def summarize_results(results: pd.DataFrame) -> pd.DataFrame:
    """Summarize ATE bias and RMSE across repetitions, with Monte Carlo precision.

    Bias MCSE is the sample standard deviation of errors divided by sqrt(R).
    RMSE MCSE uses the delta method and is only a rough pilot diagnostic.
    One-repetition smoke runs have undefined Monte Carlo standard errors.

    Args:
        results: Replication-level DataFrame with gamma, method, role, ate, and
            true_ate columns; one row per estimate.

    Returns:
        pd.DataFrame: One row per (gamma, method, role), with repetitions,
        mean_ate, bias, rmse, bias_mcse, and rmse_mcse. Bias and RMSE
        are in outcome units. MCSE is NaN for one replication; RMSE
        MCSE is also NaN when RMSE is zero.
    """
    rows = []
    for (gamma, method, role), group in results.groupby(['gamma', 'method', 'role'], sort=False):
        errors = group['ate'].to_numpy() - group['true_ate'].to_numpy()
        n = len(errors)
        rmse = np.sqrt(np.mean(errors ** 2))
        bias_mcse = np.std(errors, ddof=1) / np.sqrt(n) if n > 1 else np.nan
        rmse_mcse = (np.std(errors ** 2, ddof=1) / (2 * rmse * np.sqrt(n))
                     if n > 1 and rmse > 0 else np.nan)
        rows.append({'gamma': gamma, 'method': method, 'role': role, 'repetitions': n,
                     'mean_ate': group['ate'].mean(), 'bias': errors.mean(),
                     'rmse': rmse, 'bias_mcse': bias_mcse, 'rmse_mcse': rmse_mcse})
    return pd.DataFrame(rows)

def paired_squared_errors(results: pd.DataFrame) -> pd.DataFrame:
    """Match basic Dragonnet and TARNet by repetition and gamma, then subtract errors.

    Return Dragonnet squared ATE error minus TARNet squared ATE error. Negative
    differences favor Dragonnet. Also retain signed-error differences for bias.
    Reject missing pairs, duplicates, and nonfinite
    estimates so the comparison cannot silently use different simulated samples.

    Args:
        results: DataFrame with repetition, gamma, method, ate, and true_ate;
            includes 'tarnet_raw' and 'dragonnet_raw' for every pair.

    Returns:
        pd.DataFrame: One row per (repetition, gamma), containing each
        method's squared error, difference (Dragonnet minus TARNet, in
        squared outcome units), and error_difference (signed-error
        difference in outcome units).

    Raises:
        ValueError: If pairs are absent, incomplete, duplicated, nonfinite,
            or do not share a common true ATE.
    """
    methods = ('tarnet_raw', 'dragonnet_raw')
    selected = results[results.method.isin(methods)].copy()
    if selected.empty:
        raise ValueError('No TARNet/Dragonnet estimates are available.')
    if selected.duplicated(['repetition', 'gamma', 'method']).any():
        raise ValueError('Duplicate model estimates within a repetition and gamma.')
    if selected.true_ate.nunique(dropna=False) != 1:
        raise ValueError('Paired comparison requires a common true ATE.')
    if not np.isfinite(selected[['ate', 'true_ate']].to_numpy()).all():
        raise ValueError('ATE estimates and the true ATE must be finite.')
    selected['error'] = selected.ate - selected.true_ate
    selected['squared_error'] = selected.error ** 2
    paired = selected.pivot(index=['repetition', 'gamma'], columns='method', values='squared_error')
    if not all(method in paired.columns for method in methods) or paired.isna().any().any():
        raise ValueError('Every repetition and gamma must contain both models.')
    paired['difference'] = paired.dragonnet_raw - paired.tarnet_raw
    signed = selected.pivot(index=['repetition', 'gamma'], columns='method', values='error')
    paired['error_difference'] = signed.dragonnet_raw - signed.tarnet_raw
    return paired.reset_index().rename_axis(columns=None)


def summarize_paired_errors(paired: pd.DataFrame) -> pd.DataFrame:
    """Summarize paired differences in squared error and signed bias with MCSE.

    MCSE is the sample standard deviation of within-dataset differences divided
    by sqrt(R). It describes simulation precision, not an individual ATE's SE.
    A negative bias difference means a lower signed bias, not necessarily a
    smaller absolute bias; interpret it alongside the models' own biases.

    Args:
        paired: Output of paired_squared_errors, with gamma, difference, and
            error_difference columns.

    Returns:
        pd.DataFrame: Per-gamma repetitions, mean_difference (MSE
        difference), mcse, bias_difference, and bias_mcse. Each MCSE
        uses the sample standard deviation divided by sqrt(R); it is
        NaN for one pair.
    """
    rows = []
    for gamma, group in paired.groupby('gamma', sort=True):
        difference = group.difference
        rows.append({'gamma': gamma, 'repetitions': len(group),
                     'mean_difference': difference.mean(),
                     'mcse': difference.std(ddof=1) / np.sqrt(len(group)),
                     'bias_difference': group.error_difference.mean(),
                     'bias_mcse': group.error_difference.std(ddof=1) / np.sqrt(len(group))})
    return pd.DataFrame(rows)


def compare_gamma_endpoints(paired: pd.DataFrame) -> dict[str, float]:
    """Compare highest-minus-lowest gamma differences within the same repetitions.

    Positive change means Dragonnet's relative advantage shrinks (or its
    disadvantage grows). Pairing across gamma respects the common random draws.
    This endpoint comparison does not establish a monotonic trend between them.

    Args:
        paired: Paired-error DataFrame with repetition, gamma, and difference;
            endpoint scenarios must contain matching repetitions.

    Returns:
        dict[str, float]: gamma_low, gamma_high, repetitions, mean_change,
        and mcse for highest-minus-lowest gamma paired MSE differences.
        Change and MCSE are in squared outcome units; MCSE is NaN
        for a single matched repetition.

    Raises:
        ValueError: If fewer than two gamma values exist or endpoint
            repetitions do not match.
    """
    low, high = paired.gamma.min(), paired.gamma.max()
    if low == high:
        raise ValueError('At least two gamma values are needed for an endpoint comparison.')
    endpoints = paired[paired.gamma.isin([low, high])].pivot(
        index='repetition', columns='gamma', values='difference')
    if endpoints.isna().any().any():
        raise ValueError('Endpoint gamma values must have matching repetitions.')
    change = endpoints[high] - endpoints[low]
    return {'gamma_low': float(low), 'gamma_high': float(high),
            'repetitions': len(change), 'mean_change': change.mean(),
            'mcse': change.std(ddof=1) / np.sqrt(len(change))}
