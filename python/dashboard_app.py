"""Interactive Engineering Simulation Dashboard for the Hybrid SSPLL.

Uses LiveSSPLLSession (live_session.py), HybridSSPLL (sspll_model.py),
and linearized Bode analysis (analyze_results.py) without modifying any
core simulation logic.
"""

import io
import math
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import streamlit as st

# Ensure sibling modules in python/ are importable regardless of launch CWD
PYTHON_DIR = Path(__file__).resolve().parent
if str(PYTHON_DIR) not in sys.path:
    sys.path.insert(0, str(PYTHON_DIR))

from analyze_results import compute_lock_time_us, compute_open_loop_response
from config import PI_MODES, SSPLLConfig
from live_session import LiveSSPLLSession
from sspll_model import HybridSSPLL


st.set_page_config(
    page_title="Hybrid SSPLL | Digital Loop Filter Simulator",
    layout="wide",
    initial_sidebar_state="expanded",
)

# Dark engineering theme (black/charcoal background, silver/blue accents)
st.markdown(
    """
    <style>
    .stApp {
        background-color: #0b0e14;
        color: #e2e8f0;
        font-family: "Inter", "Segoe UI", system-ui, -apple-system, sans-serif;
    }
    [data-testid="stSidebar"] {
        background-color: #111622;
        border-right: 1px solid #1e293b;
    }
    .kpi-card {
        background-color: #121826;
        border: 1px solid #1e293b;
        border-radius: 6px;
        padding: 12px 14px;
        margin-bottom: 8px;
    }
    .kpi-label {
        color: #94a3b8;
        font-size: 0.75rem;
        text-transform: uppercase;
        letter-spacing: 0.05em;
        margin-bottom: 4px;
    }
    .kpi-value {
        color: #f8fafc;
        font-size: 1.25rem;
        font-weight: 600;
        font-family: "JetBrains Mono", "Consolas", monospace;
    }
    .status-badge {
        display: inline-block;
        padding: 4px 10px;
        border-radius: 4px;
        font-size: 0.85rem;
        font-weight: 600;
        font-family: "JetBrains Mono", "Consolas", monospace;
    }
    .status-fll {
        background-color: #1e293b;
        color: #38bdf8;
        border: 1px solid #38bdf8;
    }
    .status-pullin {
        background-color: #1e293b;
        color: #cbd5e1;
        border: 1px solid #64748b;
    }
    .status-locked {
        background-color: #0f291e;
        color: #4ade80;
        border: 1px solid #22c55e;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

MODE_COLORS = {"NARROW": "#38bdf8", "MEDIUM": "#94a3b8", "WIDE": "#60a5fa"}


def _init_session_state() -> None:
    """Initialize Streamlit session_state objects once."""
    if "sspll_config" not in st.session_state:
        st.session_state.sspll_config = SSPLLConfig(pi_mode="MEDIUM")
    if "sspll_session" not in st.session_state:
        st.session_state.sspll_session = LiveSSPLLSession(st.session_state.sspll_config)
    if "is_running" not in st.session_state:
        st.session_state.is_running = False
    if "selected_mode" not in st.session_state:
        st.session_state.selected_mode = st.session_state.sspll_config.pi_mode


def _render_kpi(label: str, value: str) -> None:
    st.markdown(
        f'<div class="kpi-card">'
        f'<div class="kpi-label">{label}</div>'
        f'<div class="kpi-value">{value}</div>'
        f"</div>",
        unsafe_allow_html=True,
    )


def _format_status_label(raw_status: str) -> tuple[str, str]:
    mapping = {
        "FLL_ACQUIRING": ("FLL ACQUIRING", "status-fll"),
        "PHASE_PULL_IN": ("PHASE PULL-IN", "status-pullin"),
        "LOCKED": ("LOCKED", "status-locked"),
    }
    return mapping.get(raw_status, (raw_status, "status-pullin"))


def _build_live_plots(session: LiveSSPLLSession) -> go.Figure:
    """Build 4 synchronized interactive Plotly charts from live session history."""
    fig = make_subplots(
        rows=2,
        cols=2,
        subplot_titles=(
            "DCO Output Frequency vs Time",
            "Sub-Sampling Phase Error vs Time",
            "DCO Control Word vs Time",
            "Frequency Error vs Time",
        ),
        vertical_spacing=0.14,
        horizontal_spacing=0.08,
    )

    t = session.time_us
    if len(t) > 0:
        freq_ghz = [f / 1e9 for f in session.freq_hz]
        freq_err_mhz = [fe / 1e6 for fe in session.freq_err_hz]

        fig.add_trace(
            go.Scattergl(
                x=t, y=freq_ghz, mode="lines", name="DCO Freq (GHz)",
                line=dict(color="#38bdf8", width=1.6),
            ),
            row=1, col=1,
        )
        fig.add_trace(
            go.Scattergl(
                x=t, y=session.phase_err_cycles, mode="lines", name="Phase Err (cycles)",
                line=dict(color="#cbd5e1", width=1.3),
            ),
            row=1, col=2,
        )
        fig.add_trace(
            go.Scattergl(
                x=t, y=session.control_word_hist, mode="lines", name="Control Word (LSB)",
                line=dict(color="#60a5fa", width=1.5),
            ),
            row=2, col=1,
        )
        fig.add_trace(
            go.Scattergl(
                x=t, y=freq_err_mhz, mode="lines", name="Freq Err (MHz)",
                line=dict(color="#93c5fd", width=1.5),
            ),
            row=2, col=2,
        )

    fig.add_hline(y=2.4, line_dash="dash", line_color="#94a3b8", line_width=1, row=1, col=1)
    fig.add_hline(y=0.0, line_dash="dash", line_color="#94a3b8", line_width=1, row=1, col=2)
    fig.add_hline(y=5.0, line_dash="dot", line_color="#64748b", line_width=1, row=2, col=2)
    fig.add_hline(y=-5.0, line_dash="dot", line_color="#64748b", line_width=1, row=2, col=2)

    if session.handoff_cycle is not None and session.handoff_cycle < len(t):
        t_handoff = t[session.handoff_cycle]
        for r, c in ((1, 1), (1, 2), (2, 1), (2, 2)):
            fig.add_vline(
                x=t_handoff, line_dash="dash", line_color="#38bdf8",
                line_width=1, opacity=0.6, row=r, col=c,
            )

    fig.update_xaxes(title_text="Time (us)", gridcolor="#1e293b", zeroline=False)
    fig.update_yaxes(gridcolor="#1e293b", zeroline=False)
    fig.update_yaxes(title_text="Frequency (GHz)", row=1, col=1)
    fig.update_yaxes(title_text="Phase Error (cycles)", row=1, col=2)
    fig.update_yaxes(title_text="Control Word (LSB)", row=2, col=1)
    fig.update_yaxes(title_text="Freq Error (MHz)", row=2, col=2)

    fig.update_layout(
        template="plotly_dark",
        paper_bgcolor="#0b0e14",
        plot_bgcolor="#121826",
        height=600,
        margin=dict(l=50, r=20, t=45, b=40),
        showlegend=False,
        font=dict(color="#e2e8f0", size=11),
    )
    return fig


def _build_session_dataframe(session: LiveSSPLLSession) -> pd.DataFrame:
    """Build exportable DataFrame from LiveSSPLLSession history."""
    n = session.cycle
    op_states = ["FLL" if active else "SSPLL" for active in session.fll_active]
    return pd.DataFrame(
        {
            "Cycle": list(range(n)),
            "Time (us)": session.time_us,
            "DCO Frequency (Hz)": session.freq_hz,
            "Frequency Error (Hz)": session.freq_err_hz,
            "Phase Error (cycles)": session.phase_err_cycles,
            "ADC Output (LSB)": session.adc_code,
            "Control Word (LSB)": session.control_word_hist,
            "Integrator State (LSB)": session.integrator_hist,
            "Operating State": op_states,
        }
    )


@st.cache_data(show_spinner=False)
def _compute_mode_comparison() -> tuple[pd.DataFrame, dict[str, tuple[np.ndarray, np.ndarray, np.ndarray]]]:
    """Compute comparison metrics and Bode curves across NARROW, MEDIUM, WIDE."""
    freqs_hz = np.logspace(4, math.log10(50.0e6), 2000)
    ss_start_idx = 3000
    rows: list[dict[str, object]] = []
    bode_curves: dict[str, tuple[np.ndarray, np.ndarray, np.ndarray]] = {}

    for mode in ("NARROW", "MEDIUM", "WIDE"):
        cfg = SSPLLConfig(pi_mode=mode, num_ref_cycles=4000, random_seed=42)
        res = HybridSSPLL(cfg).run()
        mag_db, phase_deg, fc_hz, pm_deg = compute_open_loop_response(cfg, freqs_hz)
        lock_time_us = compute_lock_time_us(res, threshold_cycles=0.05)
        timing_err_ps = (res.phase_err_cycles[ss_start_idx:] / cfg.f_target_hz) * 1e12
        rms_jitter_ps = float(np.std(timing_err_ps))

        rows.append(
            {
                "Mode": mode,
                "Kp": PI_MODES[mode].kp,
                "Ki": PI_MODES[mode].ki,
                "Loop Bandwidth (MHz)": round(fc_hz / 1e6, 3),
                "Phase Margin (degrees)": round(pm_deg, 2),
                "Lock Time (us)": round(lock_time_us, 2),
                "Steady-State RMS Jitter (ps)": round(rms_jitter_ps, 3),
            }
        )
        bode_curves[mode] = (freqs_hz, mag_db, phase_deg)

    return pd.DataFrame(rows), bode_curves


def _build_comparison_figure(
    df: pd.DataFrame,
    bode_curves: dict[str, tuple[np.ndarray, np.ndarray, np.ndarray]],
) -> go.Figure:
    """Build interactive 2x2 Plotly bar charts for mode comparison."""
    fig = make_subplots(
        rows=2,
        cols=2,
        subplot_titles=(
            "Loop Bandwidth (MHz)",
            "Phase Margin (degrees)",
            "Lock Time (us)",
            "Steady-State RMS Jitter (ps)",
        ),
        vertical_spacing=0.18,
        horizontal_spacing=0.10,
    )

    metrics = [
        ("Loop Bandwidth (MHz)", 1, 1),
        ("Phase Margin (degrees)", 1, 2),
        ("Lock Time (us)", 2, 1),
        ("Steady-State RMS Jitter (ps)", 2, 2),
    ]
    colors = [MODE_COLORS[m] for m in df["Mode"]]

    for col_name, r, c in metrics:
        fig.add_trace(
            go.Bar(
                x=df["Mode"],
                y=df[col_name],
                marker_color=colors,
                text=df[col_name],
                textposition="outside",
                name=col_name,
            ),
            row=r,
            col=c,
        )

    fig.update_xaxes(gridcolor="#1e293b")
    fig.update_yaxes(gridcolor="#1e293b")
    fig.update_layout(
        template="plotly_dark",
        paper_bgcolor="#0b0e14",
        plot_bgcolor="#121826",
        height=520,
        margin=dict(l=50, r=20, t=45, b=40),
        showlegend=False,
        font=dict(color="#e2e8f0", size=11),
    )
    return fig


def _render_live_tab(session: LiveSSPLLSession) -> None:
    """Render the Live Simulation tab."""
    status_text, status_cls = _format_status_label(session.lock_status)
    handoff_str = (
        f"Cycle {session.handoff_cycle} ({session.time_us[session.handoff_cycle]:.2f} us)"
        if session.handoff_cycle is not None
        else "Pending (|f_err| < 5 MHz for 5 checks)"
    )

    st.markdown(
        f'<span class="status-badge {status_cls}">{status_text}</span> &nbsp;&nbsp; '
        f'<strong>FLL-to-Phase Handoff:</strong> <code>{handoff_str}</code>',
        unsafe_allow_html=True,
    )
    st.caption(
        "Note: Lock status is a simulation estimate based on a 20-sample trailing heuristic "
        "(|phase_err| < 0.05 cycles and |freq_err| < 500 kHz), not a hardware lock detector."
    )

    has_data = session.cycle > 0
    idle_freq_ghz = (session.config.f_target_hz + session.config.initial_freq_offset_hz) / 1e9
    idle_ferr_mhz = session.config.initial_freq_offset_hz / 1e6
    cur_freq_ghz = f"{session.freq_hz[-1] / 1e9:.6f} GHz" if has_data else f"{idle_freq_ghz:.6f} GHz"
    cur_ferr_mhz = f"{session.freq_err_hz[-1] / 1e6:+.3f} MHz" if has_data else f"{idle_ferr_mhz:+.3f} MHz"
    cur_perr_cyc = f"{session.phase_err_cycles[-1]:+.5f} cyc" if has_data else "0.00000 cyc"
    cur_u = f"{session.control_word_hist[-1]} LSB" if has_data else "0 LSB"
    cur_t = f"{session.time_us[-1]:.2f} us" if has_data else "0.00 us"

    r1 = st.columns(4)
    with r1[0]:
        _render_kpi("Reference Frequency", f"{session.config.f_ref_hz / 1e6:.2f} MHz")
    with r1[1]:
        _render_kpi("Current DCO Frequency", cur_freq_ghz)
    with r1[2]:
        _render_kpi("Target Output Frequency", f"{session.config.f_target_hz / 1e9:.4f} GHz")
    with r1[3]:
        _render_kpi("Frequency Error", cur_ferr_mhz)

    r2 = st.columns(4)
    with r2[0]:
        _render_kpi("Phase Error", cur_perr_cyc)
    with r2[1]:
        _render_kpi("DCO Control Word", cur_u)
    with r2[2]:
        _render_kpi("Simulation Time", cur_t)
    with r2[3]:
        _render_kpi("Operating State", status_text)

    if not has_data:
        st.info("No simulation samples recorded yet. Use Start, Step +1, Step +50, or Run to Completion in the sidebar.")

    st.plotly_chart(_build_live_plots(session), width="stretch")

    # Selected Mode Performance Panel
    st.markdown("### Selected Mode Performance")
    mode_cfg = SSPLLConfig(pi_mode=session.active_pi_mode)
    freqs_hz = np.logspace(4, math.log10(50.0e6), 4000)
    _, _, fc_hz, pm_deg = compute_open_loop_response(mode_cfg, freqs_hz)

    lock_time_str = "Pending"
    rms_jitter_str = "Pending"
    if has_data and session.handoff_cycle is not None and session.cycle >= 300:
        sim_res = session.to_simulation_result()
        lt = compute_lock_time_us(sim_res, threshold_cycles=0.05)
        if not math.isnan(lt):
            lock_time_str = f"{lt:.2f} us"
        if session.cycle >= 3000:
            tail = int(0.75 * len(sim_res.phase_err_cycles))
            jitter_ps = (
                np.std(sim_res.phase_err_cycles[tail:]) / session.config.f_target_hz
            ) * 1e12
            rms_jitter_str = f"{jitter_ps:.3f} ps"

    p_cols = st.columns(4)
    with p_cols[0]:
        _render_kpi("Loop Bandwidth (Linearized)", f"{fc_hz / 1e6:.3f} MHz")
    with p_cols[1]:
        _render_kpi("Phase Margin (Linearized)", f"{pm_deg:.2f} deg")
    with p_cols[2]:
        _render_kpi("Measured Lock Time", lock_time_str)
    with p_cols[3]:
        _render_kpi("Steady-State RMS Jitter", rms_jitter_str)

    # Feature 2: Simulation CSV Export
    st.markdown("### Export Current Simulation History")
    if has_data:
        sim_df = _build_session_dataframe(session)
        csv_bytes = sim_df.to_csv(index=False).encode("utf-8")
        st.download_button(
            label=f"Download Simulation CSV ({session.cycle} cycles)",
            data=csv_bytes,
            file_name=f"sspll_simulation_{session.active_pi_mode.lower()}.csv",
            mime="text/csv",
        )
    else:
        st.caption("Run at least 1 simulation cycle to enable simulation CSV export.")


def _render_comparison_tab() -> None:
    """Render the Mode Comparison tab (Features 1 & 3)."""
    st.markdown("### Programmable PI Mode Comparison (NARROW vs MEDIUM vs WIDE)")
    st.caption(
        "Computed directly from HybridSSPLL (4000 cycles, seed=42), "
        "compute_open_loop_response(), and steady-state RMS jitter over 30-40 us."
    )

    comp_df, bode_curves = _compute_mode_comparison()
    st.dataframe(comp_df, width="stretch", hide_index=True)

    st.plotly_chart(_build_comparison_figure(comp_df, bode_curves), width="stretch")

    # Feature 3: Mode Comparison CSV Export
    comp_csv = comp_df.to_csv(index=False).encode("utf-8")
    st.download_button(
        label="Download Mode Comparison CSV",
        data=comp_csv,
        file_name="sspll_mode_comparison.csv",
        mime="text/csv",
    )


def _render_schematic_tab() -> None:
    """Render the Cadence-style Circuit Schematic tab."""
    st.markdown("### Hybrid SSPLL Block Schematic (Cadence-Style)")
    st.caption(
        "Architectural representation of the 7-block Hybrid SSPLL. "
        "Note: Behavioral Python models simulate the full loop; Verilog RTL (verilog/dlf.v) "
        "implements the programmable digital PI loop filter only."
    )
    root_dir = PYTHON_DIR.parent
    schematic_png = root_dir / "results" / "schematic" / "hybrid_sspll_schematic.png"
    if schematic_png.exists():
        st.image(str(schematic_png), width="stretch")
    else:
        st.warning(f"Schematic image not found at {schematic_png}. Run python/generate_schematic.py.")

    st.markdown(
        """
        - **1. Reference Clock (100 MHz):** Generates discrete-time reference phase (`Ts = 10 ns`).
        - **2. Sub-Sampling Phase Detector (SSPD):** Samples the 2.4 GHz DCO at 100 MHz (`sin(2π·wrap(24·θ_ref - φ_dco))`).
        - **3. 8-bit Signed ADC:** Quantizes phase error to `[-128, +127]` with `1 LSB` RMS Gaussian noise.
        - **4. Programmable Digital PI Loop Filter (`verilog/dlf.v`):** Multiplier-free `Q14.12` shifts for `NARROW`, `MEDIUM`, and `WIDE` with 12-bit saturation.
        - **5. Digitally Controlled Oscillator (DCO):** `2.4 GHz` target (`f_free = 2.32 GHz`), `100 kHz/LSB`, `0.001` cycle RMS phase noise.
        - **6. FLL Acquisition Assist:** Pulls `-80 MHz` offset inside `±5 MHz` (`0.59 us`), then hands off bumplessly (`I_acc ← u_fll`).
        - **7. Feedback Path (`N = 24`):** Closes the sub-sampling phase and frequency loops.
        """
    )


def _render_engineering_results_tab() -> None:
    """Render the Engineering Results & Plots tab."""
    st.markdown("### Measured Simulation Results & Engineering Plots")
    comp_df, _ = _compute_mode_comparison()
    st.dataframe(comp_df, width="stretch", hide_index=True)

    st.markdown(
        """
        **PI Mode Trade-Off Analysis:**
        - **NARROW (`Kp = 2^-5, Ki = 2^-12`):** `0.416 MHz` bandwidth, `72.66°` phase margin, `16.87 us` lock time, `2.413 ps` RMS jitter. Strongest filtering of high-frequency ADC noise (`26.07 kHz` freq RMS), but slower pull-in with brief cycle slips after handoff.
        - **MEDIUM (`Kp = 2^-3, Ki = 2^-9`):** `1.619 MHz` bandwidth, `78.43°` highest phase margin, `1.58 us` lock time, `1.152 ps` RMS jitter. Balanced default between acquisition speed, stability margin, and noise filtering.
        - **WIDE (`Kp = 2^-2, Ki = 2^-7`):** `3.266 MHz` bandwidth, `75.62°` phase margin, `0.99 us` fastest lock, `0.747 ps` lowest RMS jitter. Suppresses internal DCO phase noise fastest, while passing slightly more ADC quantization noise (`54.39 kHz` freq RMS).
        """
    )

    plots_dir = PYTHON_DIR.parent / "results" / "plots"
    plot_specs = [
        ("graph1_output_frequency.png", "Graph 1: DCO Output Frequency vs Time (2.32 → 2.40 GHz)"),
        ("graph2_phase_error.png", "Graph 2: Sub-Sampling Phase Error vs Time"),
        ("eng_03_frequency_error_vs_time.png", "Graph 3a: Frequency Error vs Time (±5 MHz Handoff)"),
        ("eng_04_control_word_vs_time.png", "Graph 3b: DCO 12-bit Control Word vs Time"),
        ("eng_05_fll_handoff_zoom.png", "Graph 3c: Zoomed FLL Acquisition & Bumpless Handoff (0–2.5 us)"),
        ("graph3_open_loop_gain.png", "Graph 4: Linearized Discrete-Time Open-Loop Bode Plot"),
        ("graph4_timing_jitter.png", "Graph 5: Steady-State Timing Jitter (30–40 us)"),
        ("graph5_comparison.png", "Graph 6: PI Mode Comparison (BW, PM, Lock Time, Jitter)"),
    ]

    for idx in range(0, len(plot_specs), 2):
        cols = st.columns(2)
        for col, (fname, caption) in zip(cols, plot_specs[idx : idx + 2]):
            fpath = plots_dir / fname
            with col:
                if fpath.exists():
                    st.image(str(fpath), caption=caption, width="stretch")
                else:
                    st.warning(f"Missing plot: {fpath}")


def main() -> None:
    _init_session_state()
    session: LiveSSPLLSession = st.session_state.sspll_session

    # --- Sidebar Controls ---
    with st.sidebar:
        st.markdown("### Simulation Controls")
        mode_choice = st.selectbox(
            "PI Loop Filter Mode",
            options=["NARROW", "MEDIUM", "WIDE"],
            index=["NARROW", "MEDIUM", "WIDE"].index(st.session_state.selected_mode),
            help="Switches Kp and Ki live without resetting the integrator.",
        )
        if mode_choice != st.session_state.selected_mode:
            try:
                session.set_pi_mode(mode_choice)
                st.session_state.selected_mode = mode_choice
            except ValueError as exc:
                st.error(f"Invalid PI mode: {exc}")

        gains = PI_MODES[session.active_pi_mode]
        st.caption(f"Kp = {gains.kp:.6g} | Ki = {gains.ki:.6g}")

        st.divider()
        col_a, col_b = st.columns(2)
        with col_a:
            if st.button("Start", width="stretch", disabled=session.is_finished):
                st.session_state.is_running = True
        with col_b:
            if st.button("Pause", width="stretch", disabled=not st.session_state.is_running):
                st.session_state.is_running = False

        col_c, col_d = st.columns(2)
        with col_c:
            if st.button("Step +1", width="stretch", disabled=session.is_finished):
                st.session_state.is_running = False
                session.step_one()
        with col_d:
            if st.button("Step +50", width="stretch", disabled=session.is_finished):
                st.session_state.is_running = False
                session.step_many(50)

        if st.button("Run to Completion", width="stretch", disabled=session.is_finished):
            st.session_state.is_running = False
            session.step_many(session.remaining_cycles)

        if st.button("Reset Simulation", width="stretch"):
            st.session_state.is_running = False
            session.reset()
            session.set_pi_mode(st.session_state.selected_mode)

        st.divider()
        with st.expander("Simulation Configuration", expanded=False):
            init_offset_mhz = st.number_input(
                "Initial Freq Offset (MHz)",
                min_value=-200.0,
                max_value=200.0,
                value=float(st.session_state.sspll_config.initial_freq_offset_hz / 1e6),
                step=5.0,
                format="%.1f",
            )
            adc_noise_rms = st.number_input(
                "ADC Noise (LSB RMS)",
                min_value=0.0,
                max_value=20.0,
                value=float(st.session_state.sspll_config.adc_noise_lsb_rms),
                step=0.1,
                format="%.2f",
            )
            dco_noise_rms = st.number_input(
                "DCO Phase Noise (cycles RMS)",
                min_value=0.0,
                max_value=0.05,
                value=float(st.session_state.sspll_config.dco_phase_noise_cycles_rms),
                step=0.0005,
                format="%.4f",
            )
            num_cycles = st.number_input(
                "Number of Reference Cycles",
                min_value=100,
                max_value=20000,
                value=int(st.session_state.sspll_config.num_ref_cycles),
                step=500,
            )
            seed = st.number_input(
                "Random Seed",
                min_value=0,
                max_value=999999,
                value=int(st.session_state.sspll_config.random_seed),
                step=1,
            )
            if st.button("Apply Configuration", width="stretch"):
                try:
                    new_cfg = SSPLLConfig(
                        pi_mode=st.session_state.selected_mode,
                        initial_freq_offset_hz=float(init_offset_mhz) * 1e6,
                        adc_noise_lsb_rms=float(adc_noise_rms),
                        dco_phase_noise_cycles_rms=float(dco_noise_rms),
                        num_ref_cycles=int(num_cycles),
                        random_seed=int(seed),
                    )
                    st.session_state.is_running = False
                    st.session_state.sspll_config = new_cfg
                    st.session_state.sspll_session = LiveSSPLLSession(new_cfg)
                    st.rerun()
                except ValueError as exc:
                    st.error(f"Invalid configuration: {exc}")

        st.divider()
        st.progress(
            min(1.0, session.cycle / session.config.num_ref_cycles),
            text=f"Cycle {session.cycle} / {session.config.num_ref_cycles}",
        )

    # Advance simulation in batches when running
    if st.session_state.is_running and not session.is_finished:
        session.step_many(50)
        if session.is_finished:
            st.session_state.is_running = False

    st.markdown("## Programmable Digital Loop Filter — Hybrid SSPLL Simulator")
    tab_live, tab_comp, tab_schem, tab_results = st.tabs(
        ["Live Simulation", "Mode Comparison", "Circuit Schematic", "Engineering Results"]
    )

    with tab_live:
        _render_live_tab(session)

    with tab_comp:
        _render_comparison_tab()

    with tab_schem:
        _render_schematic_tab()

    with tab_results:
        _render_engineering_results_tab()

    # Trigger next batch tick when running
    if st.session_state.is_running and not session.is_finished:
        time.sleep(0.03)
        st.rerun()


if __name__ == "__main__":
    main()
