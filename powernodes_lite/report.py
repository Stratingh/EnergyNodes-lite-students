"""Figures and a one-page HTML report of a run (matplotlib only, no web framework)."""
from __future__ import annotations

import base64
import io
from pathlib import Path

import matplotlib

matplotlib.use("Agg")  # draw to files, no window needed
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from .results import Results

CARRIER_COLORS = {"electricity": "#78A6B6", "heat": "#9D0505", "gas": "#49A078",
                  "hydrogen": "#9DC3C2", "biogas": "#B8D7A2", "biomass": "#DDA729"}
WINTER_WEEK = slice(14 * 24, 21 * 24)    # 15-21 January
SUMMER_WEEK = slice(181 * 24, 188 * 24)  # 1-7 July


def _color(carrier: str) -> str:
    return CARRIER_COLORS.get(carrier, "#555555")


def plot_nls(res: Results):
    fig, axes = plt.subplots(len(res.carriers), 1, figsize=(11, 2.4 * len(res.carriers)),
                             sharex=True, squeeze=False)
    for ax, c in zip(axes[:, 0], res.carriers):
        ax.plot(res.nls(c) / 1000, color=_color(c), lw=0.5)
        ax.axhline(0, color="black", lw=0.8)
        ax.set_ylabel(f"{c}\n[MWh/h]")
    axes[0, 0].set_title("Net Load Signal per carrier (< 0 deficit, > 0 surplus)")
    axes[-1, 0].set_xlabel("hour of the year")
    fig.tight_layout()
    return fig


def plot_ldc(res: Results):
    fig, axes = plt.subplots(1, len(res.carriers), figsize=(4 * len(res.carriers), 3.2),
                             squeeze=False)
    for ax, c in zip(axes[0], res.carriers):
        ldc = res.ldc(c) / 1000
        ax.fill_between(np.arange(len(ldc)), ldc, color=_color(c), alpha=0.6)
        ax.axhline(0, color="black", lw=0.8)
        ax.set_title(c)
        ax.set_xlabel("hours (sorted)")
    axes[0, 0].set_ylabel("NLS [MWh/h]")
    fig.suptitle("Load duration curve of the NLS")
    fig.tight_layout()
    return fig


def plot_week(res: Results, carrier: str = "electricity", week: slice = WINTER_WEEK,
              label: str = "winter week"):
    fig, ax = plt.subplots(figsize=(11, 3.6))
    hours = np.arange(week.start, week.stop)
    for (node, c), v in res.flows.items():
        if c == carrier and np.any(v[week]):
            ax.plot(hours, v[week] / 1000, lw=1.2, label=node)
    ax.plot(hours, res.nls(carrier)[week] / 1000, color="black", lw=2, label="NLS")
    ax.axhline(0, color="grey", lw=0.6)
    ax.set_title(f"{carrier}: contribution per node, {label}")
    ax.set_xlabel("hour of the year")
    ax.set_ylabel("MWh/h")
    ax.legend(loc="upper left", bbox_to_anchor=(1.0, 1.0), fontsize=8)
    fig.tight_layout()
    return fig


def figures(res: Results) -> dict[str, plt.Figure]:
    figs = {"nls": plot_nls(res), "ldc": plot_ldc(res)}
    for c in res.carriers:
        figs[f"week_{c}_winter"] = plot_week(res, c, WINTER_WEEK, "winter week (15-21 Jan)")
        figs[f"week_{c}_summer"] = plot_week(res, c, SUMMER_WEEK, "summer week (1-7 Jul)")
    return figs


def write_report(res: Results, out_dir: str | Path = "output", title: str = "PowerNodes Lite") -> Path:
    """Save every figure as PNG, the flows as CSV, and one self-contained report.html."""
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    images = []
    for name, fig in figures(res).items():
        fig.savefig(out / f"{name}.png", dpi=110)
        buf = io.BytesIO()
        fig.savefig(buf, format="png", dpi=90)
        plt.close(fig)
        images.append(base64.b64encode(buf.getvalue()).decode())
    res.flows_frame().to_csv(out / "flows.csv", index_label="hour")

    fmt = "{:,.1f}".format
    nodes = pd.DataFrame([{"merit order": i + 1, "node": n.name, "type": type(n).__name__,
                           "carriers": ", ".join(n.carriers)} for i, n in enumerate(res.nodes)])
    html = f"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><title>{title}</title>
<style>body{{font-family:system-ui,sans-serif;margin:24px;color:#222}}
table{{border-collapse:collapse;margin:8px 0 24px}}td,th{{border:1px solid #ccc;padding:4px 8px;text-align:right}}
th{{background:#78A6B6;color:#fff}}img{{max-width:100%;display:block;margin:8px 0 24px}}</style></head><body>
<h1>{title}</h1>
<h2>Merit order</h2>{nodes.to_html(index=False)}
<h2>Energy balance per carrier</h2>{res.balance().to_html(float_format=fmt)}
<h2>Economics (WACC {res.wacc:.1%})</h2>{res.economics().to_html(float_format=fmt)}
<h2>Figures</h2>{''.join(f'<img src="data:image/png;base64,{b}">' for b in images)}
</body></html>"""
    path = out / "report.html"
    path.write_text(html, encoding="utf-8")
    return path
