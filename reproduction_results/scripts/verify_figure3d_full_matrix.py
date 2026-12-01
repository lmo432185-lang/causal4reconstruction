from pathlib import Path

import numpy as np
import pandas as pd

root = Path("reproduction_results")
raw = root / "raw_results"
comparison = root / "comparisons"

for index in range(31):
    name = (
        "TGIC2.0-K=1_1bin=0.50delay=3.00T=1.00e+08-"
        f"HHp=0.25s={index / 1000:.3f}f=0.100u=0.100.dat"
    )
    dataset = raw / f"HH10_{index:02d}"
    assert (dataset / "simulation_complete").is_file()
    full = np.fromfile(dataset / "EE/N=10" / name).reshape(100, 13)
    pair = np.fromfile(raw / f"panel_verification/Figure3D/S{index:02d}" / name).reshape(2, 13)
    np.testing.assert_array_equal(full[[1, 2]], pair, err_msg=f"S={index / 1000:.3f}")
    assert np.isfinite(pair).all(), f"S={index / 1000:.3f} includes non-finite plotted fields"

fields = ["quadratic_coefficient", "intercept", "r_squared"]
full_fit = pd.read_csv(comparison / "figure3d.csv")[fields]
masked_fit = pd.read_csv(comparison / "figure3d_masked.csv")[fields]
first_fit = pd.read_csv(comparison / "figure3d_fit_first20.csv")[fields]
np.testing.assert_allclose(full_fit, masked_fit, rtol=1e-7, atol=1e-13)
np.testing.assert_allclose(full_fit, first_fit, rtol=1e-7, atol=1e-13)

figure = root / "figures/Figure_3/fig3_scan_kl_s_delay10.pdf"
with figure.open("rb") as stream:
    assert stream.read(5) == b"%PDF-"

print("All 31 completed spike simulations and 31 full 10x10 estimator arrays verified.")
print("The two plotted pairs match exactly for all 13 fields and all 31 conditions (806 comparisons).")
print("The three first-20-point fits agree.")
print(full_fit.to_string(index=False))
print(f"Combined author Figure 3 exists ({figure.stat().st_size} bytes).")
