"""Draw the paper's causal-network architecture schematic.

Extracted from the original Matplotlib code in paper.qmd, generated with OpenAI
Codex assistance. Caption, explanatory notes, and citation remain in the paper.
No figures are created or exported merely by importing this module.
"""

import matplotlib.pyplot as plt
from matplotlib.figure import Figure
from matplotlib.patches import FancyBboxPatch

from .plotting import paper_font


def plot_architectures() -> Figure:
    """Return the existing three-panel architecture diagram, including targeted loss.

    Preserve the original coordinates, labels, colors, and typography. This
    function creates the figure but neither displays it nor writes output files.
    It applies the original paper diagram's Matplotlib typography settings.

    Args:
        None.

    Returns:
        Figure: Three-panel T-learner, TARNet, and Dragonnet schematic.
        Does not display or save it. Updates global Matplotlib font and
        math-text settings to match the paper.
    """
    ink = "#273444"
    blue = "#3B7C83"
    blue_fill = "#EDF4F4"
    red_fill = "#F8EFF0"
    red_border = "#BF7B83"

    # Use the same bundled Source Sans font as the results figures.
    figure_font = paper_font()

    plt.rcParams.update({
        "font.family": figure_font,
        "font.size": 11,
        "mathtext.fontset": "custom",
        "mathtext.rm": figure_font,
        "mathtext.it": f"{figure_font}:italic",
        "mathtext.bf": f"{figure_font}:bold",
    })

    fig, ax = plt.subplots(figsize=(12, 12.7))
    fig.patch.set_facecolor("#F7F7F7")
    ax.set_facecolor("#F7F7F7")
    ax.set(xlim=(0, 12), ylim=(-4.0, 10))
    ax.axis("off")


    def box(x, y, width, height, text, fill="white", border=ink, fontsize=12):
        """Draw one rounded node and center its label.

        Args:
            x: Left coordinate in diagram data units.
            y: Bottom coordinate in diagram data units.
            width: Node width in data units.
            height: Node height in data units.
            text: Centered node label; may contain math text.
            fill: Matplotlib-compatible fill color.
            border: Matplotlib-compatible border color.
            fontsize: Label size in points.

        Returns:
            None: Adds a rounded patch and text to the enclosing axes.
        """
        patch = FancyBboxPatch(
            (x, y), width, height,
            boxstyle="round,pad=0.03,rounding_size=0.12",
            facecolor=fill,
            edgecolor=border,
            linewidth=1.2,
            zorder=3,
        )
        ax.add_patch(patch)
        ax.text(
            x + width / 2, y + height / 2, text,
            ha="center", va="center",
            fontsize=fontsize, color=ink, zorder=4,
        )


    def arrow(points, dashed=False):
        """Connect nodes with a routed arrow, optionally dashed for derived quantities.

        Args:
            points: Sequence of at least two (x, y) route coordinates in data units.
            dashed: Whether the route denotes a derived quantity with dashes.

        Returns:
            None: Adds route segments and an arrowhead to the enclosing axes.
        """
        style = "--" if dashed else "-"
        if len(points) > 2:
            xs, ys = zip(*points[:-1])
            ax.plot(xs, ys, color=ink, linewidth=1.2, linestyle=style)
        ax.annotate(
            "", xy=points[-1], xytext=points[-2],
            arrowprops=dict(
                arrowstyle="->", color=ink,
                linewidth=1.2, linestyle=style,
            ),
        )


    def heading(y, letter, title):
        """Place the panel letter and heading at their original coordinates.

        Args:
            y: Vertical position in diagram data units.
            letter: Panel identifier.
            title: Panel heading text.

        Returns:
            None: Adds the letter and title to the enclosing axes.
        """
        ax.text(
            0.15, y, letter,
            fontsize=17, weight="bold", color=blue, va="center",
        )
        ax.text(
            0.65, y, title,
            fontsize=13, weight="bold", color=ink, va="center",
        )


    def effect_output(y):
        """Draw the treatment-effect output and its two outcome connections.

        Args:
            y: Vertical center of the treatment-effect output in data units.

        Returns:
            None: Draws the effect node, outcome connections, and formula.
        """
        box(
            9.6, y - 0.37, 1.75, 0.74,
            r"$\hat{\tau}(X)$", blue_fill, blue, 14,
        )
        for branch_y in (y + 0.7, y - 0.7):
            arrow(
                [(8.58, branch_y), (9.05, branch_y),
                 (9.05, y), (9.57, y)],
                dashed=True,
            )
        ax.text(
            10.48, y - 0.7,
            r"$\hat{\mu}_1(X)-\hat{\mu}_0(X)$",
            ha="center", fontsize=10, color=ink,
        )


    def shared_network(y):
        """Draw the shared representation, outcome heads, and effect calculation.

        Args:
            y: Vertical center of the shared network in data units.

        Returns:
            None: Draws shared layers, outcome heads, and effect calculation.
        """
        box(0.55, y - 1, 0.7, 2, r"$X$", blue_fill, blue, 16)
        box(
            2, y - 1, 2.1, 2,
            "Shared\nrepresentation\n" + r"$\Phi(X)$",
            red_fill, red_border,
        )
        arrow([(1.28, y), (1.97, y)])

        for branch_y, treatment in ((y + 0.7, 0), (y - 0.7, 1)):
            arrow(
                [(4.13, y), (4.85, y),
                 (4.85, branch_y), (5.22, branch_y)]
            )
            box(
                5.25, branch_y - 0.31, 1.55, 0.62,
                f"Outcome head {treatment}",
                red_fill, red_border, 10,
            )
            arrow([(6.83, branch_y), (7.42, branch_y)])
            box(
                7.45, branch_y - 0.31, 1.1, 0.62,
                rf"$\hat{{\mu}}_{treatment}(X)$",
            )

        effect_output(y)


    # A: two independent outcome networks
    heading(9.55, "A", "Separate outcome networks (T-learner)")
    y = 8.35
    box(0.55, y - 1, 0.7, 2, r"$X$", blue_fill, blue, 16)

    for branch_y, treatment in ((y + 0.7, 0), (y - 0.7, 1)):
        arrow([(1.28, branch_y), (1.97, branch_y)])
        box(
            2, branch_y - 0.31, 4.8, 0.62,
            f"Independent outcome network {treatment}",
            red_fill, red_border, 11,
        )
        arrow([(6.83, branch_y), (7.42, branch_y)])
        box(
            7.45, branch_y - 0.31, 1.1, 0.62,
            rf"$\hat{{\mu}}_{treatment}(X)$",
        )

    effect_output(y)

    # B: shared representation and two outcome heads
    heading(6.65, "B", "Shared representation (TARNet)")
    shared_network(5.45)

    # C: shared representation, outcome heads, and treatment head
    heading(3.7, "C", "Shared representation with treatment prediction (Dragonnet)")
    shared_network(2.5)

    arrow([(4.13, 2.5), (4.55, 2.5), (4.55, 0.76), (5.22, 0.76)])
    box(
        5.25, 0.45, 1.55, 0.62,
        "Treatment head", red_fill, red_border, 9.5,
    )
    arrow([(6.83, 0.76), (7.42, 0.76)])
    box(7.45, 0.45, 1.1, 0.62, r"$\hat{e}(X)$")

    # Optional training branch within the Dragonnet panel.
    ax.add_patch(FancyBboxPatch(
        (0.35, -3.65), 11.2, 3.35,
        boxstyle="round,pad=0.03,rounding_size=0.12",
        facecolor="#F7F7F7", edgecolor=red_border,
        linewidth=1.2, linestyle="--", zorder=0,
    ))
    ax.text(
        0.6, -0.65,
        "Optional: targeted regularization " + r"$(\beta>0)$",
        fontsize=12, weight="bold", color=ink, va="center",
    )
    box(
        0.8, -3.1, 2.0, 0.8,
        "Learned scalar " + r"$\epsilon$",
        blue_fill, blue, 11,
    )
    box(
        4.0, -3.3, 2.9, 1.2,
        "Adjusted factual prediction\n" + r"$h_{T_i}^{*}(X_i)$",
        blue_fill, blue, 11,
    )
    # Draw a separate connection from each outcome head to the adjustment.
    arrow(
        [(8.58, 3.2), (8.72, 3.2), (8.72, -1.15),
         (4.55, -1.15), (4.55, -2.07)],
        dashed=True,
    )
    arrow(
        [(8.58, 1.8), (8.95, 1.8), (8.95, -1.45),
         (5.3, -1.45), (5.3, -2.07)],
        dashed=True,
    )
    # Keep the propensity connection in its own lane.
    arrow(
        [(8.0, 0.42), (8.0, -1.8), (6.25, -1.8), (6.25, -2.07)],
        dashed=True,
    )
    arrow([(2.83, -2.7), (3.97, -2.7)], dashed=True)
    box(
        8.1, -3.3, 3.3, 1.2,
        "Additional training loss\n"
        + r"$\frac{\beta}{N}\sum_{i=1}^{N}(Y_i-h_{T_i}^{*}(X_i))^2$",
        red_fill, red_border, 10.5,
    )
    arrow([(6.93, -2.7), (8.07, -2.7)], dashed=True)
    box(8.6, -1.1, 2.8, 0.5, "Observed outcomes " + r"$Y_i$", fontsize=10)
    arrow([(10.0, -1.13), (10.0, -2.07)], dashed=True)


    for separator_y in (6.95, 4.0):
        ax.plot(
            [0.15, 11.7], [separator_y, separator_y],
            color="#E0E4EB", linewidth=0.8,
        )

    fig.subplots_adjust(left=0.015, right=0.99, bottom=0.02, top=0.99)
    return fig
