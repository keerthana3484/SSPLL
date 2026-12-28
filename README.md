# Programmable Digital Loop Filter for Hybrid SSPLL

## 1. Project Introduction
This engineering project models, simulates, analyzes, and implements a **Programmable Digital Loop Filter (DLF)** for a **2.4 GHz Hybrid Sub-Sampling Phase-Locked Loop (SSPLL)** with **Frequency-Locked Loop (FLL)** assistance, combining a discrete-time **Python behavioral simulator** with a synthesizable **Verilog HDL** digital loop filter.

---

## 2. Problem Statement
Sub-sampling PLLs achieve low in-band phase noise by sampling the high-frequency oscillator directly with the reference clock, avoiding noisy high-frequency dividers. However, a sub-sampling phase detector has a narrow periodic capture range ($[-\pi, +\pi)$ rad of the DCO) and cannot pull in a large initial frequency offset (`-80 MHz`) on its own. Furthermore, a fixed loop bandwidth forces a trade-off between fast phase acquisition and low steady-state noise.

---

## 3. Objectives
- Model a complete 7-block Hybrid SSPLL (`100 MHz` reference $\rightarrow$ `2.4 GHz` DCO, $N = 24$) in Python.
- Implement FLL-assisted coarse frequency acquisition from `-80 MHz` until frequency error remains below `5 MHz`, followed by bumpless handoff to the sub-sampling phase loop.
- Support three programmable digital PI configurations (`NARROW`, `MEDIUM`, `WIDE`) using power-of-two shift gains.
- Analyze loop bandwidth, phase margin, lock time, and RMS timing jitter across all three modes.
- Implement the programmable digital PI loop filter in synthesizable Verilog HDL (`dlf.v`) with matching `Q14.12` fixed-point arithmetic and self-checking testbenches.

---

## 4. System Architecture
```text
                  +-------------------+
100 MHz Ref ----->| Sub-Sampling      |     +-------+     +--------------------+
                  | Phase Detector    |---->| 8-bit |---->| Programmable PI    |
              +-->| (SSPD)            |     |  ADC  |     | Digital Loop Filter|--+
              |   +-------------------+     +-------+     +--------------------+  |
              |                                                                   v
              |   +-------------------+     +-------+     +--------------------+  |
              +---| Feedback Path     |<----|  DCO  |<----| Handoff / Mux      |<-+
              |   | (N = 24)          |     |2.4 GHz|     | (FLL -> SSPLL)     |  ^
              |   +-------------------+     +-------+     +--------------------+  |
              |                                                                   |
              +-->[ FLL Assistant (active until |f_err| < 5 MHz) ]----------------+
```

---

## 5. Working Principle
1. **Coarse Acquisition (FLL Mode):** Starting at `-80 MHz` offset (`2.32 GHz`), the FLL measures frequency error over `4`-cycle reference windows and steers the 12-bit signed DCO control word toward `+800` LSB (`2.4 GHz`).
2. **Bumpless Handoff:** Once $|f_{\text{err}}| < 5\text{ MHz}$ for `5` consecutive checks (`0.59 us`), the FLL pre-loads the PI integrator with its final control word and hands control to the sub-sampling phase loop.
3. **Fine Phase Lock (SSPLL Mode):** The SSPD samples the DCO phase at `100 MHz`, the 8-bit ADC digitizes the error with `1 LSB` RMS noise, and the programmable PI filter locks and tracks the DCO phase.

---

## 6. Technologies Used
- **Python 3.13.9**, **NumPy 2.3.5**, **Matplotlib 3.10.6**, **pytest 8.4.2** (behavioral simulation, Bode analysis, plotting, automated testing).
- **Verilog-2001 / SystemVerilog (`dlf.v`, `dlf_tb.v`, `dlf_equiv_tb.v`)** (RTL design and self-checking testbenches).
- **Icarus Verilog (`iverilog` / `vvp`) & GTKWave** (installed in **Ubuntu WSL** for RTL compilation, simulation, and VCD waveform inspection).

---

## 7. Mathematical Equations
- **Phase Error (cycles):** $\Delta\phi[n] = \text{wrap}_{[-0.5, 0.5)}(24 \cdot \theta_{\text{ref}}[n] - \phi_{\text{DCO}}[n])$
- **SSPD + 8-bit ADC:** $v[n] = \text{clip}\big(\text{round}(127 \sin(2\pi \Delta\phi[n]) + \mathcal{N}(0, 1)), -128, +127\big)$
- **Digital PI Filter:**
  $$I[n] = I[n-1] + K_i \cdot v[n], \qquad u[n] = K_p \cdot v[n] + I[n]$$
  - `NARROW`: $K_p = 2^{-5}, K_i = 2^{-12}$
  - `MEDIUM`: $K_p = 2^{-3}, K_i = 2^{-9}$
  - `WIDE`: $K_p = 2^{-2}, K_i = 2^{-7}$
