"""Run the 20 transfer checks, then write timings and an offline HTML report."""
import argparse
import secrets
from pathlib import Path

from protocol import VARIANTS
from scenarios import run_cases
from bench.report import save, render
from bench.run_bench import benchmark

OUT = Path(__file__).resolve().parent / "runs" / "latest"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--amount", type=int, default=1000, help="Simulated amount in TWD")
    args = parser.parse_args()
    if not 1 <= args.amount <= 100000000:
        parser.error("Use a positive integer up to 100000000")
    keys = {v: secrets.token_bytes(16) for v in VARIANTS}
    print(f"Alice -> Bob | TWD {args.amount} | ID T001")
    rows = [r for v in VARIANTS for r in run_cases(v, keys[v], args.amount)]
    OUT.mkdir(parents=True, exist_ok=True)
    save(OUT, "tests.csv", ["variant","case","expected","actual","pass"], rows)
    if len(rows) != 20 or not all(r[-1] for r in rows):
        raise SystemExit("Check failed. Inspect runs/latest/tests.csv. HTML was not refreshed.")
    summary = benchmark(OUT, keys)
    render(OUT, args.amount, rows, summary)
    print("20/20 checks passed. Open runs/latest/report.html")


if __name__ == "__main__":
    main()
