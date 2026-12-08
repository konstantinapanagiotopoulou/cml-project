# 🧭 **Find your way around**

The files in this folder divide the experiment into separate, sequential jobs:

| _File_ | _Job_ |
|---|---|
| **1. `config.py`:** the experiment's settings | `ExperimentConfig` holds my choices in one place: sample sizes, $\gamma$ values, repetitions, network widths, loss weights, learning rate, and stopping rules. |
| **2. `data.py`:** the creation of simulated people | `generate_data()` implements the DGP: draw 10 independent standard-normal covariates $\rightarrow$ calculate the confounder and outcome-only scores $\rightarrow$ calculate each person's treatment probability $\rightarrow$ randomly assign treatment using that probability $\rightarrow$ generate outcome noise $\rightarrow$ calculate the observed outcome. |
| **3. `models.py`:** the networks and their losses | `CausalNetwork` builds one of three variants: TARNet, basic Dragonnet, and targeted Dragonnet. |
| **4. `training.py`:** the teaching, using one dataset | `split_indices()` selects the 1,400 training rows and 600 validation rows; `as_tensors()` converts the observed data into the numerical format PyTorch uses; `fit_model()` performs training (for each epoch). |
| **5. `evaluation.py`:** the effects and estimation errors | `estimate_effect()` takes a trained model and the 10,000 test covariate rows; `summarize_results()` combines estimates across repetitions and calculates bias relative to 2, RMSE, and Monte Carlo standard errors stemming from the finite number of repetitions. |
| **6. `run.py`:** the coordination of the experiment | `run_experiment()` loops through 100 repetitions $\times$ 5 $\gamma$ values $\times$ 3 model variants: for each combination, it generates data, trains the model, calculates the ATE estimates, and saves the results. |
| **7. `plotting.py`:** the plots | `plot_performance()` plots ATE bias and RMSE against $\gamma$ for the three main estimates; `plot_training()` plots training and validation loss against epoch for one fitted model. |
| **8. `__init__.py`:** the `experiment` as a Python package. | This allows imports such as: |

```python
from experiment.data import generate_data
```