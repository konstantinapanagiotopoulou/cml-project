"""Read completed experiment output and prepare tables for the Quarto paper."""

import json
from pathlib import Path

import pandas as pd

from .plotting import LABELS


def load_main_summary(output: Path) -> pd.DataFrame | None:
    """Read a completed run's main summary, or return None before results exist.

    Never launch training while building the paper. An existing incomplete run
    raises an error instead of presenting partial results as a completed pilot.

    Args:
        output: Run directory containing manifest.json and summary_main.csv.

    Returns:
        pd.DataFrame | None: Saved main summary, or None if no manifest
        exists. No fitting or summary recomputation occurs.

    Raises:
        ValueError: If the manifest does not declare status 'complete'.
    """
    manifest_path = output / 'manifest.json'
    if not manifest_path.exists():
        return None
    manifest = json.loads(manifest_path.read_text())
    if manifest.get('status') != 'complete':
        raise ValueError(f'Experiment output is not complete: {output}')
    return pd.read_csv(output / 'summary_main.csv')


def performance_table(summary: pd.DataFrame) -> str:
    """Format main ATE summaries as a Markdown table usable in HTML and PDF.

    Formatting changes only displayed precision, preserving saved numeric values.
    Monte Carlo standard errors remain available in the source summary CSV.

    Args:
        summary: Main summary with gamma, method, mean_ate, bias, and rmse;
            method values must be keys in plotting.LABELS.

    Returns:
        str: Markdown table in input row order, with mean ATE, bias, and
        RMSE rounded to three decimal places; no caption or notes.
    """
    lines = [r'| $\boldsymbol{\gamma}$ | Method | Mean ATE | Bias | RMSE |',
             '|:---|:---|:---|:---|:---|']
    for row in summary.itertuples(index=False):
        lines.append(f'| {row.gamma:g} | {LABELS[row.method]} | '
                     f'{row.mean_ate:.3f} | {row.bias:.3f} | {row.rmse:.3f} |')
    return '\n'.join(lines)


def paired_comparison_table(summary: pd.DataFrame) -> str:
    """Format the primary paired comparison without rounding small differences away.

    Args:
        summary: Paired summary with gamma, mean_difference, and mcse columns.

    Returns:
        str: Markdown table of paired MSE differences and Monte Carlo
        standard errors, rounded to five decimal places.
    """
    lines = [r'| $\boldsymbol{\gamma}$ | Mean paired difference | Monte Carlo SE |',
             '|:---|:---|:---|']
    for row in summary.itertuples(index=False):
        lines.append(f'| {row.gamma:g} | {row.mean_difference:.5f} | {row.mcse:.5f} |')
    return '\n'.join(lines)


def implementation_listing(module: str, symbols: tuple[str, ...]) -> str:
    """Read selected definitions from a project module as a Python code listing.

    Source is parsed, not executed. Excerpts retain original docstrings, comments,
    and decorators, so the appendix stays synchronized with the implementation.
    Only files directly within the experiment package can be selected.

    Args:
        module: Module name inside experiment, without path or .py extension.
        symbols: Names of top-level functions or classes to include, in order.

    Returns:
        str: Fenced Python Markdown listing with the selected source
        definitions, including their decorators and docstrings.

    Raises:
        ValueError: If module is not an identifier or a symbol is absent.
        FileNotFoundError: If the selected module file does not exist.
    """
    import ast

    if not module.isidentifier():
        raise ValueError('Select a module name within the experiment package.')
    path = Path(__file__).resolve().parent / f'{module}.py'
    source = path.read_text()
    definitions = {node.name: node for node in ast.parse(source).body
                   if isinstance(node, (ast.ClassDef, ast.FunctionDef))}
    lines = source.splitlines()
    excerpts = []
    for name in symbols:
        if name not in definitions:
            raise ValueError(f'{name} is not defined in {path.name}.')
        node = definitions[name]
        start = min([node.lineno] + [item.lineno for item in node.decorator_list])
        excerpts.append('\n'.join(lines[start - 1:node.end_lineno]))
    return '```python\n' + '\n\n\n'.join(excerpts) + '\n```'
