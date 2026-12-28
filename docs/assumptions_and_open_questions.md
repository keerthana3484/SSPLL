# Assumptions and Unresolved Design Details

Before writing the Python behavioral simulator or Verilog RTL, the following ambiguities and missing circuit/system details need to be clarified or explicitly agreed upon. No missing parameters have been invented.

---

## 1. Unresolved Design Details (Require Your Input)

### 1.1 Sub-Sampling Phase Detector (SSPD) Characteristics
- **Transfer characteristic & linear range:** Is the SSPD modeled as an ideal linear phase detector over $[-\pi, +\pi)$ rad, a sinusoidal detector ($\sin(\Delta\phi)$), or a narrow-window pulse/sample-and-hold detector?
- **Detector gain ($K_{\text{SSPD}}$) / ADC full-scale mapping:** What phase error corresponds to full-scale on the 8-bit ADC (e.g., does $\pm \pi$ rad of reference/DCO phase map to $\pm 127$ LSB, or a smaller phase range)?

### 1.2 8-bit ADC Format
- **Number representation:** Is the 8-bit ADC output **signed two's complement** (`-128` to `+127`, zero phase error = `0`) or **unsigned offset binary** (`0` to `255`, zero phase error = `128`)?

### 1.3 DCO Center Frequency & Initial Offset Meaning
- A 12-bit signed control word (`-2048` to `+2047`) at `100 kHz/LSB` provides a tuning range of approximately `-204.8 MHz` to `+204.7 MHz`.
- **Clarification needed:** When the 12-bit signed DCO control word is `0`, is the DCO center frequency `2.4 GHz` (with the `-80 MHz` initial offset caused by an initial control word of `-800` or an initial frequency perturbation), **or** is the DCO free-running frequency `2.32 GHz` (`2.4 GHz - 80 MHz`), requiring a steady-state control word of `+800` to lock at `2.4 GHz`?

### 1.4 FLL Assistance Mechanism & Handoff Criteria
- **Frequency error measurement:** How should the FLL measure frequency error? (e.g., an ideal/behavioral frequency counter counting DCO cycles over a reference window, or a digital counter-based frequency detector?)
- **FLL control law & update rate:** What gain/step size does the FLL use to steer the DCO control word during coarse acquisition?
- **"Remains below 5 MHz" condition:** Should handoff from FLL to SSPLL occur immediately on the first sample where $|f_{\text{err}}| < 5\text{ MHz}$, or only after $|f_{\text{err}}| < 5\text{ MHz}$ for $M$ consecutive measurement cycles (hysteresis/dwell check)?
- **Bumpless handoff:** When the phase loop takes over from the FLL, should the PI filter's integrator be initialized (pre-loaded) with the FLL's final DCO control word so the frequency does not jump back?

### 1.5 Digital PI Filter Fixed-Point Bit Widths (for Verilog RTL)
- What internal bit-width should the **integral accumulator** use to avoid premature overflow or dead-zone quantization when $K_i = 2^{-12}$?
- Should the PI filter output use **saturating arithmetic** (clamping to `[-2048, +2047]`) and **anti-windup** on the integrator?

### 1.6 Simulation & Mode-Switching Scope
- Should the project evaluate `NARROW`, `MEDIUM`, and `WIDE` modes individually in separate runs, or also demonstrate **gear-shifting** (e.g., starting in `WIDE` for fast lock and switching to `NARROW` for low phase noise)?

---

## 2. Baseline Working Assumptions (Pending Confirmation)

Unless you specify otherwise, the standard digital-PLL modeling conventions would be:
1. **Discrete-time update rate:** Digital loop filter and ADC operate at $f_s = f_{\text{ref}} = 100\text{ MHz}$ ($T_s = 10\text{ ns}$).
2. **Verilog RTL scope:** Synthesizable Verilog will implement the **digital core** (Programmable Digital PI Loop Filter + FLL control/handoff logic), while analog/RF blocks (SSPD, ADC, DCO) will be modeled only in Python and in non-synthesizable Verilog testbenches.
3. **Power-of-two gains:** $K_p$ and $K_i$ are implemented as exact arithmetic right-shifts in fixed-point RTL.
