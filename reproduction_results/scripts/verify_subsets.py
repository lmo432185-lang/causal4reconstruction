"""Independently check published panels using the author's pair-mask option."""
import argparse
import os
import time

import matplotlib
matplotlib.use("Agg")
import numpy as np
import pandas as pd
from sklearn.metrics import roc_auc_score

from causal4.Causality import CausalityEstimator
from causal4.figrc import line_rc
from causal4.utils import match_features
from estimate_hh10 import ROOT, RAW

RESULTS = ROOT / "reproduction_results"
MEASURES = {"CC": "sum(CC2)", "MI": "sum(MI)", "GC": "GC", "TE": "TE"}


def prepare(source, work, pairs):
    work.mkdir(parents=True, exist_ok=True)
    spike, = sorted(source.glob("*_spike_train.dat"))
    filename = spike.name.removesuffix("_spike_train.dat")
    target = work / spike.name
    if not target.exists():
        target.symlink_to(os.path.relpath(spike, work))
    mask = np.asarray(pairs, dtype=np.float64).T
    mask_file = work / "pairs.dat"
    if mask_file.exists():
        if not np.array_equal(np.fromfile(mask_file), mask.ravel()):
            raise ValueError(f"Mask differs in {work}")
    else:
        mask.tofile(mask_file)
    return filename, mask_file.name


def get_pairs(source, work, pairs, **parameters):
    name, mask = prepare(source, work, pairs)
    estimator = CausalityEstimator(path=str(work) + "/", spk_fname=name, mask_file=mask,
                                  n_thread=60, **parameters)
    expected = 8 * len(pairs) * (parameters["order"][1] + 12)
    cache = work / estimator.causality_fname()
    if cache.exists() and cache.stat().st_size != expected:
        raise ValueError(f"Incomplete existing cache: {cache}")
    result = estimator.fetch_data(new_run=True)
    if cache.stat().st_size != expected or list(zip(result.pre_id, result.post_id)) != pairs:
        raise ValueError(f"Invalid mask result: {cache}")
    return result


def check_benchmark():
    source = RAW / "benchmark/N=100/EE/N=100"
    work = RAW / "benchmark/mask_equivalence"
    params = dict(N=100, T=20000, DT=20000, dt=0.5, delay=3, order=(1, 1))
    pairs = [(i, j) for i in range(20) for j in range(20) if i != j]
    masked = get_pairs(source, work, pairs, **params)
    spike, = source.glob("*_spike_train.dat")
    reference = CausalityEstimator(path=str(source) + "/",
                                   spk_fname=spike.name.removesuffix("_spike_train.dat"), **params)
    subset = reference.fetch_data().query("pre_id < 20 and post_id < 20 and pre_id != post_id")
    pd.testing.assert_frame_equal(masked, subset.reset_index(drop=True), check_exact=True)
    print(f"Exact equality for all {len(masked)} represented rows and {len(masked.columns)} fields", flush=True)


