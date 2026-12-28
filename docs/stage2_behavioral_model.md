# Stage 2 Behavioral Model: Mathematical Formulation & Assumptions

## 1. Consistent Units & Sample Timing

- **Primary phase unit:** **cycles** ($1\text{ cycle} = 2\pi\text{ radians}$).
- **Sample period:** $T_s = 1 / f_{\text{ref}} = 1 / 100\text{ MHz} = 10\text{ ns}$.
- **Target relationship:** $f_{\text{target}} = N \cdot f_{\text{ref}} = 24 \times 100\text{ MHz} = 2.4\text{ GHz}$. In one $T_s$ period, a locked DCO advances by exactly $24.0$ cycles while the reference advances by $1.0$ cycle.

## 2. Component Equations

1. **Reference Clock (`python/reference_clock.py`)**
   $$\theta_{\text{ref}}[n] = \theta_{\text{ref}}[n-1] + f_{\text{ref}} T_s = n \quad (\text{cycles})$$

2. **Sub-Sampling Phase Detector (`python/phase_detector.py`)**
   $$\Delta\phi[n] = \text{wrap}_{[-0.5,\, 0.5)}\!\big(N \cdot \theta_{\text{ref}}[n] - \phi_{\text{DCO}}[n]\big) \quad (\text{DCO cycles})$$
   $$v_{\text{pd}}[n] = A_{\text{fs}} \sin(2\pi \cdot \Delta\phi[n]), \quad A_{\text{fs}} = 1.0\text{ V}$$
   - Negative-feedback sign ($N\theta_{\text{ref}} - \phi_{\text{DCO}}$): if the DCO is ahead in phase, $\Delta\phi < 0$, pulling the DCO control word down.
   - Small-signal detector gain: $K_{\text{SSPD}} = 2\pi A_{\text{fs}}\text{ V/cycle}$ ($1.0\text{ V/rad}$).

3. **8-bit Signed ADC (`python/adc.py`)**
   $$v[n] = \text{clip}\!\left(\text{round}\!\left(v_{\text{pd}}[n] \cdot 127 + \mathcal{N}(0, 1.0)\right),\, -128,\, +127\right)$$
   - Combined small-signal PD+ADC gain: $K_{\text{PD,ADC}} = 127 \cdot 2\pi \approx 798\text{ LSB/cycle}$.

4. **Programmable Digital PI Loop Filter (`python/loop_filter.py`)**
   $$I[n] = \text{quant}_{2^{-12}}\!\big(I[n-1] + K_i \cdot v[n]\big), \quad I[n] \in [-2048, +2047]$$
   $$u[n] = \text{clip}\!\big(\text{round}(K_p \cdot v[n] + I[n]),\, -2048,\, +2047\big)$$
   - Integrator uses `12` fractional bits ($2^{-12}$ resolution) so `NARROW` $K_i = 2^{-12}$ is preserved without dead-zone truncation.

5. **Digitally Controlled Oscillator (`python/dco.py`)**
   $$f_{\text{inst}}[n] = f_{\text{free}} + u[n] \cdot K_{\text{DCO}}, \quad f_{\text{free}} = 2.4\text{ GHz} - 80\text{ MHz} = 2.32\text{ GHz}$$
   $$\phi_{\text{DCO}}[n] = \phi_{\text{DCO}}[n-1] + f_{\text{inst}}[n] T_s + \mathcal{N}(0, 0.001)\text{ cycles}$$
   - DCO phase gain per sample: $K_{\text{DCO},\phi} = K_{\text{DCO}} \cdot T_s = 10^5 \times 10^{-8} = 0.001\text{ cycles/(LSB}\cdot\text{sample)}$.

6. **Loop Scaling & Stability Check**
   - Plant gain: $K_{\text{plant}} = K_{\text{PD,ADC}} \cdot K_{\text{DCO},\phi} \approx 0.798$.
   - `WIDE` ($K_p=2^{-2}, K_i=2^{-7}$): $\omega_n T_s \approx 0.079$, damping $\zeta \approx 1.26$.
   - `MEDIUM` ($K_p=2^{-3}, K_i=2^{-9}$): $\omega_n T_s \approx 0.0395$, damping $\zeta \approx 1.26$.
   - `NARROW` ($K_p=2^{-5}, K_i=2^{-12}$): $\omega_n T_s \approx 0.014$, damping $\zeta \approx 0.89$.
   All three modes are well-damped and stable in discrete time.

7. **FLL Assistance & Handoff (`python/fll.py`)**
   - Measures DCO frequency over `window_cycles = 4` reference cycles and steps `u_fll` with `fll_gain = 0.25`.
   - Hands over to the PI phase loop after `|f_err| < 5 MHz` for `dwell_checks = 5` consecutive windows, pre-loading `I[n]` with `u_fll` (bumpless handoff).

## 3. Documented Assumptions vs. Report

- **ADC format:** Signed 8-bit two's complement (`-128` to `+127`), with normalized SSPD full scale `+/- 1.0 V` mapped to `+/- 127` LSB.
- **DCO initial offset:** Modeled as `f_free = 2.32 GHz` at `u = 0` (`-80 MHz` offset), so steady-state lock at `2.4 GHz` occurs at `u = +800` LSB.
- **FLL implementation:** Behavioral window-averaged frequency estimator (`W = 4` ref cycles, `gain = 0.25`, `dwell = 5` checks) with bumpless integrator pre-load.
