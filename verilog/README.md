# Verilog RTL: Programmable Digital Loop Filter (`dlf`)

## Overview
`dlf.v` implements the synthesizable fixed-point Proportional-Integral (PI) digital loop filter for the Hybrid SSPLL:

$$I[n] = I[n-1] + K_i \cdot v[n]$$
$$u[n] = K_p \cdot v[n] + I[n]$$

## Port Description

| Port | Direction | Width | Type | Description |
|---|---|---|---|---|
| `clk` | Input | 1-bit | Unsigned | Reference clock (`100 MHz`) |
| `rst` | Input | 1-bit | Unsigned | Synchronous active-high reset |
| `en` | Input | 1-bit | Unsigned | Active-high enable (holds state when `0`) |
| `v` | Input | 8-bit | Signed | Digitized phase-error input from 8-bit ADC (`-128` to `+127`) |
| `kp_sh` | Input | 3-bit | Unsigned | Proportional arithmetic right-shift (`WIDE=2`, `MEDIUM=3`, `NARROW=5`) |
| `ki_sh` | Input | 4-bit | Unsigned | Integral arithmetic right-shift (`WIDE=7`, `MEDIUM=9`, `NARROW=12`) |
| `u` | Output | 12-bit | Signed | Saturated DCO control word (`-2048` to `+2047`) |

## Fixed-Point Architecture (`Q14.12`)
- **26-bit signed internal datapath (`[25:0]`):** `1` sign bit + `13` integer bits + `12` fractional bits.
- **Why 12 fractional bits?** In `NARROW` mode, $K_i = 2^{-12}$, so an input `v = 1` contributes $2^{-12}$ to the integrator. Keeping 12 fractional bits preserves exact accumulation without dead-zone truncation.
- **Overflow & Saturation:**
  - `13` integer bits (`[-8192, +8191]`) provide ample headroom above `[-2048, +2047]` so intermediate sums (`i_acc + i_term` and `p_term + i_next`) never wrap before saturation.
  - Anti-windup clamps `i_next` to `[-2048, +2047]` in `Q14.12`.
  - Output `u_sum` is rounded (`+ 0.5 LSB` before `>>> 12`) and saturated to 12-bit signed `[-2048, +2047]`.

## Simulation Commands (Icarus Verilog + GTKWave)
```bash
iverilog -g2001 -Wall -o results/waveforms/dlf_tb.vvp verilog/dlf.v verilog/dlf_tb.v
vvp results/waveforms/dlf_tb.vvp
gtkwave results/waveforms/dlf_tb.vcd
```