def fig4b():
    run = RAW / "HH100_00"
    wait_for_simulation(run)
    source = run / "EE/N=100"
    work = RAW / "panel_verification/Figure4B"
    pairs = [(i, j) for i in range(20) for j in range(20) if i != j]
    params = dict(N=100, T=1e7, DT=2e4, dt=0.5, delay=3, order=(1, 1))
    values = get_pairs(source, work, pairs, **params)
    recon = match_features(values, N=100, conn_file=str(source / "connect_matrix-p=0.250.dat"))
    if len(recon) != 380:
        raise ValueError(f"Expected 380 complete Fig. 4B rows, got {len(recon)}")
    rows = []
    for key in MEASURES:
        value = roc_auc_score(recon.connection, recon[f"log-{key}"])
        rows.append({"metric": key, "pairs": len(recon), "direct_pairs": int(recon.connection.sum()),
                     "observed_auc": value, "paper_auc": 1.0, "difference": value - 1.0})
    summary = pd.DataFrame(rows)
    summary.to_csv(RESULTS / "comparisons/figure4b_masked.csv", index=False)
    print(summary.to_string(index=False), flush=True)

    # Execute the author's panel-B histogram block on the same first-20 pair rows.
    import matplotlib.pyplot as plt
    from matplotlib.ticker import FuncFormatter
    script = ROOT / "manuscript_figs/Figure4.py"
    source_lines = script.read_text().splitlines(keepends=True)
    figure, panel = plt.subplots(figsize=(6.5, 4.5))
    scope = {"data_recon": recon, "ax": {1: panel}, "np": np, "line_rc": line_rc,
             "sci_formatter": FuncFormatter(lambda x, pos: r"$10^{%d}$" % x)}
    code = "".join(source_lines[30:42])
    exec(compile("\n" * 30 + code, str(script), "exec"), scope)
    panel.text(-0.15, 1.05, "B", fontsize=24, transform=panel.transAxes)
    directory = RESULTS / "figures/Figure_4"
    directory.mkdir(parents=True, exist_ok=True)
    figure.savefig(directory / "Figure4B_pair_mask_verification.pdf", bbox_inches="tight", transparent=True)


def wait_for_simulation(run):
    while not (run / "simulation_complete").is_file():
        time.sleep(20)


def fig3c():
    run = RAW / "HH10_20"
    wait_for_simulation(run)
    source = run / "EE/N=10"
    work = RAW / "panel_verification/Figure3C"
    pairs = [(0, 1), (1, 0), (0, 2), (2, 0)]
    params = dict(N=10, T=1e8, DT=2e5, dt=0.5, order=(1, 1))
    segments = []
    for delay in np.arange(81) * 0.5:
        print(f"Checking delay {delay:.1f} ms", flush=True)
        result = get_pairs(source, work, pairs, delay=delay, **params)
        segments.append(result.assign(delay=delay))
    data = pd.concat(segments, ignore_index=True)
    data.to_csv(work / "causal_values.csv", index=False)
    delay = np.arange(-80, 81) * .5
    rows = []
    curves = []
    for source_index, target in ((0, 1), (0, 2)):
        row = {"l": 1, "pre_id": source_index, "post_id": target, "delay": delay}
        fwd = data.query("pre_id == @source_index and post_id == @target").sort_values("delay")
        rev = data.query("pre_id == @target and post_id == @source_index").sort_values("delay")
        for key, column in MEASURES.items():
            values = np.r_[rev[column].to_numpy()[:0:-1], fwd[column].to_numpy()] * (2 if key in ("MI", "TE") else 1)
            row[key] = values
            peak = np.argmax(values)
            rows.append({"pre_id": source_index, "post_id": target, "metric": key,
                         "peak_delay_ms": delay[peak], "peak": values[peak],
                         "max_reverse": np.max(values[delay < 0])})
        curves.append(row)
    summary = pd.DataFrame(rows)
    summary.to_csv(RESULTS / "comparisons/figure3c_masked.csv", index=False)
    print(summary.to_string(index=False), flush=True)
    pd.DataFrame(curves).to_pickle(work / "HH10_scan_delay.pkl")

    import matplotlib.pyplot as plt
    script = ROOT / "manuscript_figs/Figure3.py"
    source_lines = script.read_text().splitlines(keepends=True)
    figure, panel = plt.subplots(figsize=(6, 5))
    scope = {"pd": pd, "np": np, "line_rc": line_rc, "data_path": work, "ax": {(1, 0): panel}}
    code = "".join(source_lines[49:68])
    exec(compile("\n" * 49 + code, str(script), "exec"), scope)
    panel.text(-0.15, 1.05, "C", fontsize=24, transform=panel.transAxes)
    directory = RESULTS / "figures/Figure_3"
    directory.mkdir(parents=True, exist_ok=True)
    figure.savefig(directory / "Figure3C_pair_mask_verification.pdf", bbox_inches="tight", transparent=True)


