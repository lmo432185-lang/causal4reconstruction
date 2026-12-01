"""Inventory outputs, verify completed spike files, and collect measured metrics."""
from pathlib import Path
import shutil
import struct

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
RESULTS = ROOT / "reproduction_results"
RAW = RESULTS / "raw_results"
COMPARISONS = RESULTS / "comparisons"
BLOCK = 500_000


def validate_train(file, neurons, duration, records):
    data = np.memmap(file, dtype=np.float64, mode="r", shape=(records, 2))
    time_high = 0.0
    within_step_reorders = 0
    observed = np.zeros(neurons, dtype=np.int64)
    for start in range(0, records, BLOCK):
        times, units = data[start:start + BLOCK].T
        ids = units.astype(np.int64)
        # simHH writes firing neurons by index inside each 0.2 ms step.
        through_time = np.maximum(np.maximum.accumulate(times), time_high)
        if (not np.isfinite(times).all() or np.any(times < through_time - 0.200001)
                or times.min() < 0 or through_time[-1] > duration + 0.200001):
            raise ValueError(f"Invalid spike times in {file}")
        if not np.array_equal(ids, units) or ids.min() < 0 or ids.max() >= neurons:
            raise ValueError(f"Invalid neuron IDs in {file}")
        within_step_reorders += int(np.count_nonzero(np.diff(times) < 0))
        time_high = through_time[-1]
        observed += np.bincount(ids, minlength=neurons)
    return int(np.count_nonzero(observed)), within_step_reorders


def data_inventory():
    rows = []
    for path in sorted(RAW.rglob("*_spike_train.dat")):
        if path.is_symlink() or "benchmark" in path.parts:
            continue
        neurons = int(path.parent.name.split("=")[-1])
        duration = 1e8 if neurons == 10 else 1e7
        complete = (path.parents[2] / "simulation_complete").exists()
        size = path.stat().st_size
        records = size // 16
        with path.open("rb") as file:
            if records:
                file.seek((records - 1) * 16)
                last_spike, _ = struct.unpack("dd", file.read(16))
            else:
                last_spike = None
        unit_count = within_step_reorders = None
        if complete:
            if not records or size % 16:
                raise ValueError(f"Invalid dimensions in {path}")
            unit_count, within_step_reorders = validate_train(path, neurons, duration, records)
        rows.append({
            "file": str(path.relative_to(RESULTS)), "bytes": size, "duration_ms": duration,
            "neurons": neurons, "observed_spiking_units": unit_count, "spikes": records,
            "last_spike_ms": last_spike, "within_step_reorders": within_step_reorders, "state": "validated" if complete else "running",
            "connectivity_files": len(list(path.parent.glob("connect_matrix-*.dat"))),
            "state_files": len(list(path.parent.glob("*_state.dat"))),
        })
    return rows


