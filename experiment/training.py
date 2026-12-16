"""Training with validation-only stopping and restoration of the best weights."""

from copy import deepcopy
import numpy as np
import pandas as pd
import torch
from torch.utils.data import DataLoader, TensorDataset

from .config import ExperimentConfig
from .data import SimulationData
from .models import CausalNetwork, calculate_loss


def split_indices(n: int, validation_fraction: float, seed: int) -> tuple[np.ndarray, np.ndarray]:
    """Return reproducible training/validation indices, shared by every model.

    Args:
        n: Total number of observations.
        validation_fraction: Fraction reserved for validation, rounded up to a whole row.
        seed: Seed for the random permutation of row indices.

    Returns:
        tuple[np.ndarray, np.ndarray]: Disjoint training and validation
        indices, in that order, covering all n rows.
    """
    order = np.random.default_rng(seed).permutation(n)
    n_validation = int(np.ceil(n * validation_fraction))
    return order[n_validation:], order[:n_validation]


def as_tensors(data: SimulationData, indices: np.ndarray) -> tuple[torch.Tensor, ...]:
    """Convert only observed X, Y, and T to float32 tensors for fitting.

    Args:
        data: SimulationData containing observed covariates, outcomes, and treatment.
        indices: One-dimensional array of rows to select, in the desired order.

    Returns:
        tuple[torch.Tensor, ...]: CPU float32 tensors (X, Y, T), with
        shapes (len(indices), 10), (len(indices),), and (len(indices),).
    """
    return tuple(torch.as_tensor(values[indices], dtype=torch.float32)
                 for values in (data.x, data.outcome, data.treatment))


def fit_model(data: SimulationData, variant: str, config: ExperimentConfig,
              train_indices: np.ndarray, validation_indices: np.ndarray,
              seed: int) -> tuple[CausalNetwork, pd.DataFrame, dict]:
    """Fit one CPU model and restore the weights with lowest validation loss.

    Shared layers and outcome heads are constructed before variant-specific
    parameters, so equal seeds give identical initial outcome networks. Each
    variant receives the same minibatch order. No outcome standardization is
    applied: changing gamma therefore changes outcome-loss scale as designed.
    Validation uses the model's own full objective, averaged over observations.

    Args:
        data: Generated dataset; only observed X, Y, and T enter fitting.
        variant: One of 'tarnet', 'dragonnet', or 'targeted_dragonnet'.
        config: Architecture, optimizer, batch size, and stopping settings.
        train_indices: Rows used for gradient updates, in minibatch order.
        validation_indices: Held-out rows used for scheduling and checkpoint selection.
        seed: Torch seed for network initialization.

    Returns:
        tuple[CausalNetwork, pd.DataFrame, dict]: Model with best validation
        weights restored and evaluation mode enabled; per-epoch history
        containing learning rate, total losses, and component losses; and
        metadata with best_epoch, epochs_run, best_validation_loss, and
        hit_epoch_limit.

    Raises:
        FloatingPointError: If training or validation loss is nonfinite.
    """
    torch.manual_seed(seed)
    model = CausalNetwork(variant, config.shared_width, config.outcome_width)
    train = TensorDataset(*as_tensors(data, train_indices))
    # Match the tutorial's fixed within-epoch order; the split already permutes rows.
    loader = DataLoader(train, batch_size=config.batch_size, shuffle=False)
    validation_x, validation_y, validation_t = as_tensors(data, validation_indices)
    optimizer = torch.optim.SGD(model.parameters(), lr=config.learning_rate,
                                momentum=config.momentum)
    scheduler = torch.optim.lr_scheduler.ReduceLROnPlateau(
        optimizer, mode='min', patience=config.scheduler_patience,
        factor=config.scheduler_factor,
    )
    best_loss = np.inf
    best_state = None
    best_epoch = 0
    stale_epochs = 0
    history = []
    for epoch in range(1, config.max_epochs + 1):
        model.train()
        totals = dict.fromkeys(('total', 'outcome', 'treatment', 'targeted'), 0.0)
        for x, y, t in loader:
            optimizer.zero_grad()
            loss, components = calculate_loss(model, model(x), y, t, config.alpha, config.beta)
            if not torch.isfinite(loss):
                raise FloatingPointError(f'{variant}: nonfinite training loss at epoch {epoch}')
            loss.backward()
            optimizer.step()
            totals['total'] += loss.item() * len(x)
            for name, value in components.items():
                totals[name] += value.item() * len(x)
        model.eval()
        with torch.no_grad():
            validation_loss, validation_parts = calculate_loss(
                model, model(validation_x), validation_y, validation_t,
                config.alpha, config.beta,
            )
        score = validation_loss.item()
        if not np.isfinite(score):
            raise FloatingPointError(f'{variant}: nonfinite validation loss at epoch {epoch}')
        row = {'epoch': epoch, 'learning_rate': optimizer.param_groups[0]['lr'],
               'train_loss': totals['total'] / len(train), 'validation_loss': score}
        row.update({f'train_{name}': value / len(train)
                    for name, value in totals.items() if name != 'total'})
        row.update({f'validation_{name}': value.item()
                    for name, value in validation_parts.items()})
        history.append(row)
        scheduler.step(score)
        if score < best_loss:
            best_loss, best_epoch = score, epoch
            best_state = deepcopy(model.state_dict())
            stale_epochs = 0
        else:
            stale_epochs += 1
        if stale_epochs >= config.patience:
            break
    model.load_state_dict(best_state)
    model.eval()
    metadata = {'best_epoch': best_epoch, 'epochs_run': epoch,
                'best_validation_loss': best_loss,
                'hit_epoch_limit': epoch == config.max_epochs}
    return model, pd.DataFrame(history), metadata