def fig2a():
    from causal4 import figrc
    from causal4.utils import Linear_R2

    run = RAW / "author-5be1d02/HH10_20"
    wait_for_simulation(run)
    source = run / "EE/N=10"
    work = RAW / "panel_verification/Figure2A_author-5be1d02"
    pairs = [(1, 2), (4, 8)]
    adjacency = np.fromfile(source / "connect_matrix-p=0.250.dat").reshape(10, 10)
    if not all(adjacency[pre, post] == 1 for pre, post in pairs):
        raise ValueError("Historical inputs do not contain the original direct pairs")
    counts = []
    for dt in (.5, .25, .125, .0625, .03125, .015625):
        print(f"Checking dt {dt:.6f} ms", flush=True)
        result = get_pairs(source, work, pairs, N=10, T=1e8, DT=2e5, dt=dt, delay=3, order=(5, 5))
        counts.append(result.assign(dt=dt))
    data = pd.concat(counts, ignore_index=True)
    data.to_csv(work / "causality_Delta_p_by_dt.csv", index=False)
    figrc.data_path = work
    figrc.fig_path = RESULTS / "figures/Figure_2"
    figrc.fig_path.mkdir(parents=True, exist_ok=True)

    author_analysis = ROOT / "code4data/param_scan_HH10.py"
    author_lines = author_analysis.read_text().splitlines(keepends=True)
    scope = {"data_scan_dt": data, "pm_causal": {"order": (5, 5)}}
    for first, last in ((1, 58), (117, 129)):
        block = "\n" * (first - 1) + "".join(author_lines[first - 1:last])
        exec(compile(block, str(author_analysis), "exec"), scope)

    paper_plot = ROOT / "manuscript_figs/Figure2.py"
    plot_code = "".join(paper_plot.read_text().splitlines(keepends=True)[:34])
    plot_scope = {}
    exec(compile(plot_code, str(paper_plot), "exec"), plot_scope)
    plot_scope["ax"][1].remove()
    plot_scope["fig"].savefig(figrc.fig_path / "Figure2A_pair_mask_verification.pdf", bbox_inches="tight")
    x = np.log10(scope["dt"])
    rows = []
    for relation, order, residual in zip(
        ("2TDMI-TDCC²", "GC-TDCC²", "2TE-2TDMI", "GC-2TE"), (2, 3, 3, 2), scope["residues"]
    ):
        y = np.log10(residual)
        fitted = np.polyfit(x, y, 1)
        rows.append({"metric": relation, "slope": fitted[0], "paper_order": order,
                     "r_squared": Linear_R2(x, y, fitted), "paper_r_squared_gt": 0.998})
    output = pd.DataFrame(rows)
    output.to_csv(RESULTS / "comparisons/figure2a_masked.csv", index=False)
    print(output.to_string(index=False), flush=True)


def fig3ab():
    from causal4 import figrc
    run = RAW / "HH10_20"
    wait_for_simulation(run)
    source = run / "EE/N=10"
    work = RAW / "panel_verification/Figure3AB"
    directions = [(0, 1), (1, 0)]
    orders = list(dict.fromkeys(pair for order in range(1, 29) for pair in ((order, 1), (1, order))))
    common = dict(N=10, T=1e8, DT=2e5, dt=.5, delay=3)
    columns = ["pre_id", "post_id", *MEASURES.values()]
    counts = []
    for k, l in orders:
        print(f"Checking (k,l)=({k},{l})", flush=True)
        if max(k, l) >= 24:
            # Limit the original dense allocation to one pair at a time.
            pair_frames = [
                get_pairs(source, work / f"{i}to{j}", [(i, j)], order=(k, l), **common)
                for i, j in directions
            ]
            estimates = pd.concat(pair_frames, ignore_index=True)
        else:
            estimates = get_pairs(source, work, directions, order=(k, l), **common)
        counts.append(estimates[columns].assign(k=k, l=l))
    values = pd.concat(counts, ignore_index=True)
    if len(values) != 110 or not np.isfinite(values[list(MEASURES.values())].to_numpy()).all():
        raise ValueError("Incomplete HH10 k/l panel verification")
    values.to_pickle(work / "HH10_scan_kl.pkl")
    values.to_csv(RESULTS / "comparisons/figure3ab_masked.csv", index=False)
    figrc.data_path = work
    figrc.fig_path = RESULTS / "figures/Figure_3"
    figrc.fig_path.mkdir(parents=True, exist_ok=True)
    script = ROOT / "manuscript_figs/Figure3.py"
    block = "".join(script.read_text().splitlines(keepends=True)[:47])
    block = block.replace("& data['k']==1", "& (data['k']==1)")
    scope = {}
    exec(compile(block, str(script), "exec"), scope)
    for axes in scope["ax"][1]:
        axes.remove()
    for axes, label in zip(scope["ax"][0], "AB"):
        axes.text(-.2, 1.08, label, transform=axes.transAxes, fontsize=24)
    scope["fig"].savefig(figrc.fig_path / "Figure3AB_pair_mask_verification.pdf",
                        bbox_inches="tight", transparent=True)


