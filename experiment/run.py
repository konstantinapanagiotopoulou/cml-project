"""Command-line runner: python -m experiment.run --output output/experiment/final_100."""

import argparse
import fcntl
from dataclasses import asdict, replace
from datetime import datetime, timezone
import importlib.metadata
import json
from pathlib import Path
import platform
import time

import numpy as np
import pandas as pd
import torch

from .config import ExperimentConfig
from .data import generate_data
from .evaluation import estimate_effects, summarize_results
from .training import fit_model, split_indices

VARIANTS = ('tarnet', 'dragonnet', 'targeted_dragonnet')


def repetition_seeds(base_seed: int, repetition: int) -> dict[str, int]:
    """Allocate independent streams for data, test covariates, split, and weights.

    Args:
        base_seed: Master integer seed for the experiment.
        repetition: Zero-based replication index.

    Returns:
        dict[str, int]: Reproducible integer seeds keyed by 'data', 'test',
        'split', and 'model'.
    """
    values = np.random.SeedSequence([base_seed, repetition]).generate_state(4)
    return dict(zip(('data', 'test', 'split', 'model'), map(int, values)))


def data_diagnostics(data, train_indices, validation_indices) -> dict:
    """Record treatment balance and true propensity overlap for each replication.

    Args:
        data: SimulationData with treatment indicators and true propensities.
        train_indices: Training row indices.
        validation_indices: Validation row indices.

    Returns:
        dict: Training/validation sample and treated counts, plus the
        minimum, maximum, and 2.5th/97.5th percentiles of true propensities
        across the full dataset.
    """
    return {'train_n': len(train_indices), 'validation_n': len(validation_indices),
            'train_treated': int(data.treatment[train_indices].sum()),
            'validation_treated': int(data.treatment[validation_indices].sum()),
            'propensity_min': float(data.propensity.min()),
            'propensity_max': float(data.propensity.max()),
            'propensity_q025': float(np.quantile(data.propensity, .025)),
            'propensity_q975': float(np.quantile(data.propensity, .975))}


def _write_json(path: Path, contents: dict) -> None:
    """Atomically replace JSON so interruption cannot leave a partial checkpoint.

    Args:
        path: Destination JSON path; its parent directory must exist.
        contents: JSON-serializable dictionary to write.

    Returns:
        None: Replaces path using a temporary sibling file.
    """
    temporary = path.with_suffix(path.suffix + '.tmp')
    temporary.write_text(json.dumps(contents, indent=2) + '\n')
    temporary.replace(path)


def _write_frame(path: Path, frame: pd.DataFrame) -> None:
    """Atomically replace a CSV snapshot, preserving the previous complete file.

    Args:
        path: Destination CSV path; its parent directory must exist.
        frame: DataFrame to serialize without its row index.

    Returns:
        None: Replaces path using a temporary sibling file.
    """
    temporary = path.with_suffix(path.suffix + '.tmp')
    frame.to_csv(temporary, index=False)
    temporary.replace(path)


def _save_progress(output: Path, state: dict) -> None:
    """Commit completed fits together, then refresh human-readable CSV snapshots.

    Args:
        output: Existing run directory receiving the checkpoint and CSV files.
        state: Dictionary containing 'results', 'fits', and 'diagnostics' lists.

    Returns:
        None: Writes checkpoint.json first, then nonempty estimates.csv,
        fits.csv, and data_diagnostics.csv snapshots.
    """
    _write_json(output / 'checkpoint.json', state)
    for key, filename in (('results', 'estimates.csv'), ('fits', 'fits.csv'),
                          ('diagnostics', 'data_diagnostics.csv')):
        if state[key]:
            _write_frame(output / filename, pd.DataFrame(state[key]))


