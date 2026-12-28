# Stage 7: Python and Verilog Equivalence Verification Report

## 1. Scope & Verification Boundary

- **Verified Module:** Programmable Digital PI Loop Filter (`verilog/dlf.v`) compared against the Python `Q14.12` fixed-point reference (`FixedPointDLFReference` in [compare_python_verilog.py](../python/compare_python_verilog.py)) and [loop_filter.py](../python/loop_filter.py).
- **Important Boundary:** This verifies **only the programmable digital PI loop filter**, not the complete Hybrid SSPLL hardware (SSPD, 8-bit ADC, DCO, and FLL are not in RTL).
- **No Hardware/Synthesis Claim:** Passing behavioral and RTL simulation confirms logical and fixed-point arithmetic equivalence in simulation; it does **not** constitute RTL synthesis or physical silicon/hardware validation.

---

## 2. Execution Summary (Ubuntu WSL / Icarus Verilog)

- **Python equivalence script:** `python3 python/compare_python_verilog.py`
- **Total stimulus cycles:** **`6,754`**
- **Verilog simulation (`dlf.v` + `dlf_equiv_tb.v`):** **Completed successfully**
- **Python `Q14.12` vs. Verilog `dlf.v` exact matches:** **`6,754 / 6,754`** (`0` mismatches)
- **Python `Q14.12` vs. `ProgrammablePILoopFilter`:** **`6,733 / 6,754`** exact matches
  - The remaining **`21`** differences are **1-LSB rounding differences** caused by **round-half-up** (`(u_sum + 2048) >>> 12`) in the fixed-point reference and Verilog RTL versus Python 3's **round-half-to-even** (`round()`) on exact `.5` fractional ties.
- **Standalone RTL testbench (`verilog/dlf_tb.v`):** **`22 passed, 0 failed`**
- **Generated VCD waveform:** [dlf_equiv_tb.vcd](waveforms/dlf_equiv_tb.vcd)
- **Cycle-by-cycle comparison CSV:** [python_verilog_comparison.csv](python_verilog_comparison.csv)

---

## 3. Stimulus Sequences Verified (`6,754` Cycles)

Shared stimulus file: [equiv_stimulus.txt](equiv_stimulus.txt)

For each mode (`NARROW`: `kp_sh=5, ki_sh=12`; `MEDIUM`: `kp_sh=3, ki_sh=9`; `WIDE`: `kp_sh=2, ki_sh=7`):
1. Synchronous reset (`rst=1, en=0, v=0`) — `2` cycles
2. Constant positive input (`v=+32`) — `10` cycles
3. Enable hold (`en=0, v=+127`) — `3` cycles
4. Constant negative input (`v=-32`) — `10` cycles
5. Zero input (`v=0`) — `5` cycles
6. Alternating positive/negative (`v=+64, -64`) — `10` cycles
7. Maximum positive (`v=+127`) and maximum negative (`v=-128`) — `5` cycles each
8. Reset during operation (`rst=1, en=1, v=+127`) — `1` cycle
9. `WIDE` saturation sweep: `2200` cycles of `v=+127` (saturates to `+2047`) followed by `4400` cycles of `v=-128` (saturates to `-2048`).

---

## 4. Conclusion

For all `6,754` tested clock cycles across `NARROW`, `MEDIUM`, and `WIDE` configurations, the Verilog RTL module `dlf` produces **bit-exact** output control words matching the Python `Q14.12` fixed-point reference (`6,754 / 6,754` matches, `0` mismatches).
