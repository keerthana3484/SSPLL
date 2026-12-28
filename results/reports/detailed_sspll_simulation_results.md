# Detailed Hybrid SSPLL Simulation Results

**Project:** Programmable Digital Loop Filter for Hybrid SSPLL  
**Model Scope:** Complete 7-block Python behavioral discrete-time simulation (`python/sspll_model.py`); Verilog RTL (`verilog/dlf.v`) implements the programmable digital PI loop filter only.

---

## 1. Simulation Configuration & Parameters

| Parameter | Value |
|---|---|
| Reference Frequency ($f_{\text{ref}}$) | `100 MHz` ($T_s = 10\text{ ns}$) |
| Target Output Frequency ($f_{\text{target}}$) | `2.4 GHz` ($N = 24$) |
| Initial Frequency Offset | `-80 MHz` ($f_{\text{free}} = 2.32\text{ GHz}$ at `u = 0`) |
| Detector ADC | `8-bit` signed (`[-128, +127]`), `1 LSB` RMS Gaussian noise |
| DCO Control Word & Gain | `12-bit` signed (`[-2048, +2047]`), `100 kHz/LSB` |
| DCO Phase Noise | `0.001` cycle RMS per sample |
| FLL Handoff Threshold | `|f_err| < 5 MHz` for `5` consecutive `4`-cycle windows |
| Simulation Duration & Seed | `4,000` reference cycles (`40.0 us`), `random_seed = 42` |
| Steady-State Measurement Window | `30.0 us` to `40.0 us` (`1,000` samples, cycles `3000..3999`) |

---

## 2. Programmable PI Controller Configurations

| Mode | $K_p$ | $K_i$ | Verilog Shifts (`kp_sh`, `ki_sh`) |
|---|---|---|---|
| **NARROW** | $2^{-5}$ (`0.03125`) | $2^{-12}$ (`0.000244140625`) | `5`, `12` |
| **MEDIUM** | $2^{-3}$ (`0.125`) | $2^{-9}$ (`0.001953125`) | `3`, `9` |
| **WIDE** | $2^{-2}$ (`0.25`) | $2^{-7}$ (`0.0078125`) | `2`, `7` |

---

## 3. Measured Closed-Loop & Linearized Results

| Metric | NARROW | MEDIUM | WIDE |
|---|---|---|---|
| **FLL Handoff Time** | `0.59 us` (cycle `59`) | `0.59 us` (cycle `59`) | `0.59 us` (cycle `59`) |
| **Phase Lock Time** ($\|\Delta\phi\| < 0.05$ cyc) | `16.87 us` | `1.58 us` | `0.99 us` |
| **Steady-State Mean Freq Error** | `-0.60 kHz` | `-0.70 kHz` | `-1.20 kHz` |
| **Steady-State Freq Error RMS** | `26.07 kHz` | `38.33 kHz` | `54.39 kHz` |
| **Steady-State Phase Error Mean** | `+3.819 mcyc` | `+0.144 mcyc` | `+0.042 mcyc` |
| **Steady-State Phase Error RMS** | `5.791 mcyc` | `2.764 mcyc` | `1.792 mcyc` |
| **Steady-State RMS Timing Jitter** | `2.413 ps` | `1.152 ps` | `0.747 ps` |
| **Linearized Loop Bandwidth ($f_c$)** | `0.416 MHz` | `1.619 MHz` | `3.266 MHz` |
| **Linearized Phase Margin** | `72.66°` | `78.43°` | `75.62°` |
| **Final DCO Control Word** | `800 LSB` | `799 LSB` | `799 LSB` |

---

## 4. Interpretation of Generated Graphs

1. **DCO Output Frequency (`graph1_output_frequency.png`) & Control Word (`eng_04_control_word_vs_time.png`):** All three modes start at `2.32 GHz` (`u = 0`, `-80 MHz` offset) and converge cleanly to `2.40 GHz` (`u ≈ +800` LSB).
2. **FLL Acquisition & Handoff (`eng_05_fll_handoff_zoom.png`):** The FLL pulls the `-80 MHz` offset inside the `±5 MHz` band and hands control to the PI filter at `0.59 us` (cycle `59`) with bumpless integrator pre-loading (`I_acc ← u_fll`), avoiding any sudden frequency jump.
3. **Sub-Sampling Phase Error (`graph2_phase_error.png`):** `WIDE` (`0.99 us`) and `MEDIUM` (`1.58 us`) pull in immediately after handoff, whereas `NARROW` (`16.87 us`) undergoes several cycle slips before locking due to its lower `0.416 MHz` bandwidth.
4. **Open-Loop Bode (`graph3_open_loop_gain.png`) & Timing Jitter (`graph4_timing_jitter.png`):** Confirms stable phase margins (`72.66°`–`78.43°`) and the classic bandwidth-vs-noise trade-off.

---

## 5. Limitations & Conclusion

- **Limitations:** Discrete-time behavioral modeling (`100 MHz`) does not capture transistor-level parasitics or continuous-time VCO/DCO nonlinearities; RTL synthesis and physical hardware measurements were not performed.
- **Conclusion:** The Hybrid SSPLL architecture reliably acquires from `-80 MHz` via FLL assistance and locks phase cleanly across all three programmable PI modes, with `dlf.v` matching the Python `Q14.12` reference bit-for-bit over `6,754` cycles.
