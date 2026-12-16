"""Scientific invariants and integration checks for the simulation pipeline."""

from dataclasses import replace
import unittest
import numpy as np
import torch

from experiment.config import ExperimentConfig
from experiment.data import generate_data
from experiment.evaluation import estimate_effects
from experiment.models import CausalNetwork, calculate_loss
from experiment.training import fit_model, split_indices


class ExperimentTests(unittest.TestCase):
    """Check paired scenarios, factual supervision, and targeted estimation."""

    def setUp(self):
        """Use deterministic CPU execution for short numerical checks.

        Args:
            None.

        Returns:
            None: Initializes the test fixture before each test method.
        """
        torch.set_num_threads(1)
        torch.manual_seed(7)

    def test_only_gamma_changes(self):
        """Increasing gamma preserves assignment, noise, and the constant effect.

        Args:
            None.

        Returns:
            None: The unittest assertion methods raise on failure.
        """
        baseline = generate_data(2_000, 0, 7)
        stronger = generate_data(2_000, 2, 7)
        for name in ('x', 'treatment', 'noise', 'propensity'):
            np.testing.assert_array_equal(getattr(baseline, name), getattr(stronger, name))
        np.testing.assert_allclose(stronger.outcome - baseline.outcome,
                                   2 * baseline.x[:, 5:].sum(axis=1) / np.sqrt(5), atol=1e-12)
        np.testing.assert_allclose(stronger.mu1 - stronger.mu0, 2)
        np.testing.assert_allclose(stronger.outcome,
                                   np.where(stronger.treatment, stronger.mu1, stronger.mu0) + stronger.noise)

    def test_score_normalization(self):
        """Population-standardized scores have approximately unit variance in a large draw.

        Args:
            None.

        Returns:
            None: The unittest assertion methods raise on failure.
        """
        data = generate_data(100_000, 0, 8)
        self.assertAlmostEqual(np.var(data.mu0), 1, delta=.02)
        score = data.x[:, 5:].sum(axis=1) / np.sqrt(5)
        self.assertAlmostEqual(np.var(score), 1, delta=.02)

    def test_split(self):
        """The agreed split covers all 2,000 rows exactly once.

        Args:
            None.

        Returns:
            None: The unittest assertion methods raise on failure.
        """
        train, validation = split_indices(2_000, .3, 7)
        self.assertEqual((len(train), len(validation)), (1_400, 600))
        self.assertEqual(len(set(train) & set(validation)), 0)

    def test_paired_initialization(self):
        """Variant-specific heads do not change the initialized outcome network.

        Args:
            None.

        Returns:
            None: The unittest assertion methods raise on failure.
        """
        torch.manual_seed(7)
        tarnet = CausalNetwork('tarnet')
        torch.manual_seed(7)
        dragonnet = CausalNetwork('dragonnet')
        for name, value in tarnet.state_dict().items():
            torch.testing.assert_close(value, dragonnet.state_dict()[name], rtol=0, atol=0)

    def test_factual_gradients(self):
        """Control observations send factual gradients only to the control head.

        Args:
            None.

        Returns:
            None: The unittest assertion methods raise on failure.
        """
        model = CausalNetwork('tarnet')
        outputs = {'mu0': torch.tensor([1.], requires_grad=True),
                   'mu1': torch.tensor([9.], requires_grad=True)}
        loss, _ = calculate_loss(model, outputs, torch.tensor([2.]), torch.tensor([0.]), 1, 1)
        loss.backward()
        self.assertEqual(outputs['mu0'].grad.item(), -2)
        self.assertEqual(outputs['mu1'].grad.item(), 0)

    def test_loss_batch_invariance(self):
        """Duplicating observations leaves every mean loss component unchanged.

        Args:
            None.

        Returns:
            None: The unittest assertion methods raise on failure.
        """
        model = CausalNetwork('targeted_dragonnet')
        x = torch.randn(4, 10)
        y = torch.randn(4)
        t = torch.tensor([0., 1., 0., 1.])
        loss, parts = calculate_loss(model, model(x), y, t, 1, 1)
        duplicate_loss, duplicate_parts = calculate_loss(
            model, model(x.repeat(2, 1)), y.repeat(2), t.repeat(2), 1, 1)
        torch.testing.assert_close(loss, duplicate_loss)
        for name in parts:
            torch.testing.assert_close(parts[name], duplicate_parts[name])

    def test_targeted_adjustment(self):
        """With p=0.5, the targeted effect adjustment equals four times epsilon.

        Args:
            None.

        Returns:
            None: The unittest assertion methods raise on failure.
        """
        model = CausalNetwork('targeted_dragonnet')
        with torch.no_grad():
            for parameter in model.parameters():
                parameter.zero_()
            model.y1[-1].bias.fill_(2)
            model.epsilon.fill_(.25)
        estimates = estimate_effects(model, np.zeros((10, 10)))
        self.assertAlmostEqual(estimates['raw'], 2)
        self.assertAlmostEqual(estimates['adjusted'], 3)

    def test_best_validation_weights_restored(self):
        """The returned model reproduces the saved best validation objective.

        Args:
            None.

        Returns:
            None: The unittest assertion methods raise on failure.
        """
        config = replace(ExperimentConfig(), max_epochs=4)
        data = generate_data(100, 1, 7)
        train, validation = split_indices(100, .3, 7)
        model, history, metadata = fit_model(data, 'targeted_dragonnet', config, train, validation, 7)
        with torch.no_grad():
            x = torch.tensor(data.x[validation], dtype=torch.float32)
            loss, _ = calculate_loss(model, model(x),
                                     torch.tensor(data.outcome[validation], dtype=torch.float32),
                                     torch.tensor(data.treatment[validation], dtype=torch.float32), 1, 1)
        self.assertAlmostEqual(loss.item(), history.validation_loss.min(), places=6)
        self.assertAlmostEqual(loss.item(), metadata['best_validation_loss'], places=6)


if __name__ == '__main__':
    unittest.main()
