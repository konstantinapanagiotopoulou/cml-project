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
├── paper.qmd                    # Paper source
├── references.bib               
├── _quarto.yml                  # Render configuration
├── README.md
├── pyproject.toml               
├── uv.lock                      
├── assets/
│   ├── styles.css               # HTML styling
│   ├── html-navigation.js       # HTML reading controls and previews
│   ├── preamble.tex             # PDF styling
│   ├── apa.csl                  # Citation style
│   ├── fonts/                   # Bundled fonts
│   └── filters/
│       └── table-style.lua      # Table and equation formatting
├── figures/                     
└── output/                      # Rendered paper files
```

## 🎨 **Render `paper.qmd` yourself**

From the repository root:

```sh
quarto render paper.qmd --to pdf
quarto render paper.qmd --to html
```