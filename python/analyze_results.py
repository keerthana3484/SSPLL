"""Stage 4: Results, visualization, and performance analysis for the Hybrid SSPLL.

Generates the five required engineering plots, computes linearized open-loop
crossover frequency and phase margin, calculates steady-state RMS timing jitter
from actual simulation outputs, and exports numerical metrics to CSV.
"""

import csv
import math
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from config import PI_MODES, SSPLLConfig
from sspll_model import HybridSSPLL, SimulationResult


MODES = ("NARROW", "MEDIUM", "WIDE")
MODE_COLORS = {"NARROW": "#1f77b4", "MEDIUM": "#ff7f0e", "WIDE": "#2ca02c"}


def compute_open_loop_response(
    cfg: SSPLLConfig, freqs_hz: np.ndarray
) -> tuple[np.ndarray, np.ndarray, float, float]:
    """Compute linearized discrete-time open-loop frequency response L(e^{j2pi f Ts}).

    Linearized plant:
        K_pd_adc = 127 * 2 * pi  (ADC LSB / DCO cycle)
        H_pi(z)  = Kp + Ki / (1 - z^-1)
        H_dco(z) = (K_dco * Ts) * z^-1 / (1 - z^-1)
        L(z)     = K_pd_adc * H_pi(z) * H_dco(z)

    Returns:
        (mag_db, phase_deg, crossover_hz, phase_margin_deg)
    """
    ts = cfg.sample_period_s
    gains = PI_MODES[cfg.pi_mode.upper()]
    k_pd_adc = float((1 << (cfg.adc_bits - 1)) - 1) * 2.0 * math.pi
    k_dco_phi = cfg.dco_gain_hz_per_lsb * ts

    z = np.exp(1j * 2.0 * math.pi * freqs_hz * ts)
    z_inv = 1.0 / z
    one_minus_z_inv = 1.0 - z_inv

    h_pi = gains.kp + gains.ki / one_minus_z_inv
    h_dco = k_dco_phi * z_inv / one_minus_z_inv
    l_z = k_pd_adc * h_pi * h_dco

    mag_db = 20.0 * np.log10(np.abs(l_z))
    phase_deg = np.rad2deg(np.unwrap(np.angle(l_z)))
    # At DC, double integrator has -180 deg phase; unwrap starts near -180 deg
    if phase_deg[0] > 0:
        phase_deg -= 360.0

    # Find gain crossover (0 dB) via linear interpolation on log10(f)
    cross_indices = np.where((mag_db[:-1] >= 0.0) & (mag_db[1:] < 0.0))[0]
    if len(cross_indices) == 0:
        return mag_db, phase_deg, float("nan"), float("nan")

    idx = int(cross_indices[0])
    frac = (0.0 - mag_db[idx]) / (mag_db[idx + 1] - mag_db[idx])
    log_fc = math.log10(freqs_hz[idx]) + frac * (
        math.log10(freqs_hz[idx + 1]) - math.log10(freqs_hz[idx])
    )
    crossover_hz = 10.0**log_fc
    phase_at_fc = phase_deg[idx] + frac * (phase_deg[idx + 1] - phase_deg[idx])
    phase_margin_deg = 180.0 + phase_at_fc
    return mag_db, phase_deg, crossover_hz, phase_margin_deg


def compute_lock_time_us(res: SimulationResult, threshold_cycles: float = 0.05) -> float:
    """Return time in us when |phase_err| enters and stays within threshold_cycles."""
    start = res.handoff_cycle if res.handoff_cycle is not None else 0
    for i in range(start, len(res.phase_err_cycles) - 100):
        if np.all(np.abs(res.phase_err_cycles[i:]) < threshold_cycles):
            return float(res.time_us[i])
    return float("nan")


