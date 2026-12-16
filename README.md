# 🧠 **Beyond Confounding: How the Strength of Outcome-Only Predictors Affects Neural Causal Estimation**

[![Python 3.12+](https://img.shields.io/badge/Python-3.12%2B-3776AB?logo=python&logoColor=white)](pyproject.toml)
[![Quarto](https://img.shields.io/badge/Quarto-paper-75AADB?logo=quarto&logoColor=white)](paper.qmd)
[![uv](https://img.shields.io/badge/uv-dependencies-DE5FE9?logo=uv&logoColor=white)](uv.lock)
[![PDF and HTML](https://img.shields.io/badge/Output-PDF%20%26%20HTML-C99292)](output/)

**Author:** Konstantina Panagiotopoulou

## 🔎 **What this is about**

My paper addresses the following question:

> How does the predictive strength of covariates that are only outcome-relevant affect the relative performance of Dragonnet and TARNet in estimating the Average Treatment Effect (ATE)?

## 🌳 **Repository tree**

```text
cml-project/                               
├── assets/                                
│   ├── filters/                           # Quarto formatting filters
│   ├── fonts/                             # Bundled typefaces and font license
│   ├── apa.csl                            # APA citation and bibliography style
│   ├── html-navigation.js                 # HTML navigation and reading controls
│   ├── preamble.tex                       # PDF typography and layout
│   └── styles.css                         # HTML styling
├── experiment/                            # SIMULATION AND REPORTING PACKAGE!
│   ├── README.md                          # Guide 
│   ├── SOURCES.md                         # Implementation sources and adaptations
│   ├── __init__.py                        
│   ├── architecture.py                    # Architecture diagram 
│   ├── config.py                          # Simulation and training settings
│   ├── data.py                            # Synthetic data generation
│   ├── evaluation.py                      # ATE estimates and Monte Carlo summaries
│   ├── models.py                          # Network architectures and loss functions
│   ├── plotting.py                        # Simulation result plots
│   ├── reporting.py                       # Load results and format tables and code listings
│   ├── run.py                             # Run and resume the simulation
│   └── training.py                        # Data splitting, model fitting, and validation
├── output/                                
│   ├── experiment/                        
│   │   └── final_100/                     
│   │       ├── estimates.csv              # Replication-level ATE estimates
│   │       ├── fits.csv                   # Training diagnostics for each model fit
│   │       ├── manifest.json              # Run settings, seeds, versions, and status
│   │       └── summary_main.csv           # Main bias, RMSE, and Monte Carlo standard errors
│   ├── paper.html                         
│   └── paper.pdf                          
├── tests/                                 
│   ├── test_experiment.py                 # Simulation and estimation checks
│   ├── test_paired_comparison.py          # Paired comparison checks
│   └── test_resume.py                     # Interrupted-run and resume checks
├── .gitignore                             
├── README.md                              
├── _quarto.yml                            # Quarto project and output settings
├── paper.qmd                              # Paper source
├── pyproject.toml                         
├── references.bib                         
└── uv.lock                                
```

## 🔁 **Reproduce the experiment**

Run the following commands from the repository root.

First install [`uv`](https://docs.astral.sh/uv/getting-started/installation/) and [Quarto](https://quarto.org/docs/get-started/). You can install Python `3.12` or later. I recommend using Python `3.13`, which is the version I used for verification. Install, also, the locked project dependencies:

```sh
uv python install 3.13
uv sync --frozen --python 3.13
```

For PDF rendering, install TinyTeX if you do not already have a LaTeX installation:

```sh
quarto install tinytex
```

The submitted results in `output/experiment/final_100/` allow rendering without retraining. To regenerate the experiment separately, use this command, which requires a _new_ output directory:

```sh
uv run python -m experiment.run --output output/experiment/reproduction_100
```

To continue an interrupted run in the same directory (while skipping completed fits), use:

```sh
uv run python -m experiment.run --output output/experiment/reproduction_100 --resume
```

The original full run took approximately _16 hours_ on my machine.

## 🎨 **Render `paper.qmd` yourself**

From the repository root:

```sh
QUARTO_PYTHON="$PWD/.venv/bin/python" quarto render paper.qmd --to pdf
QUARTO_PYTHON="$PWD/.venv/bin/python" quarto render paper.qmd --to html
```