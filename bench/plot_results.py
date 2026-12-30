"""Plot the archived CSVs or a new run without modifying submitted figures."""
import csv
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[1]
COLORS = ("#1E4A73", "#00796F")
NAMES = ("Ascon-Mac", "Ascon-Maca")


def read(path):
    with path.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def plot(folder):
    out = ROOT / "runs" / "figures"
    out.mkdir(parents=True, exist_ok=True)
    summary, raw = read(folder / "summary.csv"), read(folder / "raw.csv")
    fig, ax = plt.subplots(figsize=(8, 4.3), layout="constrained")
    sizes = [int(row["bytes"]) for row in summary]
    for j, name in enumerate(NAMES):
        ax.barh([i + (j - .5)*.36 for i in range(len(sizes))],
                [float(row[name+"_us"]) for row in summary], height=.3,
                label=name, color=COLORS[j])
    ax.set_yticks(range(len(sizes)), [f"{n:,} B" for n in sizes])
    ax.invert_yaxis()
    ax.set_xlabel("Median time per tag (μs)")
    ax.legend(frameon=False, loc="upper right")
    ax.grid(axis="x", alpha=.22)
    ax.set_axisbelow(True)
    fig.savefig(out / "fig_cost.png", dpi=200)
    plt.close(fig)
    fig, axes = plt.subplots(1, 2, figsize=(9, 4), layout="constrained")
    for ax, size in zip(axes, [16, 1024]):
        for name, color, style in zip(NAMES, COLORS, ["o-", "s--"]):
            samples = sorted((int(r["round"]), float(r["mean_us"])) for r in raw
                             if r["variant"] == name and int(r["bytes"]) == size)
            x, y = zip(*samples)
            ax.plot(x, y, style, color=color, label=name)
        ax.set(title=f"{size:,} B", xlabel="Round", ylabel="Mean time per tag (μs)")
        ax.grid(axis="y", alpha=.22)
        ax.legend(frameon=False)
    fig.savefig(out / "fig_rounds.png", dpi=200)
    plt.close(fig)
    print("Saved two plots in runs/figures/")


if __name__ == "__main__":
    plot(Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "results")
