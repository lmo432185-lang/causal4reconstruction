"""Checkpoint each author HH10 estimator invocation with its unmodified parameters."""
import argparse
from pathlib import Path
import time

import numpy as np

from causal4.Causality import CausalityEstimator

ROOT = Path(__file__).resolve().parents[2]
RAW = ROOT / "reproduction_results/raw_results"
MAX_TABLE_BYTES = 28 * 1024**3


def spec(strength, k, l, dt=0.5, delay=3.0):
    return (strength, k, l, dt, delay)


def grid(group):
    if group == "dt":
        return [spec(20, 5, 5, dt=dt) for dt in (0.5, 0.25, 0.125, 0.0625, 0.03125, 0.015625)]
    if group == "orders":
        return [spec(20, k, l) for i in range(1, 29) for k, l in dict.fromkeys(((i, 1), (1, i)))]
    if group == "delay":
        return [spec(20, 1, l, delay=delay / 2) for l in (1, 5, 10, 20) for delay in range(81)]
    if group == "coupling":
        return [spec(strength, 1, 1) for strength in range(31)]
    raise ValueError(group)


def calculate(job, source_label=""):
    strength, k, l, dt, delay = job
    table_bytes = 100 * 2 ** (1 + k + l) * 8
    if table_bytes > MAX_TABLE_BYTES:
        print(f"BLOCKED {job}: probability table needs {table_bytes / 1024**3:g} GiB", flush=True)
        return True
    simulation = RAW / source_label / f"HH10_{strength:02d}"
    if not (simulation / "simulation_complete").exists():
        return False
    path = simulation / "EE/N=10"
    spikes, = path.glob("*_spike_train.dat")
    estimator = CausalityEstimator(
        path=str(path) + "/", spk_fname=spikes.name.removesuffix("_spike_train.dat"),
        N=10, T=1e8, DT=2e5, dt=dt, delay=delay, order=(k, l), n_thread=60,
    )
    cache = path / estimator.causality_fname()
    expected = (l + 12) * 100 * 8
    if not cache.exists():
        print(f"START {job}", flush=True)
        estimator.fetch_data(new_run=True)
    if cache.stat().st_size != expected:
        raise ValueError(f"Unverified estimator output {cache}")
    values = np.fromfile(cache, dtype=np.float64).reshape(100, l + 12)
    ids = np.indices((10, 10)).reshape(2, 100).T
    if not np.array_equal(values[:, 1:3], ids):
        raise ValueError(f"Wrong pair ordering in {cache}")
    print(f"COMPLETE {job}: {cache.name}", flush=True)
    return True


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("groups", nargs="+", choices=["dt", "orders", "delay", "coupling"])
    parser.add_argument("--source-label", default="")
    args = parser.parse_args()
    pending = list(dict.fromkeys(job for group in args.groups for job in grid(group)))
    while pending:
        for job in pending[:]:
            if calculate(job, args.source_label):
                pending.remove(job)
        if pending:
            time.sleep(20)
