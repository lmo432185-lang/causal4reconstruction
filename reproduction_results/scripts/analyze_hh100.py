"""Generate and validate the original HH100 analyses as simulations finish."""
import argparse
import ast
from pathlib import Path
import time

import matplotlib
matplotlib.use("Agg")
import numpy as np
import pandas as pd
from sklearn.metrics import roc_auc_score
import yaml

from causal4 import figrc
from causal4.Causality import CausalityEstimator

ROOT = Path(__file__).resolve().parents[2]
RESULTS = ROOT / "reproduction_results"
CONFIG_PATH = ROOT / "simulation_parameters_PNAS.yaml"
MODEL_DIRS = {
    "HH100": "HH100_00", "HH100-U": "HH100_01", "HH100-G": "HH100_02",
    "HH100-E": "HH100_03", "HH100-LN-Song2005": "HH100_04",
    "HH100-LN": "author-5be1d02/HH100_04",
}
METRICS = ("CC", "MI", "GC", "TE")


def configure_paths(data_dir, figure_dir):
    data_dir.mkdir(parents=True, exist_ok=True)
    figure_dir.mkdir(parents=True, exist_ok=True)
    figrc.data_path = data_dir
    figrc.fig_path = figure_dir


def compare(key, matched, fitted, output):
    rows = []
    subsets = [("all", matched)]
    if key == "HH100":
        subsets.append(("first20", matched.query("pre_id < 20 and post_id < 20")))
    for subset, frame in subsets:
        for metric in METRICS:
            score = roc_auc_score(frame.connection, frame[f"log-{metric}"])
            blind = fitted.at[metric, "auc_gauss"] if subset == "all" else None
            panel = {"all": "Fig. 4A/S6B", "first20": "Fig. 4B/S6C"}[subset] if key == "HH100" else "Fig. 5A–B" if key == "HH100-LN" else "Fig. S7"
            paper = {
                ("HH100-LN", "TE"): .997, ("HH100-LN-Song2005", "TE"): .90,
            }.get((key, metric))
            if key == "HH100":
                paper = 1.0
            rows.append({
                "panel": panel, "subset": subset, "metric": metric,
                "direct_pairs": int(frame.connection.sum()), "pairs": len(frame),
                "ground_truth_auc": score, "mixture_auc": blind, "paper_auc": paper,
                "ground_truth_minus_paper": score - paper if paper is not None else None,
                "mixture_minus_paper": blind - paper if blind is not None and paper is not None else None,
            })
    pd.DataFrame(rows).to_csv(output, index=False)


def analyze(key, dataset, case, durations=None):
    configure_paths(case / "data", case / "figures")
    cfg = yaml.load(CONFIG_PATH.read_text(), Loader=yaml.FullLoader)[key]
    cfg["path"] = str(dataset) + "/"
    if key == "HH100-LN-Song2005":
        # Current Decide_S uses the calibrated Song weights for random_S=4.
        # simHH still uses the unsuffixed on-disk name for that mode.
        cfg["spk_fname"] = cfg["spk_fname"].removesuffix("Song2005")
        cfg["conn_file"] = cfg["conn_file"].replace("LNSong2005", "LN")
    if durations:
        cfg.update(durations)
    estimator = CausalityEstimator(**cfg, n_thread=60)
    cache = dataset / estimator.causality_fname()
    wanted_bytes = cfg["N"] ** 2 * (cfg["order"][1] + 12) * 8
    if cache.exists() and cache.stat().st_size != wanted_bytes:
        raise ValueError(f"Unverified cache {cache}, expected {wanted_bytes} bytes")
    estimator.fetch_data(new_run=True)
    if cache.stat().st_size != wanted_bytes:
        raise ValueError(f"Incomplete cache {cache}")

    # Execute the original analysis block for this YAML entry. The other
    # entries have independent outputs. Only the data path is redirected.
    script = ROOT / "code4data/HH100_recon_pnas.py"
    tree = ast.parse(script.read_text())
    block = [node for node in tree.body if node.lineno <= 50]
    del block[block.index(next(node for node in block if isinstance(node, ast.With)))]
    ast_code = ast.Module(body=block, type_ignores=[])
    exec(compile(ast_code, str(script), "exec"), {"configs": {key: cfg}})

    matched = pd.read_pickle(case / "data/HH100_conn_types_data_recon.pkl")[key]
    fitted = pd.read_pickle(case / "data/HH100_conn_types_data_fig.pkl")[key]
    compare(key, matched, fitted, case / "auc.csv")
    print((case / "auc.csv").read_text(), flush=True)

    if key == "HH100":
        plot = ROOT / "manuscript_figs/Figure4.py"
        exec(compile(plot.read_text(), str(plot), "exec"), {})
    elif key == "HH100-LN":
        plot = ROOT / "manuscript_figs/Figure5.py"
        simulated_panels = plot.read_text().split("# ROC curve", 1)[0]
        scope = {}
        exec(compile(simulated_panels, str(plot), "exec"), scope)
        scope["fig"].savefig(case / "figures/Figure5_AB.pdf", bbox_inches="tight", transparent=True)
    (case / "analysis_complete").touch()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--benchmark", action="store_true")
    parser.add_argument("models", nargs="*", choices=list(MODEL_DIRS))
    args = parser.parse_args()
    if args.benchmark:
        base = RESULTS / "raw_results/benchmark"
        analyze("HH100", base / "N=100/EE/N=100", base / "analysis", {"T": 20000})
    else:
        for key in args.models:
            raw = RESULTS / "raw_results" / MODEL_DIRS[key]
            while not (raw / "simulation_complete").exists():
                time.sleep(20)
            case = RESULTS / "raw_results" / key
            if (case / "analysis_complete").exists():
                print(f"{key} analysis already completed", flush=True)
                continue
            print(f"START {key} from {raw}", flush=True)
            analyze(key, raw / "EE/N=100", case)
            print(f"COMPLETE {key}", flush=True)
