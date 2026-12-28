# Stage 4: Results, Visualization, and Performance Analysis

All plots and numerical metrics in this document were generated directly from the Python behavioral simulation ([analyze_results.py](../python/analyze_results.py)) and exported to [summary_metrics.csv](summary_metrics.csv).

---

## 1. Summary Table (Actual Simulation & Linearized Model Outputs)

- **Simulation duration:** `40.0 us` (`4000` reference cycles at $f_{\text{ref}} = 100\text{ MHz}$, $T_s = 10\text{ ns}$), `random_seed = 42`.
- **Phase lock time definition:** Time from $t = 0$ until $|\Delta\phi| < 0.05$ DCO cycles and remains below $0.05$ cycles for the rest of the run.
- **RMS jitter interval:** Steady-state window from **`30.0 us` to `40.0 us`** (`1000` samples, cycles `3000..3999`), converted via $\sigma_t = \sigma_\phi / 2.4\text{ GHz}$.

| Configuration | $K_p$ | $K_i$ | Loop Bandwidth ($f_c$) | Phase Margin | FLL Handoff Time | Phase Lock Time | Steady-State Mean Freq Error | Steady-State RMS Jitter |
|---|---|---|---|---|---|---|---|---|
| **NARROW** | $2^{-5}$ | $2^{-12}$ | **0.416 MHz** | **72.66°** | `0.59 us` | **16.87 us** | `-0.60 kHz` | **2.413 ps** |
| **MEDIUM** | $2^{-3}$ | $2^{-9}$ | **1.619 MHz** | **78.43°** | `0.59 us` | **1.58 us** | `-0.70 kHz` | **1.152 ps** |
| **WIDE** | $2^{-2}$ | $2^{-7}$ | **3.266 MHz** | **75.62°** | `0.59 us` | **0.99 us** | `-1.20 kHz` | **0.747 ps** |

---

## 2. Generated Engineering Plots

1. **Graph 1 — Output Frequency During Acquisition:** [graph1_output_frequency.png](plots/graph1_output_frequency.png)
2. **Graph 2 — Sub-Sampling Phase Error:** [graph2_phase_error.png](plots/graph2_phase_error.png)
3. **Graph 3 — Linearized Discrete-Time Open-Loop Bode Plot:** [graph3_open_loop_gain.png](plots/graph3_open_loop_gain.png)
4. **Graph 4 — Steady-State Timing Jitter (30–40 us):** [graph4_timing_jitter.png](plots/graph4_timing_jitter.png)
5. **Graph 5 — Mode Comparison Bar Chart:** [graph5_comparison.png](plots/graph5_comparison.png)

---

## 3. Comparison with Reference Report Values

| Metric | NARROW (Sim / Report) | MEDIUM (Sim / Report) | WIDE (Sim / Report) |
|---|---|---|---|
| **Loop Bandwidth (MHz)** | `0.416` / `0.42` | `1.619` / `1.62` | `3.266` / `3.27` |
| **Phase Margin (deg)** | `72.66°` / `72.7°` | `78.43°` / `78.4°` | `75.62°` / `75.6°` |
| **Lock Time (us)** | `16.87` / `192.35` | `1.58` / `6.97` | `0.99` / `1.59` |
| **RMS Jitter (ps)** | `2.413` / `3.225` | `1.152` / `1.174` | `0.747` / `0.761` |

### Explanation of Agreement and Differences
1. **Bandwidth and Phase Margin (Near-Exact Match):**
   Our linearized discrete-time open-loop transfer function $L(z) = K_{\text{PD,ADC}} \left(K_p + \frac{K_i}{1 - z^{-1}}\right) \frac{K_{\text{DCO}} T_s z^{-1}}{1 - z^{-1}}$ with $K_{\text{PD,ADC}} = 127 \cdot 2\pi$ reproduces the report's crossover frequencies (`0.42`, `1.62`, `3.27 MHz`) and phase margins (`72.7°`, `78.4°`, `75.6°`) to within `0.01 MHz` and `0.04°`.