def collect_numerical():
    rows = []
    figure_folders = {"HH100": "Figure_4", "HH100-LN": "Figure_5", "HH100-LN-Song2005": None}
    for folder in sorted(RAW.glob("HH100*")):
        source = folder / "auc.csv"
        if not (folder / "analysis_complete").exists():
            continue
        frame = pd.read_csv(source)
        for entry in frame.to_dict("records"):
            for kind in ("ground_truth_auc", "mixture_auc"):
                if pd.isna(entry[kind]):
                    continue
                expected = entry["paper_auc"] if folder.name != "HH100" or kind == "ground_truth_auc" else None
                rows.append({
                    "experiment": entry["panel"], "condition": folder.name + "/" + entry["subset"],
                    "metric": entry["metric"] + "/" + kind, "paper_value": expected,
                    "observed": entry[kind], "difference": entry[kind] - expected if expected is not None else None,
                    "status": "computed", "source": str(source.relative_to(RESULTS)),
                })
        plot_group = figure_folders.get(folder.name)
        if plot_group:
            destination = RESULTS / "figures" / plot_group
            destination.mkdir(parents=True, exist_ok=True)
            for figure in (folder / "figures").glob("*.pdf"):
                shutil.copy2(figure, destination / figure.name)

    references = {
        "Fig. 5C": ("drifting gratings", .950), "Fig. 5D": ("static gratings", .951),
        "Fig. 5E": ("natural scenes", .953), "Fig. 5F": ("natural movie", .967),
    }
    for label, (condition, expected) in references.items():
        rows.append({"experiment": label, "condition": condition, "metric": "AUC (paper caption)",
                     "paper_value": expected, "status": "blocked: NWB"})
    for label, expected in zip(("D/S", "D/Scene", "S/Scene", "D/Movie", "S/Movie", "Scene/Movie"),
                               (.79, .76, .82, .77, .75, .79)):
        rows.append({"experiment": "Fig. 5G", "condition": label, "metric": "TE similarity",
                     "paper_value": expected, "status": "blocked: NWB"})

    for filename, scope, condition_key in (
        ("figure2a.csv", "full matrix", "residual"),
        ("figure2a_masked.csv", "pair-mask verification", "metric"),
    ):
        file = COMPARISONS / filename
        if file.exists():
            for entry in pd.read_csv(file).to_dict("records"):
                for key, reference in (("slope", entry["paper_order"]), ("r_squared", 0.998)):
                    rows.append({"experiment": "Fig. 2A", "condition": entry[condition_key], "metric": key,
                                 "paper_value": reference, "observed": entry[key], "status": scope,
                                 "difference": entry[key] - reference, "source": f"comparisons/{filename}"})
    verification = COMPARISONS / "figure4b_masked.csv"
    if verification.is_file():
        for entry in pd.read_csv(verification).to_dict("records"):
            rows.append({
                "experiment": "Fig. 4B/S6C", "condition": "HH100/first20",
                "metric": entry["metric"] + "/ground_truth_auc",
                "paper_value": entry["paper_auc"], "observed": entry["observed_auc"],
                "difference": entry["difference"], "status": "pair-mask verification",
                "source": str(verification.relative_to(RESULTS)),
            })
    verification = COMPARISONS / "figure3c_masked.csv"
    if verification.is_file():
        for entry in pd.read_csv(verification).to_dict("records"):
            for key in ("peak_delay_ms", "peak", "max_reverse"):
                rows.append({
                    "experiment": "Fig. 3C", "condition": f'{entry["pre_id"]}→{entry["post_id"]}',
                    "metric": entry["metric"] + "/" + key, "observed": entry[key],
                    "status": "pair-mask verification", "source": str(verification.relative_to(RESULTS)),
                })
    verification = COMPARISONS / "figure3ab_order_summary.csv"
    if verification.is_file():
        for entry in pd.read_csv(verification).to_dict("records"):
            for key in ("relative_span", "order_28_vs_1"):
                rows.append({
                    "experiment": entry["panel"], "condition": "0→1",
                    "metric": entry["metric"] + "/" + key, "observed": entry[key],
                    "status": "pair-mask verification",
                    "source": str(verification.relative_to(RESULTS)),
                })
    verification = COMPARISONS / "figure3d.csv"
    if not verification.is_file():
        verification = COMPARISONS / "figure3d_masked.csv"
    if not verification.is_file():
        verification = COMPARISONS / "figure3d_fit_first20.csv"
    if verification.is_file():
        for entry in pd.read_csv(verification).to_dict("records"):
            for key in ("quadratic_coefficient", "intercept", "r_squared"):
                rows.append({
                    "experiment": "Fig. 3D", "condition": "0→1; first 20 strengths",
                    "metric": key, "observed": entry[key],
                    "status": "full matrix" if verification.name == "figure3d.csv" else "pair-mask verification",
                    "source": str(verification.relative_to(RESULTS)),
                })
    columns = ["experiment", "condition", "metric", "paper_value", "observed", "difference", "status", "source"]
    pd.DataFrame(rows, columns=columns).to_csv(COMPARISONS / "numerical_comparison.csv", index=False)


if __name__ == "__main__":
    pd.DataFrame(data_inventory()).to_csv(RESULTS / "data/simulation_files.csv", index=False)
    collect_numerical()
