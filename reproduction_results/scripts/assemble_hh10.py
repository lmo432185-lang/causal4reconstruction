"""Run the author analysis and plotting cells only after inputs are verified."""
from pathlib import Path
import argparse
import os

import matplotlib
matplotlib.use("Agg")
import numpy as np
import pandas as pd

from causal4 import figrc
from causal4.Causality import CausalityEstimator
from causal4.utils import Linear_R2
from estimate_hh10 import ROOT, RAW, MAX_TABLE_BYTES, grid

RESULTS = ROOT / "reproduction_results"
AUTHOR = ROOT / "code4data/param_scan_HH10.py"
AUTHOR_LINES = AUTHOR.read_text().splitlines(keepends=True)
DATA = RESULTS / "raw_results/HH10_analysis/data"
METRICS = ("CC", "MI", "GC", "TE")


def original(first, last, state, replacements=()):
    code = "".join(AUTHOR_LINES[first - 1:last])
    for before, after in replacements:
        if before not in code:
            raise ValueError(f"Cannot locate documented source expression: {before}")
        code = code.replace(before, after)
    exec(compile("\n" * (first - 1) + code, str(AUTHOR), "exec"), state)


def comparison(panel, row):
    output = RESULTS / "comparisons" / f"{panel}.csv"
    pd.DataFrame(row).to_csv(output, index=False)


def assert_cache(group, destination, selected, source_label):
    raw = RAW / source_label
    for job in selected:
        strength, k, l, dt, delay = job
        folder = raw / f"HH10_{strength:02d}"
        if not (folder / "simulation_complete").is_file():
            raise FileNotFoundError(f"Simulation is still pending: {folder}")
        dataset = folder / "EE/N=10"
        spike, = dataset.glob("*_spike_train.dat")
        estimator = CausalityEstimator(
            path=str(dataset) + "/", spk_fname=spike.name.removesuffix("_spike_train.dat"),
            N=10, T=1e8, DT=2e5, dt=dt, delay=delay, order=(k, l),
        )
        cache = dataset / estimator.causality_fname()
        if not cache.exists() or cache.stat().st_size != (l + 12) * 100 * 8:
            raise FileNotFoundError(f"Estimator output is still pending: {cache}")
        target = destination / cache.name
        if not target.is_symlink():
            target.symlink_to(os.path.relpath(cache, destination))
    conn = raw / "HH10_20/EE/N=10/connect_matrix-p=0.250.dat"
    if group == "coupling":
        for strength in range(31):
            other = raw / f"HH10_{strength:02d}/EE/N=10" / conn.name
            if conn.read_bytes() != other.read_bytes():
                raise ValueError(f"Adjacency differs at S={strength / 1000}")
    target = destination / conn.name
    if not target.is_symlink():
        target.symlink_to(os.path.relpath(conn, destination))


def analyze(group, l_one=False, source_label=""):
    data_dir = DATA.parent / source_label / "data"
    selected = grid(group)
    if group == "orders":
        selected = [x for x in selected if 100 * 2 ** (1 + x[1] + x[2]) * 8 <= MAX_TABLE_BYTES]
    if group == "delay" and l_one:
        selected = [x for x in selected if x[2] == 1]
    dataset = data_dir.parent / f"inputs_{group}"
    dataset.mkdir(parents=True, exist_ok=True)
    assert_cache(group, dataset, selected, source_label)
    figure = RESULTS / "figures" / ("Figure_2" if group == "dt" else "Figure_3")
    figure = figure / (source_label or "current")
    figure.mkdir(parents=True, exist_ok=True)
    data_dir.mkdir(parents=True, exist_ok=True)
    figrc.fig_path = figure
    figrc.data_path = data_dir
    state = {}
    original(1, 58, state)
    path_change = (("'../HH/data/N=10_scan_pm/'", repr(str(dataset) + "/")),)
    if group == "dt":
        original(62, 85, state, path_change)
        topology = np.fromfile(dataset / "connect_matrix-p=0.250.dat").reshape(10, 10)
        if topology[1, 2] != 1:
            raise ValueError("Author Fig. 2A pair 1→2 is not directly connected in this data")
        original(104, 163, state)
        with np.load(data_dir / "HH10_K=5-5_dt.npz") as result:
            dt = np.log10(result["dt"])
            rows = []
            for pair, order, residual in zip(
                ("2TDMI-TDCC²", "GC-TDCC²", "2TE-2TDMI", "GC-2TE"), (2, 3, 3, 2), result["res"]
            ):
                y = np.log10(residual)
                fit = np.polyfit(dt, y, 1)
                rows.append({"residual": pair, "slope": fit[0], "paper_order": order,
                             "r_squared": Linear_R2(dt, y, fit), "paper_r_squared_gt": 0.998})
        comparison("figure2a", [{**row, "simulator_revision": source_label or "current"} for row in rows])
    elif group == "orders":
        original(200, 238, state, path_change + (("np.arange(1, 29)", "np.arange(1, 24)"),))
        original(243, 293, state, (("& data_scan['k']==1", "& (data_scan['k']==1)"),))
        actual = state["data_scan"]
        series = actual.query("pre_id == 0 and post_id == 1").copy()
        series.to_csv(RESULTS / "comparisons/figure3ab_causal_values.csv", index=False)
    elif group == "delay":
        original(300, 312, state, path_change)
        if l_one:
            state["l_order"] = [1]
        original(317, 334, state)
        plot_changes = ()
        if l_one:
            plot_changes = (("enumerate((1, 5, 10, 20))", "enumerate((1,))"),
                            ("HH_scan_delay_multi-l.pdf", "HH_scan_delay_l1.pdf"),
                            ("HH10_scan_delay.pkl", "HH10_scan_delay_l1.pkl"),
                            ("plt.tight_layout()", "for unused in ax_right[1:]: unused.remove()\nplt.tight_layout()"))
        original(339, 375, state, plot_changes)
        rows = []
        for _, row in state["fig_data"].iterrows():
            for metric in METRICS:
                values, delays = row[metric], row.delay
                peak = np.nanargmax(values)
                rows.append({"source": row.pre_id, "target": row.post_id, "l": row.l, "metric": metric,
                             "peak_delay_ms": delays[peak], "peak": values[peak],
                             "max_reverse": np.max(values[delays < 0])})
        comparison("figure3c_l1" if l_one else "figure3c", rows)
    elif group == "coupling":
        original(380, 441, state, path_change)
        frame = state["data_scan"].query("pre_id == 0 and post_id == 1").sort_values("s")
        frame.to_csv(RESULTS / "comparisons/figure3d_causal_values.csv", index=False)
        mean = (frame.TE * 2 + frame["sum(MI)"] * 2 + frame.GC + frame["sum(CC2)"]) / 4
        basis = frame.s.to_numpy()[:20] ** 2
        fit = np.polyfit(basis, mean.to_numpy()[:20], 1)
        comparison("figure3d", [{"quadratic_coefficient": fit[0], "intercept": fit[1],
                                  "r_squared": Linear_R2(basis, mean.to_numpy()[:20], fit)}])


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("group", choices=["dt", "orders", "delay", "coupling"])
    parser.add_argument("--l-one", action="store_true")
    parser.add_argument("--source-label", default="")
    args = parser.parse_args()
    analyze(args.group, args.l_one, args.source_label)