def run_experiment(config: ExperimentConfig, output: Path, *, resume: bool = False) -> pd.DataFrame:
    """Run or resume an experiment, retaining each fully completed fit.

    Resume requires the same configuration and numerical package versions.
    An interrupted fit restarts; completed fits are skipped. A process lock
    prevents two runners from writing to the same output directory at once.

    Args:
        config: ExperimentConfig specifying the DGP, scenarios, fitting, and seeds.
        output: Run directory; must be new unless resuming an existing run.
        resume: Whether to load the existing manifest and checkpoint and skip
            completed fits; configuration and numerical versions must match.

    Returns:
        pd.DataFrame: Replication-level estimates with repetition, gamma,
        method, role, ate, true_ate, and error columns. Saves fit histories,
        checkpoints, diagnostics, summaries, and the run manifest to output.

    Raises:
        FileExistsError: If a new run targets an existing output directory.
        ValueError: If resume files, configuration, or versions are invalid.
        RuntimeError: If another process holds the run directory lock.
    """
    output = Path(output)
    if resume:
        if not (output / 'manifest.json').exists() or not (output / 'checkpoint.json').exists():
            raise ValueError('Resume requires this runner\'s manifest and checkpoint files.')
    else:
        output.mkdir(parents=True, exist_ok=False)
    with (output / '.run.lock').open('a') as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError as error:
            raise RuntimeError(f'Another experiment process is using {output}') from error
        return _run_experiment(config, output, resume=resume)


