"""Explicit settings for the agreed experiment; no tuning uses test-set results."""

from dataclasses import dataclass


@dataclass(frozen=True)
class ExperimentConfig:
    """Define data, training, and reproducibility settings for one experiment.

    ``n_total`` includes training and validation observations. Outcome losses
    remain in original outcome units; alpha and beta are held fixed across gamma.
    CPU execution and one Torch thread keep the experiment reproducible.

    Attributes:
        n_total: Training plus validation sample size per simulated dataset.
        n_test: Independent test covariate sample size per replication.
        validation_fraction: Fraction held out for validation, rounded up.
        gammas: Outcome-only score multipliers to compare.
        repetitions: Number of Monte Carlo replications per gamma.
        tau: Constant true treatment effect in outcome units.
        assignment_strength: Multiplier of the confounder score in the treatment logit.
        shared_width: Units per shared hidden layer.
        outcome_width: Units per hidden layer of each outcome head.
        alpha: Treatment prediction loss weight for Dragonnet variants.
        beta: Targeted loss weight for targeted Dragonnet.
        learning_rate: Initial SGD learning rate.
        momentum: SGD momentum coefficient.
        batch_size: Maximum observations per training minibatch.
        max_epochs: Maximum training epochs per fit.
        patience: Consecutive epochs without improvement before early stopping.
        scheduler_patience: ReduceLROnPlateau patience in epochs.
        scheduler_factor: Multiplicative learning-rate reduction factor.
        seed: Master seed used to derive replication-specific seeds.
        torch_threads: Number of Torch CPU threads used by the runner.
    """

    n_total: int = 2_000
    n_test: int = 10_000
    validation_fraction: float = 0.3
    gammas: tuple[float, ...] = (0.0, 0.5, 1.0, 2.0, 4.0)
    repetitions: int = 100
    tau: float = 2.0
    assignment_strength: float = 1.0
    shared_width: int = 200
    outcome_width: int = 100
    alpha: float = 1.0
    beta: float = 1.0
    learning_rate: float = 1e-5
    momentum: float = 0.9
    batch_size: int = 64
    max_epochs: int = 5_000
    patience: int = 40
    scheduler_patience: int = 10
    scheduler_factor: float = 0.5
    seed: int = 20261207
    torch_threads: int = 1

    def __post_init__(self):
        """Reject settings that cannot produce valid data or training runs.

        Args:
            None.

        Returns:
            None: Validates the initialized configuration in place.

        Raises:
            ValueError: If a checked sample size, validation fraction, gamma,
                training count, width, thread count, learning rate, or loss
                weight violates the constraints below.
        """
        if self.n_total < 10 or self.n_test < 1 or self.repetitions < 1:
            raise ValueError('Sample sizes and repetitions must be positive (n_total >= 10).')
        if not 0 < self.validation_fraction < 1:
            raise ValueError('validation_fraction must lie between zero and one.')
        if not self.gammas or any(g < 0 for g in self.gammas):
            raise ValueError('Provide at least one nonnegative gamma.')
        if min(self.batch_size, self.max_epochs, self.patience,
               self.shared_width, self.outcome_width, self.torch_threads) < 1:
            raise ValueError('Training counts and network widths must be positive.')
        if self.learning_rate <= 0 or min(self.alpha, self.beta) < 0:
            raise ValueError('Learning rate must be positive; loss weights nonnegative.')