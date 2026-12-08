"""Export the same architecture schematic used by the paper.

Run from the repository root with ``python -m figures.draw_architectures``.
"""

from pathlib import Path

from experiment.architecture import plot_architectures


def main() -> None:
    """Save SVG, PDF, and PNG copies beside this export script."""
    figure = plot_architectures()
    output = Path(__file__).resolve().parent
    for extension in ('svg', 'pdf', 'png'):
        figure.savefig(output / f'causal-network-architectures.{extension}', dpi=220)


if __name__ == '__main__':
    main()
