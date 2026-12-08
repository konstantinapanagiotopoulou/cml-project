"""Explicit settings for the agreed experiment; no tuning uses test-set results."""

from dataclasses import dataclass


@dataclass(frozen=True)
class ExperimentConfig:
    """Define data, training, and reproducibility settings for one experiment.

    ``n_total`` includes training and validation observations. Outcome losses
    remain in original outcome units; alpha and beta are held fixed across gamma.
    CPU execution and one Torch thread keep the experiment reproducible.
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
        """Reject settings that cannot produce valid data or training runs."""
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