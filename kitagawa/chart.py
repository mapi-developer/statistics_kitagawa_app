"""Waterfall chart of the decomposition, rendered with matplotlib to PNG bytes.

Horizontal layout: read top to bottom, starting at the 2011 ratio. Each cause
moves the ratio by its Kp. A subtotal shows the ratio net of composition, then
the composition effect (sum Kpp) moves it to the 2019 ratio.
"""

import io

import matplotlib

matplotlib.use("Agg")  # off-screen rendering; Flet displays the PNG
import matplotlib.pyplot as plt

from .data import BASE_YEAR, REF_YEAR
from .decomposition import Decomposition

CONVERGE = "#2a78d6"   # ratio falls -> Hungary catches up
DIVERGE = "#d6453d"    # ratio rises -> Hungary falls behind
TOTAL = "#b9b8b2"
INK = "#1f1f1d"
MUTED = "#76756f"
GRID = "#ecebe7"

plt.rcParams.update({"font.family": ["Segoe UI", "Arial", "DejaVu Sans"],
                     "font.size": 9})


def waterfall_png(result: Decomposition) -> bytes:
    # Each item: (label, value, is_total). Totals stand on the axis floor, steps float.
    items = [(f"{BASE_YEAR} ratio", result.v0, True)]
    items += [(c.label, c.kp, False) for c in sorted(result.causes, key=lambda c: abs(c.kp), reverse=True)]
    items += [("Net of composition", result.v0 + result.cause_effect, True),
              ("Composition effect", result.composition_effect, False),
              (f"{REF_YEAR} ratio", result.v1, True)]

    starts, widths, colors, texts = [], [], [], []
    level = 0.0
    for _, value, is_total in items:
        if is_total:
            level = value
            starts.append(0.0), widths.append(value), colors.append(TOTAL)
            texts.append(f"{value:.3f}")
        else:
            starts.append(min(level, level + value)), widths.append(abs(value))
            colors.append(DIVERGE if value > 0 else CONVERGE)
            texts.append(f"{value:+.4f}")
            level += value

    # Zoom the x axis onto the range the bars move through (a ratio never starts at 0).
    lo = min([s for s, (_, _, t) in zip(starts, items) if not t] + [result.v0, result.v1])
    hi = max(s + w for s, w in zip(starts, widths))
    pad = (hi - lo) * 0.12 or 0.01

    fig, ax = plt.subplots(figsize=(10, 6.2), dpi=120)
    x = range(len(items))
    ax.bar(x, widths, bottom=starts, color=colors, width=0.62)
    for i, (s, w, t) in enumerate(zip(starts, widths, texts)):
        ax.text(i, s + w + pad * 0.06, t, ha="center", va="bottom",
                fontsize=8.5, color=MUTED)

    ax.set_xticks(list(x), [label for label, _, _ in items], color=INK,
                  rotation=30, ha="right")
    for tick, (_, _, is_total) in zip(ax.get_xticklabels(), items):
        tick.set_fontweight("bold" if is_total else "normal")
    ax.set_ylim(lo - pad, hi + pad * 1.5)
    ax.set_ylabel("Mortality-rate ratio, Hungary / comparator", color=MUTED)
    ax.tick_params(axis="y", colors=MUTED, length=0)
    ax.tick_params(axis="x", length=0, pad=8)
    ax.grid(axis="y", color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)
    for spine in ax.spines.values():
        spine.set_visible(False)
    fig.tight_layout()

    buf = io.BytesIO()
    fig.savefig(buf, format="png", facecolor="white")
    plt.close(fig)
    return buf.getvalue()