- **DCO:** $f_{\text{inst}}[n] = 2.32\text{ GHz} + u[n] \cdot 100\text{ kHz}$, $\phi_{\text{DCO}}[n] = \phi_{\text{DCO}}[n-1] + f_{\text{inst}}[n] T_s + \mathcal{N}(0, 0.001)$
- **Linearized Open-Loop Transfer Function:**
  $$L(z) = (127 \cdot 2\pi)\left(K_p + \frac{K_i}{1 - z^{-1}}\right)\frac{K_{\text{DCO}} T_s z^{-1}}{1 - z^{-1}}$$

---

## 8. Python Implementation
- `python/config.py` — Centralized, validated configuration (`SSPLLConfig`, `PI_MODES`).
- `python/reference_clock.py` — `100 MHz` reference phase generator.
- `python/phase_detector.py` — Sub-sampling phase detector with wrapping and negative-feedback sign.
- `python/adc.py` — Signed 8-bit ADC with `1 LSB` RMS Gaussian noise and clipping.
- `python/loop_filter.py` — Programmable PI filter with `12`-bit fractional integrator precision and `12`-bit saturation.
- `python/dco.py` — `2.4 GHz` DCO (`2.32 GHz` free-running, `100 kHz/LSB`, `0.001` cycle RMS noise).
- `python/fll.py` — FLL coarse acquisition and `5 MHz` handoff controller.
- `python/sspll_model.py`, `python/main.py`, `python/analyze_results.py`, `python/compare_python_verilog.py`.
- `python/live_session.py` — Incremental `LiveSSPLLSession` wrapper (`step_one`, `step_many`, `set_pi_mode`, `reset`) preserving exact parity with `HybridSSPLL.run()`.
- `python/dashboard_app.py` — Interactive **Streamlit + Plotly** engineering dashboard featuring:
  - **Live Simulation Tab:** Real-time KPIs, lock-status heuristic (`FLL ACQUIRING`, `PHASE PULL-IN`, `LOCKED`), 4 synchronized Plotly charts, and **Simulation CSV Export** (`Cycle`, `Time (us)`, `DCO Frequency (Hz)`, `Frequency Error (Hz)`, `Phase Error (cycles)`, `ADC Output (LSB)`, `Control Word (LSB)`, `Integrator State (LSB)`, `Operating State`).
  - **Simulation Configuration (Sidebar):** Interactive controls for `Initial Freq Offset (MHz)`, `ADC Noise (LSB RMS)`, `DCO Phase Noise (cycles RMS)`, `Number of Reference Cycles`, and `Random Seed` with an **Apply Configuration** button.
  - **Mode Comparison Tab:** Automated comparison of `NARROW`, `MEDIUM`, and `WIDE` (Loop Bandwidth, Phase Margin, Lock Time, Steady-State RMS Jitter), interactive 2×2 Plotly bar charts, and **Mode Comparison CSV Export**.

---

## 9. Verilog Implementation
- `verilog/dlf.v` — Synthesizable `dlf` module using **26-bit signed `Q14.12`** fixed-point arithmetic (`1` sign + `13` integer + `12` fractional bits), arithmetic right shifts (`>>> kp_sh`, `>>> ki_sh`), anti-windup integrator clamping, round-half-up, and `12`-bit signed output saturation (`[-2048, +2047]`).
- `verilog/dlf_tb.v` — Self-checking testbench (Reset, Enable, Proportional, Integral, All 3 Modes, Saturation, Edge Cases).
- `verilog/dlf_equiv_tb.v` — File-driven equivalence testbench reading `results/equiv_stimulus.txt`.

---

## 10. Simulation Results
From `python python/analyze_results.py` (`40 us` run, `30–40 us` steady-state RMS jitter window):

| Mode | Loop Bandwidth | Phase Margin | Lock Time | RMS Jitter | Steady-State Mean Freq Error |
|---|---|---|---|---|---|
| **NARROW** | `0.416 MHz` | `72.66°` | `16.87 us` | `2.413 ps` | `-0.60 kHz` |
| **MEDIUM** | `1.619 MHz` | `78.43°` | `1.58 us` | `1.152 ps` | `-0.70 kHz` |
| **WIDE** | `3.266 MHz` | `75.62°` | `0.99 us` | `0.747 ps` | `-1.20 kHz` |

---

