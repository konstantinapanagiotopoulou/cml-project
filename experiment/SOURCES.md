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

- The default Dragonnet architecture: three shared layers of 200 units, two hidden layers of 100 units per outcome head, ReLU activations, and linear outcome outputs. Layer widths are configurable in this project.
- Single-neuron propensity head with sigmoid probability for the Dragonnet variants; TARNet has no propensity head.
- Probability stabilization `(sigmoid(logit) + 0.01) / 1.02`.
- Factual outcome loss, treatment prediction loss, and optional targeted loss.
- Default training settings: SGD, momentum 0.9, initial learning rate 1e-5, batch size 64, validation fraction 0.3, early-stopping patience 40, and learning-rate scheduler patience 10 with reduction factor 0.5. Fixed within-epoch minibatch order follows the tutorial.
- Tutorial 4's active optimizer uses no L2 weight decay.

## ✨ **What was adapted**

- I construct TARNet by removing Dragonnet's propensity-score head while retaining the same shared layers and outcome heads, ensuring identical outcome architectures.
- I average all loss components over observations. The tutorial sums factual and targeted squared errors but averages treatment-prediction errors. This changes their relative weighting even when the same loss weights are used. I fix the applicable weights at $\alpha=\beta=1$ without a hyperparameter search.
- The adjustment targeted Dragonnet uses, $\epsilon$, is one directly learned scalar initialized at zero, rather than a linear layer fed the constant 1: $\text{w} \times 1 + \text{b}$.
- Learning rate is configurable, not hardcoded inside the optimizer.
- I increase the default training limit to 5,000 epochs, compared with 500 in the tutorial's illustrated fit. It stops after 40 consecutive epochs without a strictly lower validation loss and restores the best validation weights. The tutorial uses `min_delta=0.01`: its counter advances only when loss exceeds the best loss by more than that amount, and it does not restore the best weights.
- For targeted adjustment in Dragonnet, the same stabilized probabilities are used in training _and_ prediction. The tutorial uses the original unstabilized probabilities for adjusted predictions.
- Validation evaluates each model's full objective, averaged over all held-out observations in one pass. The tutorial instead averages batch-level validation losses. With the default 600 validation observations and batch size 64, there are nine batches of 64 and one of 24; averaging observations directly avoids mixing summed squared-error terms and mean BCE terms across unequal batch sizes.

The simulation design, $\gamma$ grid, repeated comparisons, and independent test covariate sample were developed for this project, along with the runner, checkpoint/resume mechanism, evaluation summaries, and reporting helpers. The error bars in figures report Monte Carlo standard errors, rather than the tutorial's TMLE-style ATE confidence intervals.