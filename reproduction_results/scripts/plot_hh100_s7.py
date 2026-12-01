"""Combine independent validated YAML analyses and run the author's S7 plot cell."""
import pickle

import matplotlib
matplotlib.use("Agg")

from causal4 import figrc
from analyze_hh100 import MODEL_DIRS, RESULTS, ROOT

data = {}
for key in MODEL_DIRS:
    file = RESULTS / "raw_results" / key / "data/HH100_conn_types_data_fig.pkl"
    with file.open("rb") as stream:
        subset = pickle.load(stream)
    data[key] = subset[key]

figrc.data_path = RESULTS / "raw_results/HH100_combined"
figrc.data_path.mkdir(parents=True, exist_ok=True)
figrc.fig_path = RESULTS / "supplementary/figures"
figrc.fig_path.mkdir(parents=True, exist_ok=True)
with (figrc.data_path / "HH100_conn_types_data_fig.pkl").open("wb") as stream:
    pickle.dump(data, stream)
script = ROOT / "code4data/HH100_recon_pnas.py"
lines = script.read_text().splitlines(keepends=True)
selected = [(1, 16), (24, 24), (58, 77)]
scope = {}
for first, last in selected:
    section = "\n" * (first - 1) + "".join(lines[first - 1:last])
    exec(compile(section, str(script), "exec"), scope)
