"""Main runner for the Hybrid SSPLL behavioral simulation.

Runs NARROW, MEDIUM, and WIDE PI loop filter configurations, prints
acquisition and steady-state metrics, and saves comparison plots.
"""

from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from config import PI_MODES, SSPLLConfig
from sspll_model import HybridSSPLL, SimulationResult


def summarize_result(res: SimulationResult) -> str:
    """Compute and format key performance metrics for one simulation run."""
    tail_start = int(0.75 * len(res.time_us))
    ss_freq_err_khz = float(np.mean(res.freq_err_hz[tail_start:]) / 1e3)
    ss_freq_rms_khz = float(np.std(res.freq_err_hz[tail_start:]) / 1e3)
    ss_phase_rms_mcycles = float(np.std(res.phase_err_cycles[tail_start:]) * 1e3)
    final_word = int(res.control_word[-1])

    handoff_str = (
        f"cycle {res.handoff_cycle} ({res.time_us[res.handoff_cycle]:.2f} us)"
        if res.handoff_cycle is not None
        else "NOT ACHIEVED"
    )
    return (
        f"[{res.mode:6s}] FLL handoff: {handoff_str} | "
        f"SS freq err mean: {ss_freq_err_khz:+.2f} kHz, "
        f"RMS: {ss_freq_rms_khz:.2f} kHz | "
        f"SS phase RMS: {ss_phase_rms_mcycles:.3f} mcycles | "
        f"Final DCO word: {final_word}"
    )


def plot_results(results: list[SimulationResult], output_dir: Path) -> Path:
    """Generate and save a 3-panel comparison plot across all PI modes."""
    output_dir.mkdir(parents=True, exist_ok=True)
    fig, axes = plt.subplots(3, 1, figsize=(10, 9), sharex=True)

    for res in results:
        axes[0].plot(res.time_us, res.freq_err_hz / 1e6, label=res.mode, linewidth=1.2)
        axes[1].plot(res.time_us, res.phase_err_cycles, label=res.mode, linewidth=1.0, alpha=0.85)
        axes[2].plot(res.time_us, res.control_word, label=res.mode, linewidth=1.2)

    axes[0].axhline(5.0, color="gray", linestyle="--", linewidth=0.8, label="+/- 5 MHz handoff")
    axes[0].axhline(-5.0, color="gray", linestyle="--", linewidth=0.8)
    axes[0].set_ylabel("Freq Error (MHz)")
    axes[0].set_title("Hybrid SSPLL Behavioral Simulation: FLL Acquisition & PI Phase Lock")
    axes[0].grid(True, alpha=0.3)
    axes[0].legend(loc="lower right")

    axes[1].set_ylabel("Phase Error (cycles)")
    axes[1].grid(True, alpha=0.3)
    axes[1].legend(loc="upper right")

    axes[2].set_ylabel("DCO Control Word (LSB)")
    axes[2].set_xlabel("Time (us)")
    axes[2].grid(True, alpha=0.3)
    axes[2].legend(loc="lower right")

    plt.tight_layout()
    plot_path = output_dir / "sspll_modes_comparison.png"
    fig.savefig(plot_path, dpi=150)
    plt.close(fig)
    return plot_path


def main() -> None:
    results_dir = Path(__file__).resolve().parent.parent / "results" / "plots"
    results: list[SimulationResult] = []

    print("Running Hybrid SSPLL Behavioral Simulation...")
    for mode_name in ("WIDE", "MEDIUM", "NARROW"):
        gains = PI_MODES[mode_name]
        print(f"  Mode {mode_name}: Kp={gains.kp:.6f}, Ki={gains.ki:.6f}")
        cfg = SSPLLConfig(pi_mode=mode_name)
        sim = HybridSSPLL(cfg)
        res = sim.run()
        results.append(res)
        print("   ->", summarize_result(res))

    plot_path = plot_results(results, results_dir)
    print(f"Saved comparison plot to: {plot_path}")


if __name__ == "__main__":
    main()
