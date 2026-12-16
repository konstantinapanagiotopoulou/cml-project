"""Verify interrupted experiments resume without losing or duplicating fits."""

from dataclasses import replace
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import pandas as pd

from experiment.config import ExperimentConfig
from experiment.run import run_experiment
from experiment.training import fit_model


class ResumeTests(unittest.TestCase):
    """Exercise checkpoint recovery using real, very short model fits."""

    def setUp(self):
        """Use a tiny configuration whose three fits finish in under a second.

        Args:
            None.

        Returns:
            None: Initializes the test fixture before each test method.
        """
        self.config = replace(ExperimentConfig(), n_total=30, n_test=20,
                              gammas=(0.0,), repetitions=1, max_epochs=1)

    def test_interrupted_run_matches_uninterrupted_run(self):
        """Recover from an interruption and reconstruct CSVs from the checkpoint.

        Args:
            None.

        Returns:
            None: The unittest assertion methods raise on failure.
        """
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            resumed_path, baseline_path = root / 'resumed', root / 'baseline'
            calls = 0

            def interrupted_fit(*args, **kwargs):
                """Interrupt the second fit after the first has been checkpointed.

                Args:
                    None.

                Returns:
                    None: The unittest assertion methods raise on failure.
                """
                nonlocal calls
                calls += 1
                if calls == 2:
                    raise KeyboardInterrupt()
                return fit_model(*args, **kwargs)

            with patch('experiment.run.fit_model', side_effect=interrupted_fit):
                with self.assertRaises(KeyboardInterrupt):
                    run_experiment(self.config, resumed_path)
            manifest = json.loads((resumed_path / 'manifest.json').read_text())
            self.assertEqual(manifest['status'], 'interrupted')
            self.assertEqual(len(pd.read_csv(resumed_path / 'fits.csv')), 1)
            # CSV snapshots can be rebuilt even if interruption left them stale.
            (resumed_path / 'estimates.csv').write_text('stale snapshot\n')
            with patch('experiment.run.fit_model', wraps=fit_model) as resumed_fit:
                resumed = run_experiment(self.config, resumed_path, resume=True)
                self.assertEqual(resumed_fit.call_count, 2)
            baseline = run_experiment(self.config, baseline_path)
            pd.testing.assert_frame_equal(resumed, baseline)
            self.assertEqual(len(pd.read_csv(resumed_path / 'fits.csv')), 3)
            with patch('experiment.run.fit_model') as no_fit:
                again = run_experiment(self.config, resumed_path, resume=True)
                no_fit.assert_not_called()
            pd.testing.assert_frame_equal(again, baseline)

    def test_changed_configuration_is_rejected(self):
        """Prevent mixing estimates produced with different experiment settings.

        Args:
            None.

        Returns:
            None: The unittest assertion methods raise on failure.
        """
        with tempfile.TemporaryDirectory() as temporary:
            output = Path(temporary) / 'run'
            run_experiment(self.config, output)
            with self.assertRaises(ValueError):
                run_experiment(replace(self.config, alpha=2), output, resume=True)