## 11. Graphs and Explanations
Saved in `results/plots/`:
- `graph1_output_frequency.png` — DCO frequency acquisition from `2.32 GHz` to `2.40 GHz`.
- `graph2_phase_error.png` — Phase error showing FLL handoff, `NARROW` cycle slips, and steady-state lock.
- `graph3_open_loop_gain.png` — Discrete-time Bode magnitude/phase plot with crossover frequency and phase margin.
- `graph4_timing_jitter.png` — Steady-state timing error in picoseconds (`30–40 us`).
- `graph5_comparison.png` — Side-by-side comparison of bandwidth, phase margin, lock time, and RMS jitter.

Detailed engineering analysis, Cadence-style schematic, and reports:
- [Cadence-Style Hybrid SSPLL Schematic (SVG)](results/schematic/hybrid_sspll_schematic.svg) & [PNG](results/schematic/hybrid_sspll_schematic.png)
- [Detailed Simulation Results Report](results/reports/detailed_sspll_simulation_results.md)
- [PI Mode Comparison Analysis](results/reports/mode_comparison_analysis.md)
- [Stage 4 Results Analysis](results/results_analysis.md)

---

## 12. Testing and Verification
- **Python `pytest` suite (`tests/`):** **30 passed, 0 failed** (`pytest -v`), covering all 7 behavioral blocks, closed-loop lock across `NARROW`, `MEDIUM`, and `WIDE`, edge cases, `LiveSSPLLSession` batch-vs-incremental equivalence, and `dashboard_app.py` (default baseline, custom configuration, reset, Mode Comparison, CSV exports).
- **Verilog standalone RTL testbench (`verilog/dlf_tb.v` in Ubuntu WSL):** **22 passed, 0 failed** (`iverilog -g2012 -Wall` + `vvp`), verifying reset, enable hold, proportional/integral paths, all 3 modes, and `+2047`/`-2048` saturation. See [verilog/rtl_test_report.md](verilog/rtl_test_report.md).
- **Python–Verilog equivalence (`python/compare_python_verilog.py` in Ubuntu WSL):** **6,754 / 6,754 exact matches, 0 mismatches** between `verilog/dlf.v` and the Python `Q14.12` fixed-point reference (`6,733 / 6,754` vs `ProgrammablePILoopFilter`, with `21` 1-LSB `.5`-tie rounding differences). Generates VCD waveform [results/waveforms/dlf_equiv_tb.vcd](results/waveforms/dlf_equiv_tb.vcd) for GTKWave. See [results/equivalence_test_report.md](results/equivalence_test_report.md).

---

## 13. Limitations
- **Behavioral vs. RTL boundary:** The full 7-block Hybrid SSPLL (Reference, SSPD, 8-bit ADC, DCO, FLL, Feedback) is modeled **behaviorally in Python** in discrete time at `100 MHz`. Only the **programmable digital PI loop filter (`dlf.v`)** is implemented in Verilog RTL.
- **No FPGA, synthesis, or physical hardware validation:** No FPGA implementation, RTL synthesis (area/timing in Yosys/Vivado/Quartus), or physical hardware testing has been performed.

---

## 14. Future Improvements
- Add automatic **gear-switching** (start in `WIDE` for fast lock, switch to `NARROW` or `MEDIUM` in steady state).
- Implement the FLL handoff controller in synthesizable Verilog RTL alongside `dlf.v`.
- Run open-source synthesis (e.g., Yosys) to verify LUT/FF area and timing closure.

---

## 15. Instructions to Execute the Project
```powershell
# 1. Install all Python dependencies (simulation, tests, and dashboard)
pip install -r requirements.txt

# 2. Run all automated Python unit, closed-loop, and dashboard tests (30 tests)
pytest -v

# 3. Run behavioral simulation and generate Stage 4 plots + CSV
python python/main.py
python python/analyze_results.py

# 4. Launch the interactive Streamlit + Plotly dashboard
streamlit run python/dashboard_app.py
```

In **Ubuntu WSL** (with `iverilog` and `gtkwave` installed):
```bash
cd /mnt/c/Users/ASUS/OneDrive/Desktop/SSPLL_Project

# 5. Run Python-Verilog equivalence (6,754 cycles + VCD waveform)
python3 python/compare_python_verilog.py

# 6. Run standalone Verilog RTL testbench (22 checks) and generate dlf_tb.vcd
cd verilog
iverilog -g2012 -Wall -o dlf_sim dlf.v dlf_tb.v
vvp dlf_sim

# 7. Inspect VCD waveforms in GTKWave
gtkwave ../results/waveforms/dlf_equiv_tb.vcd
```
