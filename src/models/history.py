"""Per-epoch training history (losses) of a run, as a table and a loss-curve chart.

Read from MLflow rather than from Keras' ``History``, because a resumed run's ``History`` only
covers the epochs trained since the resume; MLflow has every epoch of the run.
"""

from __future__ import annotations

from pathlib import Path

import pandas as pd

PREFIX = "epoch."


def epoch_history(client, run_id: str) -> pd.DataFrame:
    """One row per epoch (1-based) with every ``epoch.*`` metric of the run (loss, val_loss)."""
    keys = sorted(k for k in client.get_run(run_id).data.metrics if k.startswith(PREFIX))
    rows: dict[int, dict] = {}
    for key in keys:
        for m in sorted(client.get_metric_history(run_id, key), key=lambda m: m.timestamp):
            rows.setdefault(m.step, {})[key[len(PREFIX) :]] = m.value  # latest value wins
    if not rows:
        return pd.DataFrame(columns=["epoch"])
    df = pd.DataFrame.from_dict(rows, orient="index").sort_index()
    df.insert(0, "epoch", df.index + 1)
    return df.reset_index(drop=True)


def best_epoch(history: pd.DataFrame) -> int | None:
    """The epoch with the lowest validation loss: the weights EarlyStopping keeps at the end."""
    if "val_loss" not in history or history["val_loss"].isna().all():
        return None
    return int(history.loc[history["val_loss"].idxmin(), "epoch"])


# Same validated palette as the decoding-sweep chart (src/models/sweep.py): the two series are
# also told apart by marker shape and direct labels, and the CSV sits next to the PNG.
_SERIES = {
    "loss": ("#257de0", "o", "training loss"),
    "val_loss": ("#f47230", "s", "validation loss"),
}
_TEXT, _MUTED, _GRID = "#191919", "#666666", "#e6e6e6"


def plot_loss_curves(history: pd.DataFrame, path: Path, title: str) -> None:
    """Training and validation loss per epoch, with the kept (best) epoch marked."""
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.ticker import MaxNLocator

    fig, ax = plt.subplots(figsize=(7, 4.2), dpi=150)
    last = history.iloc[-1]
    # The line ending higher is labelled above its last point, the other below: never colliding.
    top = max((c for c in _SERIES if c in history), key=lambda c: last[c])
    for col, (color, marker, label) in _SERIES.items():
        if col not in history:
            continue
        ax.plot(
            history["epoch"],
            history[col],
            color=color,
            linewidth=1.5,
            marker=marker,
            markersize=6,
            markeredgecolor="white",
            markeredgewidth=1,
            label=label,
            zorder=3,
        )
        ax.annotate(
            label,
            (last["epoch"], last[col]),
            xytext=(8, 5 if col == top else -11),
            textcoords="offset points",
            color=_TEXT,
            fontsize=8,
        )

    best = best_epoch(history)
    if best is not None:
        row = history[history["epoch"] == best].iloc[0]
        ax.scatter(
            [best],
            [row["val_loss"]],
            s=170,
            facecolors="none",
            edgecolors=_TEXT,
            linewidths=1.5,
            zorder=4,
            label=f"lowest validation loss (epoch {best}): weights kept",
        )

    ax.set_xlabel("Epoch", color=_TEXT)
    ax.set_ylabel("Loss (masked cross-entropy per character)", color=_TEXT)
    ax.set_title(title, color=_TEXT, fontsize=10, loc="left")
    first, final = int(history["epoch"].min()), int(history["epoch"].max())
    if final - first <= 15:
        ax.set_xticks(range(first, final + 1))  # every epoch, none past the last
    else:
        ax.xaxis.set_major_locator(MaxNLocator(integer=True))
    # Room on the right for the end-of-line labels, and below for the lower one.
    ax.set_xlim(first - 0.3, final + 0.25 * (final - first) + 0.8)
    ax.margins(y=0.1)
    ax.grid(color=_GRID, linewidth=0.8)
    ax.set_axisbelow(True)
    for spine in ("top", "right"):
        ax.spines[spine].set_visible(False)
    for spine in ("left", "bottom"):
        ax.spines[spine].set_color(_MUTED)
    ax.tick_params(colors=_MUTED, labelsize=8)
    ax.legend(frameon=False, fontsize=7, loc="upper right", labelcolor=_TEXT)
    fig.tight_layout()
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path)
    plt.close(fig)
