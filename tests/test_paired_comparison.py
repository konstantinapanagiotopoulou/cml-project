"""Check pairing, Monte Carlo errors, and within-repetition gamma contrasts."""

import unittest
import numpy as np
import pandas as pd

from experiment.evaluation import (
    paired_squared_errors, summarize_paired_errors, compare_gamma_endpoints,
)


class PairedComparisonTests(unittest.TestCase):
    """Use known squared errors to verify comparisons independently of training."""

    def setUp(self):
        """Build deliberately unordered model rows with known paired differences.

        Args:
            None.

        Returns:
            None: Initializes the test fixture before each test method.
        """
        rows = []
        for gamma, differences in ((0, (-3, 3)), (4, (1, 5))):
            for repetition, difference in enumerate(differences):
                for method, squared_error in (('tarnet_raw', 4),
                                              ('dragonnet_raw', 4 + difference)):
                    rows.append({'repetition': repetition, 'gamma': gamma,
                                 'method': method, 'ate': 2 + np.sqrt(squared_error),
                                 'true_ate': 2})
        self.results = pd.DataFrame(rows).sample(frac=1, random_state=8)

    def test_known_comparisons_and_endpoint(self):
        """Match by identifiers and calculate uncertainty from paired differences.

        Args:
            None.

        Returns:
            None: The unittest assertion methods raise on failure.
        """
        paired = paired_squared_errors(self.results)
        summary = summarize_paired_errors(paired).set_index('gamma')
        self.assertAlmostEqual(summary.loc[0, 'mean_difference'], 0)
        self.assertAlmostEqual(summary.loc[0, 'mcse'], 3)
        self.assertAlmostEqual(summary.loc[4, 'mean_difference'], 3)
        self.assertAlmostEqual(summary.loc[4, 'mcse'], 2)
        endpoint = compare_gamma_endpoints(paired)
        self.assertAlmostEqual(endpoint['mean_change'], 3)
        self.assertAlmostEqual(endpoint['mcse'], 1)

    def test_signed_bias_pairing(self):
        """Keep bias signed: equal squared errors can hide opposite-direction biases.

        Args:
            None.

        Returns:
            None: The unittest assertion methods raise on failure.
        """
        results = pd.DataFrame([
            {'repetition': r, 'gamma': 0, 'method': method,
             'ate': estimate, 'true_ate': 2}
            for r in range(2)
            for method, estimate in (('tarnet_raw', 3), ('dragonnet_raw', 1))
        ])
        summary = summarize_paired_errors(paired_squared_errors(results)).iloc[0]
        self.assertAlmostEqual(summary.mean_difference, 0)
        self.assertAlmostEqual(summary.bias_difference, -2)
        self.assertAlmostEqual(summary.bias_mcse, 0)

    def test_missing_model_is_rejected(self):
        """Reject an incomplete pair instead of silently dropping a dataset.

        Args:
            None.

        Returns:
            None: The unittest assertion methods raise on failure.
        """
        with self.assertRaises(ValueError):
            paired_squared_errors(self.results.iloc[1:])

    def test_duplicate_model_is_rejected(self):
        """Reject repeated estimates within the same simulation cell.

        Args:
            None.

        Returns:
            None: The unittest assertion methods raise on failure.
        """
        with self.assertRaises(ValueError):
            paired_squared_errors(pd.concat([self.results, self.results.iloc[:1]]))

    def test_missing_gamma_endpoint_is_rejected(self):
        """Require both gamma endpoints for every compared repetition.

        Args:
            None.

        Returns:
            None: The unittest assertion methods raise on failure.
        """
        paired = paired_squared_errors(self.results)
        with self.assertRaises(ValueError):
            compare_gamma_endpoints(paired[~((paired.repetition == 1) & (paired.gamma == 4))])
