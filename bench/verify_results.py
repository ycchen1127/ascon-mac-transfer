"""Check submitted tables, or pass a directory containing a fresh run."""
from pathlib import Path
from statistics import median
import csv
import math
import sys

SIZES = {16: 30, 32: 30, 40: 30, 64: 20, 256: 10, 1024: 5}
VARIANTS = ("Ascon-Mac", "Ascon-Maca")
EXPECTED = ["invalid"] * 4 + ["accept"] * 3 + ["duplicate", "accept", "accept"]


def read(path):
    with path.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def require(condition, detail):
    if not condition:
        raise ValueError(detail)


def verify(folder):
    raw = read(folder / "raw.csv")
    tests = read(folder / "tests.csv")
    summary = read(folder / "summary.csv")
    require(len(tests) == 20 and len(raw) == 84 and len(summary) == 6, "Wrong row count")
    require([int(row["bytes"]) for row in summary] == list(SIZES), "Unexpected sizes")
    for v in VARIANTS:
        cases = [r for r in tests if r["variant"] == v]
        require([r["actual"] for r in cases] == EXPECTED, v + ": unexpected decision")
        require(all(r["actual"] == r["expected"] and r["pass"] == "True"
                    for r in cases), v + ": failed case")
    print("20 decisions verified. 84 batch means. 12 median checks.")
    print("bytes | Ascon-Mac us | Ascon-Maca us | time saved")
    for row in summary:
        size = int(row["bytes"])
        medians = []
        for v in VARIANTS:
            batch = [r for r in raw if int(r["bytes"]) == size and r["variant"] == v]
            require(sorted(int(r["round"]) for r in batch) == list(range(1, 8)), "Missing rounds")
            require(all(int(r["loops"]) == SIZES[size] for r in batch), "Invalid loop count")
            values = [float(r["mean_us"]) for r in batch]
            require(all(math.isfinite(x) and x > 0 for x in values), "Invalid timing")
            t = median(values)
            require(abs(t - float(row[v + "_us"])) <= 0.0051, f"Mismatch at {size} B, {v}")
            medians.append(t)
        a, b = medians
        print(f"{size:5} | {a:12.2f} | {b:13.2f} | {1-b/a:9.2%}")
    print("OK")


if __name__ == "__main__":
    verify(Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parents[1] / "results")
