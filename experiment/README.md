# 🧭 **Find your way around**

The files in this folder divide the experiment into separate jobs in the simulation and reporting workflow:

| *File* | *Job* |
|------------------------------------|------------------------------------|
| **1. `config.py`:** the experiment's settings | `ExperimentConfig` holds my choices in one place: sample sizes, $\gamma$ values, repetitions, network widths, loss weights, learning rate, and stopping rules. |
| **2. `data.py`:** the creation of simulated people | `generate_data()` implements the DGP: draw 10 independent standard-normal covariates $\rightarrow$ calculate the confounder and outcome-only scores $\rightarrow$ calculate each person's treatment probability $\rightarrow$ randomly assign treatment using that probability $\rightarrow$ generate outcome noise $\rightarrow$ calculate the observed outcome. |
| **3. `models.py`:** the networks and their losses | `CausalNetwork` builds one of three variants: TARNet, basic Dragonnet, and targeted Dragonnet. |
| **4. `training.py`:** the teaching, using one dataset | `split_indices()` randomly selects 1,400 training rows and 600 validation rows under the default configuration; `as_tensors()` converts the observed data into the numerical format PyTorch uses; `fit_model()` trains with validation-based learning-rate scheduling and early stopping, then restores the weights with the lowest validation loss. |
| **5. `evaluation.py`:** the effects and estimation errors | `estimate_effects()` takes a trained model and the 10,000 test covariate rows; `summarize_results()` combines estimates across repetitions and calculates bias relative to the true ATE (2 in the default configuration), RMSE, and Monte Carlo standard errors. `paired_squared_errors()` and `summarize_paired_errors()` compare basic Dragonnet with TARNet within shared datasets; `compare_gamma_endpoints()` compares paired MSE differences between the lowest and highest $\gamma$. |
| **6. `run.py`:** the coordination of the experiment | `run_experiment()` coordinates 100 repetitions $\times$ 5 $\gamma$ values $\times$ 3 model variants under the default configuration. It generates one dataset per repetition and $\gamma$, fits all variants to that shared dataset, estimates ATEs, and saves results, diagnostics, and checkpoints. Interrupted runs can resume while skipping completed fits. |
| **7. `plotting.py`:** the plots | `plot_performance()` plots ATE bias and RMSE against $\gamma$ for the three main estimates; `plot_training()` plots training and validation loss against epoch for one fitted model; `plot_paired_comparison()` plots paired bias and MSE differences. Both result figures include $\pm 1$ Monte Carlo standard error bars. |
| **8. `reporting.py`:** the paper's tables and listings | `load_main_summary()` reads completed results; `performance_table()` and `paired_comparison_table()` format Markdown tables; `implementation_listing()` reads source definitions into code listings without executing them. |
| **9. `architecture.py`:** the architecture diagram | `plot_architectures()` draws the T-learner, TARNet, and Dragonnet schematic used in the appendix. |
| **10. `__init__.py`:** the `experiment` as a Python package. | This allows imports such as: |

``` python
from experiment.data import generate_data
```