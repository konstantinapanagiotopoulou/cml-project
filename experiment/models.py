"""Networks and losses adapted from Bernard Koch's Tutorial 4.

Source: https://colab.research.google.com/drive/1NHYTbvGq-cWyy-mm0TrBH2rAmMqtcgPJ
See SOURCES.md for attribution, license, and documented implementation changes.
"""

import torch
from torch import nn
from torch.nn import functional as F


class CausalNetwork(nn.Module):
    """Share three ReLU layers across two outcome heads and an optional propensity.

    All variants use identical outcome architectures. The targeted variant adds
    one scalar epsilon; it has no additional outcome or propensity layers.
    """

    def __init__(self, variant: str, shared_width: int = 200,
                 outcome_width: int = 100):
        """Construct TARNet, basic Dragonnet, or targeted Dragonnet for ten inputs.

        Args:
            variant: One of 'tarnet', 'dragonnet', or 'targeted_dragonnet'.
            shared_width: Units in each of the three shared hidden layers.
            outcome_width: Units in each of the two hidden layers per outcome head.

        Returns:
            None: Initializes the network in place.

        Raises:
            ValueError: If variant is not supported.
        """
        super().__init__()
        if variant not in ('tarnet', 'dragonnet', 'targeted_dragonnet'):
            raise ValueError(f'Unknown model variant: {variant}')
        self.variant = variant
        self.shared = nn.Sequential(
            nn.Linear(10, shared_width), nn.ReLU(),
            nn.Linear(shared_width, shared_width), nn.ReLU(),
            nn.Linear(shared_width, shared_width), nn.ReLU(),
        )
        self.y0 = self._outcome_head(shared_width, outcome_width)
        self.y1 = self._outcome_head(shared_width, outcome_width)
        self.propensity = (nn.Linear(shared_width, 1) if variant != 'tarnet' else None)
        if variant == 'targeted_dragonnet':
            self.epsilon = nn.Parameter(torch.zeros(()))
        else:
            self.register_parameter('epsilon', None)

    @staticmethod
    def _outcome_head(input_width: int, hidden_width: int) -> nn.Sequential:
        """Create two hidden ReLU layers followed by a linear scalar output.

        Args:
            input_width: Number of input representation features.
            hidden_width: Units in each hidden layer.

        Returns:
            nn.Sequential: Two ReLU hidden layers and one linear output unit.
        """
        return nn.Sequential(
            nn.Linear(input_width, hidden_width), nn.ReLU(),
            nn.Linear(hidden_width, hidden_width), nn.ReLU(),
            nn.Linear(hidden_width, 1),
        )

    def forward(self, x: torch.Tensor) -> dict[str, torch.Tensor]:
        """Return potential-outcome predictions and, when present, propensity logits.

        Args:
            x: Float tensor of covariates with shape (batch_size, 10).

        Returns:
            dict[str, torch.Tensor]: Length-batch_size predictions under keys
            'mu0' and 'mu1', plus 'logits' for Dragonnet variants. These
            outcome predictions do not yet include the targeted adjustment.
        """
        representation = self.shared(x)
        outputs = {'mu0': self.y0(representation).squeeze(-1),
                   'mu1': self.y1(representation).squeeze(-1)}
        if self.propensity is not None:
            outputs['logits'] = self.propensity(representation).squeeze(-1)
        return outputs


def stabilized_propensity(logits: torch.Tensor) -> torch.Tensor:
    """Apply the tutorial's probability stabilization consistently in fit and test.

    Args:
        logits: Tensor of unconstrained treatment logits; any shape is preserved.

    Returns:
        torch.Tensor: Stabilized probabilities (sigmoid(logits) + 0.01) /
        1.02, bounded away from zero and one.
    """
    return (torch.sigmoid(logits) + 0.01) / 1.02


def calculate_loss(model: CausalNetwork, outputs: dict[str, torch.Tensor],
                   outcome: torch.Tensor, treatment: torch.Tensor,
                   alpha: float, beta: float) -> tuple[torch.Tensor, dict[str, torch.Tensor]]:
    """Compute mean factual MSE, treatment BCE, and optional targeted MSE.

    Averaging every component gives loss weights a consistent interpretation
    across batch sizes. Only the observed treatment head receives factual loss.
    No L2 penalty is added: Tutorial 4's active optimizer has no weight decay.

    Args:
        model: Network whose variant determines the active loss components.
        outputs: Forward-pass dictionary with 'mu0', 'mu1', and optional 'logits'.
        outcome: Observed outcomes, shape (batch_size,).
        treatment: Binary treatment indicators, shape (batch_size,).
        alpha: Weight on treatment binary cross-entropy for Dragonnet variants.
        beta: Weight on targeted factual MSE when model.epsilon is present.

    Returns:
        tuple[torch.Tensor, dict[str, torch.Tensor]]: Scalar weighted total
        loss and unweighted scalar components keyed by 'outcome',
        'treatment', and 'targeted'; inactive components are zero.
    """
    factual = (1 - treatment) * outputs['mu0'] + treatment * outputs['mu1']
    zero = outcome.new_zeros(())
    components = {'outcome': F.mse_loss(factual, outcome),
                  'treatment': zero, 'targeted': zero}
    if 'logits' in outputs:
        propensity = stabilized_propensity(outputs['logits'])
        components['treatment'] = F.binary_cross_entropy(propensity, treatment)
        if model.epsilon is not None:
            clever_covariate = treatment / propensity - (1 - treatment) / (1 - propensity)
            adjusted = factual + model.epsilon * clever_covariate
            components['targeted'] = F.mse_loss(adjusted, outcome)
    total = components['outcome'] + alpha * components['treatment'] + beta * components['targeted']
    return total, components