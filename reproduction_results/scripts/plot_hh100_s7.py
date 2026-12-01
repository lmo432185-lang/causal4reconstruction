"""Combine validated YAML analyses and run the author S7 plotting block."""
import argparse
import pickle

import matplotlib
matplotlib.use("Agg")

from causal4 import figrc
from analyze_hh100 import MODEL_DIRS, RESULTS, ROOT


def plot(model=None):
    figrc.fig_path = RESULTS / "supplementary/figures"
    figrc.fig_path.mkdir(parents=True, exist_ok=True)
    keys = [model] if model else list(MODEL_DIRS)
    data = {}
    for key in keys:
        base = RESULTS / "raw_results" / key
        if not (base / "analysis_complete").is_file():
            raise FileNotFoundError(f"Analysis incomplete: {base}")
        with (base / "data/HH100_conn_types_data_fig.pkl").open("rb") as stream:
            data[key] = pickle.load(stream)[key]
    script = ROOT / "code4data/HH100_recon_pnas.py"
    lines = script.read_text().splitlines(keepends=True)
    scope = {"data": data, "conn_types": keys}

    def section(first, last):
        code = "\n" * (first - 1) + "".join(lines[first - 1:last])
        exec(compile(code, str(script), "exec"), scope)

    section(1, 16)
    if model:
        scope["fig"], scope["ax"] = scope["plt"].subplots(1, 1, figsize=(7.67, 7), squeeze=False)
        section(63, 76)
        scope["fig"].savefig(figrc.fig_path / f"{model}_author_plot.pdf", transparent=True)
    else:
        # Combined outputs preserve the original author's model order and layout.
        section(24, 24)
        section(62, 77)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--model", choices=list(MODEL_DIRS))
    plot(parser.parse_args().model)