def main() -> None:
    root_dir = Path(__file__).resolve().parent.parent
    plots_dir = root_dir / "results" / "plots"
    plots_dir.mkdir(parents=True, exist_ok=True)
    csv_path = root_dir / "results" / "summary_metrics.csv"

    sim_results: dict[str, SimulationResult] = {}
    configs: dict[str, SSPLLConfig] = {}
    for mode in MODES:
        cfg = SSPLLConfig(pi_mode=mode, num_ref_cycles=4000, random_seed=42)
        configs[mode] = cfg
        sim_results[mode] = HybridSSPLL(cfg).run()

    # Steady-state RMS jitter interval: 30.0 us to 40.0 us (cycles 3000..3999)
    ss_start_idx = 3000
    freqs_hz = np.logspace(4, math.log10(50.0e6), 4000)

    metrics_rows: list[dict[str, object]] = []
    ol_data: dict[str, tuple[np.ndarray, np.ndarray, float, float]] = {}

    for mode in MODES:
        cfg = configs[mode]
        res = sim_results[mode]
        mag_db, phase_deg, fc_hz, pm_deg = compute_open_loop_response(cfg, freqs_hz)
        ol_data[mode] = (mag_db, phase_deg, fc_hz, pm_deg)

        lock_time_us = compute_lock_time_us(res, threshold_cycles=0.05)
        timing_err_ps = (res.phase_err_cycles[ss_start_idx:] / cfg.f_target_hz) * 1e12
        rms_jitter_ps = float(np.std(timing_err_ps))
        final_freq_err_khz = float(np.mean(res.freq_err_hz[ss_start_idx:]) / 1e3)
        handoff_us = (
            float(res.time_us[res.handoff_cycle])
            if res.handoff_cycle is not None
            else float("nan")
        )

        metrics_rows.append(
            {
                "mode": mode,
                "kp": PI_MODES[mode].kp,
                "ki": PI_MODES[mode].ki,
                "bandwidth_mhz": fc_hz / 1e6,
                "phase_margin_deg": pm_deg,
                "fll_handoff_us": handoff_us,
                "lock_time_us": lock_time_us,
                "final_mean_freq_err_khz": final_freq_err_khz,
                "rms_jitter_ps": rms_jitter_ps,
            }
        )

    # Save CSV summary
    with csv_path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(metrics_rows[0].keys()))
        writer.writeheader()
        writer.writerows(metrics_rows)

    # --- GRAPH 1: Output Frequency During Acquisition ---
    fig, ax = plt.subplots(figsize=(9, 5))
    for mode in MODES:
        res = sim_results[mode]
        ax.plot(
            res.time_us,
            res.freq_hz / 1e9,
            label=mode,
            color=MODE_COLORS[mode],
            linewidth=1.3,
        )
    ax.axhline(2.4, color="black", linestyle="--", linewidth=1.0, label="Target (2.4 GHz)")
    ax.set_xlabel("Time (us)")
    ax.set_ylabel("Output Frequency (GHz)")
    ax.set_title("Graph 1: DCO Output Frequency During Acquisition")
    ax.grid(True, alpha=0.3)
    ax.legend(loc="lower right")
    plt.tight_layout()
    fig.savefig(plots_dir / "graph1_output_frequency.png", dpi=200)
    plt.close(fig)

    # --- GRAPH 2: Phase Error ---
    fig, ax = plt.subplots(figsize=(9, 5))
    for mode in MODES:
        res = sim_results[mode]
        ax.plot(
            res.time_us,
            res.phase_err_cycles,
            label=mode,
            color=MODE_COLORS[mode],
            linewidth=1.0,
            alpha=0.9,
        )
    ax.axhline(0.0, color="black", linestyle="--", linewidth=0.8)
    ax.set_xlabel("Time (us)")
    ax.set_ylabel("Phase Error (DCO cycles)")
    ax.set_title("Graph 2: Sub-Sampling Phase Error (Acquisition and Lock)")
    ax.grid(True, alpha=0.3)
    ax.legend(loc="upper right")
    plt.tight_layout()
    fig.savefig(plots_dir / "graph2_phase_error.png", dpi=200)
    plt.close(fig)

    # --- GRAPH 3: Open-Loop Gain ---
    fig, (ax_mag, ax_ph) = plt.subplots(2, 1, figsize=(9, 7), sharex=True)
    for mode in MODES:
        mag_db, phase_deg, fc_hz, pm_deg = ol_data[mode]
        ax_mag.semilogx(
            freqs_hz,
            mag_db,
            label=f"{mode} (fc={fc_hz/1e6:.2f} MHz, PM={pm_deg:.1f} deg)",
            color=MODE_COLORS[mode],
            linewidth=1.5,
        )
        ax_ph.semilogx(
            freqs_hz, phase_deg, label=mode, color=MODE_COLORS[mode], linewidth=1.5
        )
    ax_mag.axhline(0.0, color="black", linestyle="--", linewidth=0.9, label="0 dB")
    ax_mag.set_ylabel("Open-Loop Gain (dB)")
    ax_mag.set_title("Graph 3: Linearized Discrete-Time Open-Loop Bode Plot")
    ax_mag.set_ylim(-60, 80)
    ax_mag.grid(True, which="both", alpha=0.3)
    ax_mag.legend(loc="upper right")

    ax_ph.axhline(-180.0, color="black", linestyle="--", linewidth=0.9, label="-180 deg")
    ax_ph.set_xlabel("Frequency (Hz)")
    ax_ph.set_ylabel("Phase (degrees)")
    ax_ph.grid(True, which="both", alpha=0.3)
    ax_ph.legend(loc="lower left")
    plt.tight_layout()
    fig.savefig(plots_dir / "graph3_open_loop_gain.png", dpi=200)
    plt.close(fig)

    # --- GRAPH 4: Timing Jitter After Lock ---
    fig, ax = plt.subplots(figsize=(9, 5))
    for i, mode in enumerate(MODES):
        res = sim_results[mode]
        t_ss = res.time_us[ss_start_idx:]
        jitter_ps = (res.phase_err_cycles[ss_start_idx:] / configs[mode].f_target_hz) * 1e12
        rms_ps = float(np.std(jitter_ps))
        ax.plot(
            t_ss,
            jitter_ps,
            label=f"{mode} (RMS = {rms_ps:.3f} ps)",
            color=MODE_COLORS[mode],
            linewidth=0.9,
            alpha=0.85,
        )
    ax.set_xlabel("Time (us)")
    ax.set_ylabel("Timing Error (ps)")
    ax.set_title("Graph 4: Steady-State Timing Jitter After Lock (30 us to 40 us)")
    ax.grid(True, alpha=0.3)
    ax.legend(loc="upper right")
    plt.tight_layout()
    fig.savefig(plots_dir / "graph4_timing_jitter.png", dpi=200)
    plt.close(fig)

    # --- GRAPH 5: Comparison ---
    fig, axes = plt.subplots(2, 2, figsize=(10, 7))
    mode_labels = [r["mode"] for r in metrics_rows]
    colors = [MODE_COLORS[m] for m in mode_labels]

    panels = [
        ("bandwidth_mhz", "Loop Bandwidth / Crossover (MHz)"),
        ("phase_margin_deg", "Phase Margin (degrees)"),
        ("lock_time_us", "Phase Lock Time (us)"),
        ("rms_jitter_ps", "Steady-State RMS Jitter (ps)"),
    ]
    for ax, (key, title) in zip(axes.flat, panels):
        vals = [float(r[key]) for r in metrics_rows]
        bars = ax.bar(mode_labels, vals, color=colors, width=0.55)
        ax.set_title(title)
        ax.grid(True, axis="y", alpha=0.3)
        for bar, v in zip(bars, vals):
            ax.text(
                bar.get_x() + bar.get_width() / 2.0,
                bar.get_height(),
                f"{v:.2f}" if key != "rms_jitter_ps" else f"{v:.3f}",
                ha="center",
                va="bottom",
                fontsize=9,
            )

    fig.suptitle("Graph 5: Programmable PI Loop Filter Mode Comparison", fontsize=12)
    plt.tight_layout()
    fig.savefig(plots_dir / "graph5_comparison.png", dpi=200)
    plt.close(fig)

    print("Stage 4 Analysis Summary:")
    for row in metrics_rows:
        print(
            f"  {row['mode']:6s} | BW: {row['bandwidth_mhz']:.3f} MHz | "
            f"PM: {row['phase_margin_deg']:.2f} deg | "
            f"Lock: {row['lock_time_us']:.2f} us | "
            f"Jitter: {row['rms_jitter_ps']:.3f} ps | "
            f"SS Freq Err: {row['final_mean_freq_err_khz']:+.2f} kHz"
        )
    print(f"Saved CSV: {csv_path}")
    print(f"Saved 5 PNG graphs in: {plots_dir}")


if __name__ == "__main__":
    main()
