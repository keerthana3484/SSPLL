# Project Specification: Programmable Digital Loop Filter for Hybrid SSPLL

## 1. Purpose & Scope

This document records the exact design parameters for the **Programmable Digital Loop Filter for Hybrid SSPLL** project.

> **Important Distinction — Behavioral Simulation vs. Hardware Implementation:**
> - **Python (`python/`)** models the entire closed-loop Hybrid SSPLL **behaviorally** in discrete time using floating-point and/or quantized arithmetic to study acquisition, loop dynamics, noise, and mode switching.
> - **Verilog HDL (`verilog/rtl/`)** implements the **digital** subsystem (such as the programmable PI loop filter and FLL control logic) at Register-Transfer Level (RTL). Analog/RF blocks (reference oscillator, SSPD, ADC, DCO) are **not** synthesized into physical hardware; in RTL verification they are represented only by behavioral testbench models.
> - Passing Python or Verilog simulations verifies mathematical and logical behavior under model assumptions—it does **not** constitute physical silicon or hardware testing.

---

## 2. System Parameters

| Parameter | Specified Value | Notes |
|---|---|---|
| Reference frequency ($f_{\text{ref}}$) | `100 MHz` | Reference clock input |
| Target output frequency ($f_{\text{out}}$) | `2.4 GHz` | Locked DCO output frequency |
| Multiplication factor ($N$) | `24` | $24 \times 100\text{ MHz} = 2.4\text{ GHz}$ |
| Initial frequency offset | `-80 MHz` | Starting frequency error prior to acquisition |
| Detector ADC resolution | `8-bit` | Digitizes SSPD output |
| ADC noise | `1 LSB RMS` | Additive quantization/thermal noise model |
| DCO control word | `12-bit signed` | Range: `-2048` to `+2047` (two's complement) |
| DCO gain ($K_{\text{DCO}}$) | `100 kHz per LSB` | Frequency tuning step per LSB |
| DCO phase noise | `0.001 cycle RMS per sample` | Discrete-time phase noise per update sample |

---

## 3. Programmable PI Filter Configurations

The digital Proportional-Integral (PI) loop filter supports three programmable bandwidth modes:

| Mode | Proportional Gain ($K_p$) | Integral Gain ($K_i$) |
|---|---|---|
| **NARROW** | $2^{-5}$ (`1/32`) | $2^{-12}$ (`1/4096`) |
| **MEDIUM** | $2^{-3}$ (`1/8`) | $2^{-9}$ (`1/512`) |
| **WIDE** | $2^{-2}$ (`1/4`) | $2^{-7}$ (`1/128`) |

*(Power-of-two gains allow multiplier-free bit-shift implementation in digital hardware.)*

---

## 4. Required Architecture Blocks

1. **Reference Clock**: `100 MHz` timing reference.
2. **Sub-Sampling Phase Detector (SSPD)**: Samples the high-frequency DCO output using the reference clock to detect phase error without requiring a full-rate divider in the phase-detection path.
3. **8-bit ADC**: Converts the analog phase-error voltage from the SSPD into an 8-bit digital word, including `1 LSB RMS` noise.
4. **Programmable Digital PI Loop Filter**: Computes the control effort from the digitized error using selectable `(Kp, Ki)` coefficients (`NARROW`, `MEDIUM`, `WIDE`).
5. **Digitally Controlled Oscillator (DCO)**: Generates the ~`2.4 GHz` output controlled by a `12-bit signed` input word with `100 kHz/LSB` gain and `0.001 cycle RMS per sample` phase noise.
6. **Frequency-Locked Loop (FLL) Assistance**: Assists frequency acquisition from the initial `-80 MHz` offset until the frequency error **remains below `5 MHz`**, after which control hands over to the sub-sampling phase loop.
7. **Feedback Path**: Closes the loop between the DCO output and the phase/frequency detectors (effective multiplication factor $N = 24$).