def _run_experiment(config: ExperimentConfig, output: Path, *, resume: bool) -> pd.DataFrame:
    """Execute the locked runner using its atomic checkpoint as the source of progress.

    Args:
        config: ExperimentConfig specifying the DGP, scenarios, fitting, and seeds.
        output: Existing run directory whose lock is already held by the caller.
        resume: Whether to load the existing manifest and checkpoint and skip
            completed fits; configuration and numerical versions must match.

    Returns:
        pd.DataFrame: Replication-level estimates with repetition, gamma,
        method, role, ate, true_ate, and error columns. Saves fit histories,
        checkpoints, diagnostics, summaries, and the run manifest to output.

    Notes:
        This internal function assumes run_experiment holds the file lock.
        It sets Torch thread count and deterministic-algorithm mode globally.
        Failures update the manifest before being propagated to the caller.
    """
    (output / 'histories').mkdir(exist_ok=True)
    torch.set_num_threads(config.torch_threads)
    torch.use_deterministic_algorithms(True)
    versions = {p: importlib.metadata.version(p) for p in ('torch', 'numpy', 'pandas')}
    manifest_path = output / 'manifest.json'
    expected_config = json.loads(json.dumps(asdict(config)))
    if resume:
        manifest = json.loads(manifest_path.read_text())
        if manifest['config'] != expected_config or manifest['versions'] != versions:
            raise ValueError('Configuration or package versions differ from the saved run.')
        state = json.loads((output / 'checkpoint.json').read_text())
        if manifest['status'] == 'complete':
            print('Run already complete; no models retrained.', flush=True)
            return pd.DataFrame(state['results'])
        print(f"Resuming: {len(state['fits'])} fits already completed.", flush=True)
    else:
        manifest = {'config': expected_config,
                    'started_utc': datetime.now(timezone.utc).isoformat(),
                    'python': platform.python_version(), 'platform': platform.platform(),
                    'versions': versions,
                    'seeds': [repetition_seeds(config.seed, r) for r in range(config.repetitions)],
                    'source': 'https://colab.research.google.com/drive/1NHYTbvGq-cWyy-mm0TrBH2rAmMqtcgPJ'}
        state = {'results': [], 'fits': [], 'diagnostics': []}
    manifest['status'] = 'running'
    manifest.pop('error', None)
    _write_json(manifest_path, manifest)
    _save_progress(output, state)
    results, fits, diagnostics = state['results'], state['fits'], state['diagnostics']
    completed = {(f['repetition'], f['gamma'], f['variant']) for f in fits}
    diagnosed = {(d['repetition'], d['gamma']) for d in diagnostics}
    previous_elapsed = manifest.get('elapsed_seconds', 0)
    started = time.perf_counter()
    try:
        for repetition in range(config.repetitions):
            seeds = repetition_seeds(config.seed, repetition)
            train_indices, validation_indices = split_indices(
                config.n_total, config.validation_fraction, seeds['split'])
            test_x = np.random.default_rng(seeds['test']).standard_normal((config.n_test, 10))
            for gamma in config.gammas:
                if all((repetition, gamma, variant) in completed for variant in VARIANTS):
                    continue
                data = generate_data(config.n_total, gamma, seeds['data'], tau=config.tau,
                                     assignment_strength=config.assignment_strength)
                if (repetition, gamma) not in diagnosed:
                    diagnostics.append({'repetition': repetition, 'gamma': gamma,
                                        **data_diagnostics(data, train_indices, validation_indices)})
                    diagnosed.add((repetition, gamma))
                for variant in VARIANTS:
                    if (repetition, gamma, variant) in completed:
                        continue
                    fit_started = time.perf_counter()
                    model, history, metadata = fit_model(
                        data, variant, config, train_indices, validation_indices, seeds['model'])
                    history_name = f'rep_{repetition:03d}_gamma_{gamma:g}_{variant}.csv'
                    _write_frame(output / 'histories' / history_name, history)
                    estimates = estimate_effects(model, test_x)
                    for kind, estimate in estimates.items():
                        supplementary = variant == 'targeted_dragonnet' and kind == 'raw'
                        results.append({'repetition': repetition, 'gamma': gamma,
                                        'method': f'{variant}_{kind}',
                                        'role': 'supplementary' if supplementary else 'main',
                                        'ate': estimate, 'true_ate': config.tau,
                                        'error': estimate - config.tau})
                    fits.append({'repetition': repetition, 'gamma': gamma, 'variant': variant,
                                 **metadata, 'seconds': time.perf_counter() - fit_started,
                                 'epsilon': model.epsilon.item() if model.epsilon is not None else None})
                    _save_progress(output, state)
                    completed.add((repetition, gamma, variant))
                    print(f'repetition {repetition + 1}/{config.repetitions}, gamma={gamma:g}, '
                          f'{variant}: best epoch {metadata["best_epoch"]}, '
                          f'ATE={estimates}', flush=True)
        result_frame = pd.DataFrame(results)
        summary = summarize_results(result_frame)
        _write_frame(output / 'summary_main.csv', summary[summary.role == 'main'])
        _write_frame(output / 'summary_supplementary.csv', summary[summary.role == 'supplementary'])
        manifest['status'] = 'complete'
        return result_frame
    except BaseException as error:
        manifest['status'] = 'interrupted' if isinstance(error, KeyboardInterrupt) else 'failed'
        manifest['error'] = repr(error)
        raise
    finally:
        manifest['elapsed_seconds'] = previous_elapsed + time.perf_counter() - started
        _write_json(manifest_path, manifest)


def main() -> None:
    """Run the 100-repetition experiment, or a miniature execution check.

    Args:
        None.

    Returns:
        None: Parses process command-line arguments and writes a full or
        smoke experiment to --output; --resume continues a compatible run.

    Notes:
        --smoke uses one replication, two gamma values, and three epochs
        for execution checks; its results are not scientific evidence.
    """
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True, help='A new output directory, or the existing directory with --resume.')
    parser.add_argument('--smoke', action='store_true', help='Tiny execution check; not scientific results.')
    parser.add_argument('--resume', action='store_true', help='Skip completed fits in the same run.')
    args = parser.parse_args()
    config = ExperimentConfig()
    if args.smoke:
        config = replace(config, n_total=100, n_test=200, gammas=(0.0, 1.0),
                         repetitions=1, max_epochs=3)
    run_experiment(config, args.output, resume=args.resume)


if __name__ == '__main__':
    main()