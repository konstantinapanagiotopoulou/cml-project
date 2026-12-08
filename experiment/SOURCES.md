# 📚 **Sources and adaptations**

The neural architectures and targeted-regularization construction follow:

> Koch, B. J., Sainburg, T., Geraldo Bastías, P., Jiang, S., Sun, Y., & Foster, J. (2023). *A primer on deep learning for causal inference*. https://arxiv.org/abs/2110.04442v2

- Companion repository: https://github.com/kochbj/Deep-Learning-for-Causal-Inference
- Primary implementation: Bernard Koch, *Tutorial 4: Uncertainty and Interpretation*,
  https://colab.research.google.com/drive/1NHYTbvGq-cWyy-mm0TrBH2rAmMqtcgPJ
- Tutorial 4 credits its PyTorch implementation to Faraz Mah's code:
  https://github.com/farazmah/dragonnet-pytorch

Koch's tutorial states that it is licensed under **Creative Commons Attribution–NonCommercial–ShareAlike 4.0 International**: https://creativecommons.org/licenses/by-nc-sa/4.0/. The tutorial-derived adaptations in `models.py` and `training.py` are provided under that same license. However, **the code here was _adapted_ with OpenAI Codex assistance** for this project.

## 👣 **What follows Tutorial 4**

- Three shared layers of 200 units, two hidden layers of 100 units per outcome head, ReLU activations, and linear outcome outputs.
- Single-neuron propensity head with sigmoid probability.
- Probability stabilization `(sigmoid(logit) + 0.01) / 1.02`.
- Factual outcome loss, treatment prediction loss, and optional targeted loss.
- SGD, momentum 0.9, initial learning rate 1e-5, batch size 64, example maximum 500 epochs, validation fraction 0.3, early-stopping patience 40, and scheduler patience equal to 10 with factor 0.5. Fixed minibatch order follows the tutorial.
- Tutorial 4's active optimizer uses no L2 weight decay.

## ✨ **What was adapted**

- TARNet uses the same _three_ shared layers as Dragonnet. This differs from the primer's shorter two-shared-layer TARNet example to ensure identical outcome architecture in our comparison.
- Every loss is averaged over observations. Tutorial 4 sums squared errors but uses a mean BCE.
- The adjustment targeted Dragonnet uses, $\epsilon$, is one directly learned scalar initialized at zero, rather than a linear layer fed the constant 1: $\text{w} \times 1 + \text{b}$.
- Learning rate is configurable, not hardcoded inside the optimizer.
- Stop after 40 consecutive epochs without improvement and restore the best validation weights. The tutorial does not restore its best weights.
- Regarding targeted asjustment in Dragonnet, the same stabilized probabilities are used in training _and_ prediction. The tutorial uses the original unstabilized probabilities for adjusted predictions.
- Validation objectives are evaluated over all validation observations _together_, avoiding unequal weighting of the final minibatch, which contains only 24 observations (instead of 64, like the nine others).

The linear simulation design and $\gamma$ grid are choices made for this project.