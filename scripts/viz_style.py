"""Shared chart style: palette, matplotlib defaults and a save helper."""

from __future__ import annotations

from pathlib import Path

import matplotlib as mpl
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[1]
CHART_DIR = ROOT / "reports" / "charts"

# Categorical slots, fixed order (validated palette, light mode)
SERIES = ["#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac", "#008a17", "#6a4ce2", "#ec4647"]
BLUE_RAMP = ["#cce3fd", "#9dc8f7", "#6aabf1", "#338ced", "#2370cd", "#1757ac", "#0e3d7e"]
DIVERGING = "RdBu_r"  # blue <-> red with a neutral midpoint
TEXT = "#191919"
TEXT_2 = "#666666"
GRID = "#e6e6e6"
MUTED = "#c4c4c4"
NAVY = "#0b2545"  # Bluestock brand navy, for titles only


def apply() -> None:
    mpl.rcParams.update({
        "figure.dpi": 110, "savefig.dpi": 160, "figure.facecolor": "white",
        "axes.facecolor": "white", "axes.edgecolor": MUTED, "axes.linewidth": 0.8,
        "axes.spines.top": False, "axes.spines.right": False,
        "axes.grid": True, "grid.color": GRID, "grid.linewidth": 0.8, "axes.axisbelow": True,
        "axes.titlesize": 13, "axes.titleweight": "bold", "axes.titlecolor": NAVY,
        "axes.titlelocation": "left", "axes.labelcolor": TEXT_2, "axes.labelsize": 10,
        "xtick.color": TEXT_2, "ytick.color": TEXT_2, "xtick.labelsize": 9, "ytick.labelsize": 9,
        "legend.frameon": False, "legend.fontsize": 9, "lines.linewidth": 2,
        "axes.prop_cycle": mpl.cycler(color=SERIES), "font.family": "DejaVu Sans",
        "text.color": TEXT,
    })


def save(fig, name: str) -> Path:
    CHART_DIR.mkdir(parents=True, exist_ok=True)
    path = CHART_DIR / f"{name}.png"
    fig.savefig(path, bbox_inches="tight", facecolor="white")
    return path


def subtitle(ax, text: str) -> None:
    """Grey line under the title; pushes the title up to make room."""
    ax.set_title(ax.get_title(loc="left"), loc="left", pad=22)
    ax.text(0, 1.015, text, transform=ax.transAxes, fontsize=9, color=TEXT_2, va="bottom")


def crore(x, _=None) -> str:
    return f"{x:,.0f}"
