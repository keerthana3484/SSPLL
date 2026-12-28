"""Generate additional detailed engineering graphs from actual HybridSSPLL outputs.

Complements python/analyze_results.py (graph1..5) without overwriting existing files.
"""

from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from config import SSPLLConfig
from sspll_model import HybridSSPLL


MODES = ("NARROW", "MEDIUM", "WIDE")
COLORS = {"NARROW": "#1f77b4", "MEDIUM": "#ff7f0e", "WIDE": "#2ca02c"}


def main() -> None:
    plots_dir = Path(__file__).resolve().parent.parent / "results" / "plots"
    plots_dir.mkdir(parents=True, exist_ok=True)

    results = {}
    for mode in MODES:
        cfg = SSPLLConfig(pi_mode=mode, num_ref_cycles=4000, random_seed=42)
        results[mode] = HybridSSPLL(cfg).run()

    # 1. Frequency Error vs Simulation Time
    fig, ax = plt.subplots(figsize=(9, 5))
    for mode in MODES:
        res = results[mode]
        ax.plot(res.time_us, res.freq_err_hz / 1e6, label=mode, color=COLORS[mode], lw=1.2)
    ax.axhline(5.0, color="#64748b", ls="--", lw=0.9, label="±5 MHz FLL Handoff Threshold")
    ax.axhline(-5.0, color="#64748b", ls="--", lw=0.9)
    ax.axhline(0.0, color="black", ls=":", lw=0.8)
    ax.set_xlabel("Time (us)")
    ax.set_ylabel("Frequency Error (MHz)")
    ax.set_title("Frequency Error vs Simulation Time (f_ref=100 MHz, f_target=2.4 GHz, seed=42)")
    ax.grid(True, alpha=0.3)
    ax.legend(loc="lower right")
    plt.tight_layout()
    fig.savefig(plots_dir / "eng_03_frequency_error_vs_time.png", dpi=200)
    plt.close(fig)

    # 2. DCO Control Word vs Simulation Time
    fig, ax = plt.subplots(figsize=(9, 5))
    for mode in MODES:
        res = results[mode]
        ax.plot(res.time_us, res.control_word, label=mode, color=COLORS[mode], lw=1.2)
    ax.axhline(800, color="black", ls="--", lw=0.9, label="Ideal Lock Word (+800 LSB)")
    ax.set_xlabel("Time (us)")
    ax.set_ylabel("DCO Control Word (12-bit signed LSB)")
    ax.set_title("DCO Control Word vs Simulation Time (100 kHz/LSB, f_free=2.32 GHz)")
    ax.grid(True, alpha=0.3)
    ax.legend(loc="lower right")
    plt.tight_layout()
    fig.savefig(plots_dir / "eng_04_control_word_vs_time.png", dpi=200)
    plt.close(fig)

    # 3. Zoomed Lock Acquisition & FLL-to-Phase Handoff (0 to 2.5 us)
    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(9, 7), sharex=True)
    zoom_n = 250  # 2.5 us
    for mode in MODES:
        res = results[mode]
        ax1.plot(res.time_us[:zoom_n], res.freq_err_hz[:zoom_n] / 1e6, label=mode, color=COLORS[mode], lw=1.3)
        ax2.plot(res.time_us[:zoom_n], res.control_word[:zoom_n], label=mode, color=COLORS[mode], lw=1.3)

    t_handoff = results["MEDIUM"].time_us[results["MEDIUM"].handoff_cycle]
    ax1.axhline(5.0, color="#64748b", ls="--", lw=0.9, label="±5 MHz Handoff Threshold")
    ax1.axhline(-5.0, color="#64748b", ls="--", lw=0.9)
    ax1.axvline(t_handoff, color="#2563eb", ls="-.", lw=1.1, label=f"FLL Handoff ({t_handoff:.2f} us)")
    ax1.set_ylabel("Frequency Error (MHz)")
    ax1.set_title("Zoomed FLL Acquisition & Bumpless Handoff to Phase Loop (0 to 2.5 us)")
    ax1.grid(True, alpha=0.3)
    ax1.legend(loc="lower right")

    ax2.axvline(t_handoff, color="#2563eb", ls="-.", lw=1.1, label=f"FLL Handoff ({t_handoff:.2f} us)")
    ax2.axhline(800, color="black", ls="--", lw=0.9, label="Target (+800 LSB)")
    ax2.set_xlabel("Time (us)")
    ax2.set_ylabel("DCO Control Word (LSB)")
    ax2.grid(True, alpha=0.3)
    ax2.legend(loc="lower right")

    plt.tight_layout()
    fig.savefig(plots_dir / "eng_05_fll_handoff_zoom.png", dpi=200)
    plt.close(fig)

    print("Generated eng_03_frequency_error_vs_time.png, eng_04_control_word_vs_time.png, eng_05_fll_handoff_zoom.png")


if __name__ == "__main__":
    main()
