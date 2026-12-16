"""Draw experiment figures using the paper's Source Sans font and muted colors."""

from pathlib import Path

import matplotlib.pyplot as plt
from matplotlib import font_manager
import pandas as pd

LABELS = {'tarnet_raw': 'TARNet', 'dragonnet_raw': 'Dragonnet',
          'targeted_dragonnet_adjusted': 'Dragonnet + targeted adjustment'}
COLORS = {'tarnet_raw': '#667BA6', 'dragonnet_raw': '#BF7B83',
          'targeted_dragonnet_adjusted': '#3B7C83'}
MARKERS = {'tarnet_raw': 'o', 'dragonnet_raw': 's',
           'targeted_dragonnet_adjusted': 'D'}


def paper_font() -> str:
    """Register the bundled Source Sans 3 faces and return their family name.

    Args:
        None.

    Returns:
        str: Registered family name of the bundled Source Sans 3 font.
        Registers the bundled OTF faces with Matplotlib as a side effect.
    """
    fonts = Path(__file__).resolve().parents[1] / 'assets' / 'fonts'
    for path in fonts.glob('SourceSans3-*.otf'):
        font_manager.fontManager.addfont(str(path))
    return font_manager.FontProperties(fname=str(fonts / 'SourceSans3-Regular.otf')).get_name()


def _style() -> dict:
    """Return local plotting defaults without changing other figures globally.

    Args:
        None.

    Returns:
        dict: Matplotlib rcParams overrides; obtaining them registers
        bundled fonts but does not apply the plotting style globally.
    """
    return {'font.family': paper_font(), 'font.size': 11,
            'text.color': '#273444', 'axes.labelcolor': '#273444',
            'xtick.color': '#566371', 'ytick.color': '#566371',
            'axes.edgecolor': 'black', 'axes.spines.top': True,
            'axes.spines.right': True, 'axes.spines.left': True,
            'axes.spines.bottom': True,
            'axes.axisbelow': True, 'axes.labelpad': 9,
            'xtick.major.size': 3.5, 'ytick.major.size': 3.5,
            'legend.frameon': True, 'savefig.facecolor': 'white'}


def _style_axis(ax) -> None:
    """Add quiet horizontal guides and a white background to one panel.

    Args:
        ax: Matplotlib Axes to modify in place.

    Returns:
        None: Updates the background, horizontal grid, and tick padding.
    """
    ax.set_facecolor('white')
    ax.grid(axis='y', color='#E8ECEF', linewidth=0.7)
    ax.tick_params(pad=7)


def plot_performance(summary: pd.DataFrame):
    """Return coordinated bias/RMSE panels for the three main ATE estimates.

    Gamma is displayed with the Source Sans Greek glyph. Markers distinguish
    methods in addition to color. Error bars show plus/minus one Monte Carlo
    standard error; RMSE standard errors use the delta method.

    Args:
        summary: DataFrame with role, method, gamma, bias, rmse, bias_mcse,
            and rmse_mcse. Only main-role rows and known methods are plotted.

    Returns:
        matplotlib.figure.Figure: Two-panel bias/RMSE figure with error
        bars of plus/minus one MCSE. Does not display or save the figure.
    """
    with plt.rc_context(_style()):
        fig, axes = plt.subplots(1, 2, figsize=(10, 4), layout='constrained')
        fig.set_facecolor('white')
        main = summary[summary.role == 'main']
        for method in LABELS:
            group = main[main.method == method].sort_values('gamma')
            if group.empty:
                continue
            for ax, metric in zip(axes, ('bias', 'rmse')):
                ax.errorbar(group.gamma, group[metric],
                        yerr=group[f'{metric}_mcse'], capsize=4,
                        color=COLORS[method],
                        marker=MARKERS[method], markersize=5.5, linewidth=1.9,
                        markeredgecolor='white', markeredgewidth=0.7,
                        label=f'{LABELS[method]} (±1 Monte Carlo SE)')
        axes[0].axhline(0, color='#9AA5AE', linewidth=0.9, linestyle=(0, (3, 3)))
        for ax, label in zip(axes, ('ATE bias', 'ATE RMSE')):
            _style_axis(ax)
            ax.set(xlabel='γ', ylabel=label)
        axes[1].legend(fontsize=8)
    return fig


def plot_training(history: pd.DataFrame):
    """Return matching training/validation curves for one fit's full objective.

    Args:
        history: Per-epoch DataFrame with epoch, train_loss, and validation_loss.

    Returns:
        matplotlib.figure.Figure: Training and validation total-loss
        curves. Does not display or save the figure.
    """
    with plt.rc_context(_style()):
        fig, ax = plt.subplots(figsize=(6, 4), layout='constrained')
        fig.set_facecolor('white')
        ax.plot(history.epoch, history.train_loss, color='#667BA6',
                linewidth=1.8, label='Training')
        ax.plot(history.epoch, history.validation_loss, color='#BF7B83',
                linewidth=1.8, linestyle='--', label='Validation')
        _style_axis(ax)
        ax.set(xlabel='Epoch', ylabel='Mean total loss')
        ax.legend()
    return fig


def plot_paired_comparison(summary: pd.DataFrame):
    """Plot paired bias and MSE differences with plus/minus one Monte Carlo SE.

    Both panels subtract TARNet from basic Dragonnet. A negative MSE difference
    favors Dragonnet; a negative signed-bias difference only means lower bias,
    not necessarily bias closer to zero. Panels use separate vertical scales.

    Args:
        summary: Paired summary with gamma, bias_difference, bias_mcse,
            mean_difference, and mcse columns.

    Returns:
        matplotlib.figure.Figure: Paired bias and MSE difference panels
        with plus/minus one MCSE. Does not display or save the figure.
    """
    summary = summary.sort_values('gamma')
    with plt.rc_context(_style()):
        fig, axes = plt.subplots(1, 2, figsize=(10, 4), layout='constrained')
        fig.set_facecolor('white')
        panels = (('bias_difference', 'bias_mcse', 'Difference in ATE bias'),
                  ('mean_difference', 'mcse', 'Difference in mean squared ATE error'))
        for ax, (value, error, ylabel) in zip(axes, panels):
            ax.errorbar(summary.gamma, summary[value], yerr=summary[error],
                        color='#B58A2A', marker='s', linewidth=1.8,
                        capsize=4, label='Dragonnet − TARNet (±1 Monte Carlo SE)')
            ax.axhline(0, color='#566371', linewidth=.9, linestyle='--')
            _style_axis(ax)
            ax.set(xlabel='γ', ylabel=ylabel)
        axes[1].legend(fontsize=8)
    return fig