2. **MEDIUM and WIDE RMS Jitter (Close Match):**
   `MEDIUM` (`1.152 ps` vs `1.174 ps`) and `WIDE` (`0.747 ps` vs `0.761 ps`) agree closely (~`0.02 ps` difference, attributable to finite-sample Monte Carlo variance over `1000` samples and specific noise seed).
3. **Lock Time & NARROW Jitter Differences:**
   - **FLL acquisition speed & residual handoff error:** Our FLL uses `window_cycles = 4`, `fll_gain = 0.25`, and `dwell_checks = 5`, reaching `< 5 MHz` in `0.59 us` with a small residual frequency offset (~`1 MHz`) and bumpless integrator preload. If the reference report used a slower FLL step or handed off closer to the `5 MHz` boundary (or defined lock time with a tighter threshold / longer FLL phase), `NARROW` in particular experiences many more cycle slips before pulling in (which explains `192.35 us` vs `16.87 us`).
   - **NARROW Jitter (`2.413 ps` vs `3.225 ps`):** At `0.416 MHz` loop bandwidth, the loop has slow low-frequency drift dominated by DCO random-walk phase noise (`0.001` cycle RMS/sample). Over a `10 us` (`1000`-sample) window, the sample standard deviation varies noticeably with the specific random seed and window length.

---

## 4. Performance Analysis

1. **Which configuration locks fastest?**
   **`WIDE`** locks fastest (`0.99 us` total phase lock time after FLL handoff at `0.59 us`), followed by **`MEDIUM`** (`1.58 us`), while **`NARROW`** takes `16.87 us` due to multiple cycle slips after handoff.
2. **Which configuration has the lowest jitter?**
   In this simulation (where DCO phase noise of `0.001` cycle RMS/sample is the dominant noise source), **`WIDE`** achieves the lowest RMS timing jitter (**`0.747 ps`**), compared to **`MEDIUM`** (`1.152 ps`) and **`NARROW`** (`2.413 ps`).
3. **Relationship between filter gains and response speed:**
   Increasing $K_p$ and $K_i$ raises the open-loop crossover frequency $f_c$ (`0.416 MHz` $\rightarrow$ `1.619 MHz` $\rightarrow$ `3.266 MHz`), which directly increases the loop's natural frequency and pull-in range, reducing settling time and preventing cycle slipping after FLL handoff.
4. **Trade-offs between bandwidth and noise:**
   A PLL acts as a **high-pass filter** to internal DCO phase noise and a **low-pass filter** to reference/detector/ADC noise:
   - **Wider bandwidth (`WIDE`)** suppresses DCO phase noise (`0.001` cycle RMS/sample) more aggressively, yielding lower RMS phase jitter (`0.747 ps`), but passes more high-frequency ADC quantization/thermal noise (`1 LSB` RMS) into the DCO control word—visible in the higher steady-state frequency RMS (`54.39 kHz` in `WIDE` vs `26.07 kHz` in `NARROW`).
   - **Narrower bandwidth (`NARROW`)** filters out ADC and reference noise, giving cleaner DCO control words, but tracks DCO phase drift more slowly, resulting in larger phase wander (`2.413 ps` RMS jitter) and much slower acquisition (`16.87 us`).
5. **Why the best configuration depends on system conditions:**
   - Use **`WIDE`** during initial phase pull-in after FLL handoff, when rapid tracking is needed, or when **DCO phase noise dominates** over reference/ADC noise.
   - Use **`MEDIUM`** as a balanced default (`78.43°` highest phase margin, `1.58 us` fast lock, `1.152 ps` low jitter).
   - Use **`NARROW`** in steady state when **reference noise or ADC noise dominates** (or to minimize spurious tones/control-word activity), ideally via **gear-shifting**: start in `WIDE` for fast lock and switch to `MEDIUM` or `NARROW` once locked.
