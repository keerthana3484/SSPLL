# Programmable PI Mode Comparison Analysis (NARROW vs MEDIUM vs WIDE)

## 1. Side-by-Side Performance Summary

| Parameter | NARROW | MEDIUM | WIDE |
|---|---|---|---|
| $K_p, K_i$ | $2^{-5}, 2^{-12}$ | $2^{-3}, 2^{-9}$ | $2^{-2}, 2^{-7}$ |
| Loop Bandwidth ($f_c$) | `0.416 MHz` | `1.619 MHz` | `3.266 MHz` |
| Phase Margin | `72.66°` | `78.43°` | `75.62°` |
| Phase Lock Time | `16.87 us` | `1.58 us` | `0.99 us` |
| Steady-State RMS Jitter (`30–40 us`) | `2.413 ps` | `1.152 ps` | `0.747 ps` |
| Steady-State Freq Error RMS | `26.07 kHz` | `38.33 kHz` | `54.39 kHz` |

---

## 2. Which PI Mode Performs Best Under Tested Conditions?

There is **no single universally "best" mode**—performance depends on which metric and noise source dominate:

1. **Fastest Acquisition & Lowest Output Phase Jitter → `WIDE` (`0.99 us`, `0.747 ps`):**
   With the highest loop bandwidth (`3.266 MHz`), `WIDE` tracks out the DCO's internal `0.001` cycle RMS/sample phase noise fastest and pulls into phase lock immediately after FLL handoff. However, it allows the most `1 LSB` RMS ADC noise to modulate the DCO control word, giving the highest steady-state frequency-word jitter (`54.39 kHz` RMS).
2. **Best Stability Margin & Balanced Performance → `MEDIUM` (`78.43°` PM, `1.58 us`, `1.152 ps`):**
   `MEDIUM` achieves the highest phase margin (`78.43°`), locks nearly as fast as `WIDE` (`1.58 us`), and cuts frequency-word jitter (`38.33 kHz` RMS) while keeping RMS timing jitter near `1.15 ps`.
3. **Strongest Reference/ADC Noise Filtering → `NARROW` (`26.07 kHz` freq RMS):**
   `NARROW` (`0.416 MHz` bandwidth) strongly low-pass filters high-frequency ADC quantization/thermal noise (`26.07 kHz` freq RMS), making it ideal when reference/detector noise dominates, at the cost of slower pull-in (`16.87 us`) and higher DCO random-walk phase wander (`2.413 ps` RMS).

**Engineering Recommendation:** Use **gear-shifting**—start in **`WIDE`** during post-FLL phase pull-in for fast lock (`0.99 us`), then switch dynamically to **`MEDIUM`** or **`NARROW`** once locked depending on whether DCO phase noise or ADC/reference noise dominates.
