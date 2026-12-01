"""Run the author HH command parameters in separate result directories."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import argparse
import subprocess

ROOT = Path(__file__).resolve().parents[2]
RESULTS = ROOT / "reproduction_results"


def run(spec, simulator_root=ROOT, source_label=""):
    size, index = spec
    strength = f"{index / 1000:.1e}" if size == 10 else "0.02"
    duration = "1e8" if size == 10 else "1e7"
    name = f"HH{size}_{index:02d}"
    output = RESULTS / "raw_results" / source_label / name
    output.mkdir(parents=True, exist_ok=True)
    marker = output / "simulation_complete"
    if marker.is_file():
        print(f"{name} already completed", flush=True)
        return
    if any(output.iterdir()):
        raise RuntimeError(f"{output} already contains unverified data")
    command = [
        str(simulator_root / "bin/simHH"), f"--NE={size}",
        f"--S={' '.join([strength] * 4)}", f"--T_Max={duration}",
        "--fE=0.1", "--Nu=0.1", f"--record_path={output}/", "--record_v=0",
    ]
    if size == 100:
        command.append(f"--random_S={index}")
    logfile = RESULTS / "logs" / source_label / f"{name}.log"
    logfile.parent.mkdir(parents=True, exist_ok=True)
    with logfile.open("x") as log:
        print(repr(command), file=log, flush=True)
        subprocess.run(command, cwd=simulator_root, stdout=log, stderr=subprocess.STDOUT, check=True)
    spikes, = output.rglob("*_spike_train.dat")
    state, = output.rglob("*_state.dat")
    if spikes.stat().st_size == 0 or spikes.stat().st_size % 16 or state.stat().st_size == 0:
        raise ValueError(f"{name} produced incomplete data")
    marker.touch()
    print(f"{name} complete, {spikes.stat().st_size // 16} spike events", flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("jobs", nargs="+", help="N:index (index is S in thousandths for N=10, random_S for N=100)")
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument("--simulator-root", type=Path, default=ROOT)
    parser.add_argument("--source-label", default="")
    args = parser.parse_args()
    specs = [tuple(map(int, spec.split(":"))) for spec in args.jobs]
    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        futures = [pool.submit(run, spec, args.simulator_root.resolve(), args.source_label) for spec in specs]
        for future in futures:
            future.result()
