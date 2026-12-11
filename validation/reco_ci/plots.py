"""Plots of this run overlaid on each reference."""

import matplotlib
import numpy as np

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

CURRENT_COLOUR = "#d06b3c"
REFERENCE_COLOURS = ("#2878a5", "#4c9a5a", "#8e6bb0")
REFERENCE_STYLES = ("-", "--", ":")


def chi2_ndf(counts, ref_counts):
    """Shape-only chi-squared per degree of freedom between two histograms."""
    used = (counts + ref_counts) > 0
    if used.sum() < 2 or not counts.sum() or not ref_counts.sum():
        return None
    scale = np.sqrt(ref_counts.sum() / counts.sum())
    difference = scale * counts[used] - ref_counts[used] / scale
    return float(np.sum(difference**2 / (counts[used] + ref_counts[used])) / (used.sum() - 1))


def make_plots(path, title, current, references):
    """Overlay the current distributions on each reference."""
    panels = [
        ("completeness", "Completeness of best match", "True particles", np.linspace(0, 1, 21)),
        ("purity", "Purity of best match", "True particles", np.linspace(0, 1, 21)),
        ("pieces", "PFOs per true particle", "True particles", np.arange(0, 17) - 0.5),
        ("hits", "3D hits per PFO", "PFOs", None),
    ]
    if "length" in current:
        panels += [
            ("length", "Fitted track length [cm]", "Tracks", None),
            ("energy", "Fitted shower energy", "Showers", None),
        ]

    n_rows = (len(panels) + 1) // 2
    figure, axes = plt.subplots(n_rows, 2, figsize=(12, 3.6 * n_rows), constrained_layout=True)
    for axis, (key, label, ylabel, bins) in zip(axes.flat, panels):
        series = [("This run", current[key], CURRENT_COLOUR, "-", 2.0)]
        for index, (name, arrays) in enumerate(references.items()):
            if key in arrays:
                series.append((
                    name, arrays[key], REFERENCE_COLOURS[index % 3],
                    REFERENCE_STYLES[index % 3], 1.4,
                ))

        log_x = bins is None
        if log_x:
            pooled = np.concatenate([values for _, values, *_ in series])
            pooled = pooled[pooled > 0]
            low, high = (pooled.min(), pooled.max()) if pooled.size else (1, 10)
            bins = np.geomspace(low, max(high, low * 10), 31)

        # References first, so this run is drawn on top. Later references are
        # dashed or dotted, so one matching an earlier one stays visible.
        histograms = [
            np.histogram(np.clip(values, bins[0], bins[-1]), bins=bins)[0]
            for _, values, *_ in series
        ]
        for index in [*range(1, len(series)), 0]:
            name, _, colour, style, width = series[index]
            if index:
                score = chi2_ndf(histograms[0], histograms[index])
                if score is not None:
                    name += f"  ($\\chi^2$/ndf {score:.2f})"
            axis.stairs(
                histograms[index], bins, label=name, color=colour,
                linestyle=style, linewidth=width,
            )

        if log_x:
            axis.set_xscale("log")
        axis.set_xlabel(label + (" (last bin includes overflow)" if key == "pieces" else ""))
        axis.set_ylabel(ylabel)
        axis.grid(alpha=0.25)
        axis.legend(fontsize=8)

    figure.suptitle(title, fontsize=14)
    figure.savefig(path, dpi=150)
    plt.close(figure)
