"""Run the author combined Figure 3 once all plotted inputs are ready."""
import os
import time

import matplotlib
matplotlib.use("Agg")

from causal4 import figrc
from estimate_hh10 import ROOT, RAW

inputs = {
    "HH10_scan_kl.pkl": RAW / "panel_verification/Figure3AB",
    "HH10_scan_delay.pkl": RAW / "panel_verification/Figure3C",
    "HH10_scan_s_dp.pkl": RAW / "panel_verification/Figure3D",
}
while not all((folder / filename).is_file() for filename, folder in inputs.items()):
    time.sleep(30)

destination = RAW / "panel_verification/Figure3_combined"
destination.mkdir(parents=True, exist_ok=True)
for filename, folder in inputs.items():
    path = destination / filename
    if not path.is_symlink():
        path.symlink_to(os.path.relpath(folder / filename, destination))
figrc.data_path = destination
figrc.fig_path = ROOT / "reproduction_results/figures/Figure_3"
script = ROOT / "manuscript_figs/Figure3.py"
source = script.read_text().replace("& data['k']==1", "& (data['k']==1)")
exec(compile(source, str(script), "exec"), {})
