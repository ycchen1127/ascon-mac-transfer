"""Time tag generation. Run from the project root with python -m bench.run_bench."""
import secrets
import statistics
import timeit
from pathlib import Path

import ascon
from protocol import VARIANTS
from bench.report import save

OUT = Path(__file__).resolve().parents[1] / "runs" / "benchmark"


def measure(keys):
    raw, summary = [], []
    for length, loops in [(16, 30), (32, 30), (40, 30), (64, 20), (256, 10), (1024, 5)]:
        data = b"x" * length
        times = {v: [] for v in VARIANTS}
        for i in range(7):
            for v in (VARIANTS if i % 2 == 0 else VARIANTS[::-1]):
                timer = timeit.Timer(lambda: ascon.mac(keys[v], data, variant=v))
                timer.timeit(2)
                us = timer.timeit(loops) * 1e6 / loops
                times[v].append(us)
                raw.append([length, v, i+1, loops, round(us, 4)])
        summary.append([length] + [round(statistics.median(times[v]), 2) for v in VARIANTS])
    return raw, summary


def benchmark(out, keys):
    out.mkdir(parents=True, exist_ok=True)
    raw, summary = measure(keys)
    save(out, "raw.csv", ["bytes","variant","round","loops","mean_us"], raw)
    save(out, "summary.csv", ["bytes","Ascon-Mac_us","Ascon-Maca_us"], summary)
    return summary


if __name__ == "__main__":
    summary = benchmark(OUT, {v: secrets.token_bytes(16) for v in VARIANTS})
    print("Bytes    Ascon-Mac (us)    Ascon-Maca (us)")
    for size, a, b in summary:
        print(f"{size:5d}    {a:14.2f}    {b:15.2f}")
    print("Saved CSVs in runs/benchmark/")
