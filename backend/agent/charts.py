import uuid

import matplotlib
matplotlib.use("Agg")   # draw to files only, no windows
import pandas as pd
from django.conf import settings
from matplotlib.backends.backend_agg import FigureCanvasAgg
from matplotlib.figure import Figure
from matplotlib.ticker import FuncFormatter

PINE, AMBER, SAGE, STONE = "#235A4D", "#E0A526", "#5E9A86", "#78716C"
COLORS = [PINE, AMBER, SAGE, STONE]
INK, MUTED, GRID = "#0B211C", "#57534E", "#E7EEEB"

matplotlib.rcParams.update({
    "font.family": ["Segoe UI", "DejaVu Sans"],
    "font.size": 10,
    "axes.edgecolor": GRID,
    "axes.labelcolor": MUTED,
    "xtick.color": MUTED,
    "ytick.color": MUTED,
})


def _short(v, _pos=None):
    a = abs(v)
    if a >= 1e9:
        return f"{v / 1e9:.1f}B"
    if a >= 1e6:
        return f"{v / 1e6:.1f}M"
    if a >= 1e3:
        return f"{v / 1e3:.0f}k"
    return f"{v:g}"


def chart_dir():
    folder = settings.DATA_DIR / "charts"
    folder.mkdir(parents=True, exist_ok=True)
    return folder


def render_chart(chart_type, x, y, columns, rows):
    """Draw one chart in the TaiVision style. Returns the image file name."""
    df = pd.DataFrame(rows, columns=columns)
    for c in y:
        df[c] = pd.to_numeric(df[c], errors="coerce")
    labels = df[x].astype(str).tolist()
    n = len(df)

    height = max(3.2, 0.38 * n + 1.2) if chart_type == "hbar" else 4.2
    fig = Figure(figsize=(8, height), dpi=200)
    FigureCanvasAgg(fig)
    ax = fig.add_subplot()
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    ax.tick_params(length=0)

    if chart_type == "line":
        for i, c in enumerate(y):
            ax.plot(labels, df[c], color=COLORS[i % 4], linewidth=2.4,
                    marker="o" if n <= 31 else None, markersize=3.5, label=c)
        ax.yaxis.set_major_formatter(FuncFormatter(_short))
        ax.grid(axis="y", color=GRID, linewidth=1)
        if n > 12:
            step = max(1, n // 10)
            ax.set_xticks(range(0, n, step))
    elif chart_type == "hbar":
        positions = range(n)[::-1]          # first row at the top
        width = 0.8 / len(y)
        for i, c in enumerate(y):
            ax.barh([p + (len(y) - 1 - i) * width - 0.4 + width / 2 for p in positions], df[c],
                    height=width * 0.9, color=COLORS[i % 4], label=c)
        ax.set_yticks(list(positions), labels)
        ax.xaxis.set_major_formatter(FuncFormatter(_short))
        ax.grid(axis="x", color=GRID, linewidth=1)
        ax.spines["left"].set_visible(False)
    else:   # vertical bars
        width = 0.8 / len(y)
        for i, c in enumerate(y):
            ax.bar([p - 0.4 + width / 2 + i * width for p in range(n)], df[c],
                   width=width * 0.9, color=COLORS[i % 4], label=c)
        ax.set_xticks(range(n), labels)
        if n > 6 or max((len(s) for s in labels), default=0) > 10:
            ax.tick_params(axis="x", labelrotation=35)
            for t in ax.get_xticklabels():
                t.set_horizontalalignment("right")
        ax.yaxis.set_major_formatter(FuncFormatter(_short))
        ax.grid(axis="y", color=GRID, linewidth=1)

    ax.set_axisbelow(True)
    if len(y) > 1:
        ax.legend(frameon=False, loc="upper left", bbox_to_anchor=(0, 1.12), ncol=len(y))
    elif chart_type != "hbar":
        ax.set_ylabel(y[0])

    name = f"{uuid.uuid4().hex}.png"
    fig.tight_layout()
    fig.savefig(chart_dir() / name, format="png", facecolor="white")
    return name