def fig3d():
    from causal4.utils import Linear_R2

    work = RAW / "panel_verification/Figure3D"
    params = dict(N=10, T=1e8, DT=2e5, dt=.5, delay=3, order=(1, 1))
    pairs = [(0, 1), (0, 2)]
    values = []
    pending = list(range(31))
    while pending:
        for strength in pending[:]:
            run = RAW / f"HH10_{strength:02d}"
            if not (run / "simulation_complete").is_file():
                continue
            print(f"Checking S={strength / 1000:.3f}", flush=True)
            result = get_pairs(run / "EE/N=10", work / f"S{strength:02d}", pairs, **params)
            values.append(result.assign(s=strength / 1000))
            pending.remove(strength)
            observed = pd.concat(values, ignore_index=True).sort_values(["s", "pre_id", "post_id"])
            progress_file = RESULTS / "comparisons/figure3d_progress.csv"
            temporary = progress_file.with_suffix(".tmp")
            observed.to_csv(temporary, index=False)
            temporary.replace(progress_file)
        if pending:
            time.sleep(20)
    observed.to_pickle(work / "HH10_scan_s_dp.pkl")

    import matplotlib.pyplot as plt
    from scipy.optimize import curve_fit
    script = ROOT / "manuscript_figs/Figure3.py"
    source_lines = script.read_text().splitlines(keepends=True)
    figure, panel = plt.subplots(figsize=(6, 5))
    scope = {"pd": pd, "np": np, "line_rc": line_rc, "data_path": work,
             "curve_fit": curve_fit, "key_map": MEASURES, "ax": {(1, 1): panel}}
    code = "".join(source_lines[70:93])
    exec(compile("\n" * 70 + code, str(script), "exec"), scope)
    panel.text(-.15, 1.05, "D", fontsize=24, transform=panel.transAxes)
    directory = RESULTS / "figures/Figure_3"
    directory.mkdir(parents=True, exist_ok=True)
    figure.savefig(directory / "Figure3D_pair_mask_verification.pdf", bbox_inches="tight", transparent=True)
    slope, intercept = scope["pval"]
    x = scope["df_plot"].s.to_numpy()[:20] ** 2
    y = scope["causal_mean"].to_numpy()[:20]
    summary = pd.DataFrame([{"quadratic_coefficient": slope, "intercept": intercept,
                             "r_squared": Linear_R2(x, y, [slope, intercept])}])
    summary.to_csv(RESULTS / "comparisons/figure3d_masked.csv", index=False)
    print(summary.to_string(index=False), flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("panel", choices=("benchmark", "figure4b", "figure3c", "figure2a", "figure3ab", "figure3d"))
    args = parser.parse_args()
    {"benchmark": check_benchmark, "figure4b": fig4b, "figure3c": fig3c, "figure2a": fig2a, "figure3ab": fig3ab, "figure3d": fig3d}[args.panel]()
