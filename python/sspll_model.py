"""Closed-loop Hybrid SSPLL behavioral simulation model."""

from dataclasses import dataclass
import numpy as np

from adc import ADC
from config import SSPLLConfig
from dco import DCO
from fll import FLLAssistant
from loop_filter import ProgrammablePILoopFilter
from phase_detector import SubSamplingPhaseDetector
from reference_clock import ReferenceClock


@dataclass
class SimulationResult:
    """Time-series outputs and summary metrics from one SSPLL simulation run."""

    mode: str
    time_us: np.ndarray
    freq_hz: np.ndarray
    freq_err_hz: np.ndarray
    phase_err_cycles: np.ndarray
    adc_code: np.ndarray
    control_word: np.ndarray
    fll_active: np.ndarray
    handoff_cycle: int | None


class HybridSSPLL:
    """Closed-loop Hybrid Sub-Sampling PLL with FLL assistance."""

    def __init__(self, config: SSPLLConfig) -> None:
        self.config = config
        self.rng = np.random.default_rng(config.random_seed)

        self.ref_clk = ReferenceClock(f_ref_hz=config.f_ref_hz)
        self.sspd = SubSamplingPhaseDetector(
            multiplication_factor=config.multiplication_factor,
            full_scale_volts=config.sspd_full_scale_volts,
        )
        self.adc = ADC(
            bits=config.adc_bits,
            full_scale_volts=config.sspd_full_scale_volts,
            noise_lsb_rms=config.adc_noise_lsb_rms,
            rng=self.rng,
        )
        self.loop_filter = ProgrammablePILoopFilter(
            mode=config.pi_mode,
            dco_bits=config.dco_bits,
            integrator_frac_bits=config.integrator_frac_bits,
        )
        self.dco = DCO(
            f_target_hz=config.f_target_hz,
            initial_freq_offset_hz=config.initial_freq_offset_hz,
            gain_hz_per_lsb=config.dco_gain_hz_per_lsb,
            bits=config.dco_bits,
            phase_noise_cycles_rms=config.dco_phase_noise_cycles_rms,
            rng=self.rng,
        )
        self.fll = FLLAssistant(
            f_target_hz=config.f_target_hz,
            dco_gain_hz_per_lsb=config.dco_gain_hz_per_lsb,
            dco_bits=config.dco_bits,
            handoff_threshold_hz=config.fll_handoff_threshold_hz,
            window_cycles=config.fll_window_cycles,
            fll_gain=config.fll_gain,
            dwell_checks=config.fll_dwell_checks,
        )

    def run(self) -> SimulationResult:
        """Execute the closed-loop discrete-time simulation."""
        n_steps = self.config.num_ref_cycles
        ts = self.config.sample_period_s

        time_us = np.arange(n_steps, dtype=np.float64) * ts * 1e6
        freq_hz = np.zeros(n_steps, dtype=np.float64)
        freq_err_hz = np.zeros(n_steps, dtype=np.float64)
        phase_err_cycles = np.zeros(n_steps, dtype=np.float64)
        adc_code_arr = np.zeros(n_steps, dtype=np.int32)
        control_word_arr = np.zeros(n_steps, dtype=np.int32)
        fll_active_arr = np.zeros(n_steps, dtype=bool)

        self.ref_clk.reset()
        self.dco.reset()
        self.fll.reset()
        self.loop_filter.reset(0.0)

        control_word = 0
        handoff_cycle: int | None = None

        for n in range(n_steps):
            # 1. Advance reference clock and DCO over one reference period Ts
            ref_phase = self.ref_clk.step()
            dco_phase, dco_freq = self.dco.step(control_word, ts)

            # 2. Sub-sampling phase detection + 8-bit ADC quantization
            phi_err, v_pd = self.sspd.detect(dco_phase, ref_phase)
            adc_code = self.adc.sample(v_pd)

            # 3. Record instantaneous state
            freq_hz[n] = dco_freq
            freq_err_hz[n] = dco_freq - self.config.f_target_hz
            phase_err_cycles[n] = phi_err
            adc_code_arr[n] = adc_code
            control_word_arr[n] = control_word
            fll_active_arr[n] = not self.fll.is_acquired

            # 4. Update active loop controller (FLL coarse acquisition -> SSPLL PI)
            if not self.fll.is_acquired:
                control_word, handoff_now = self.fll.step(dco_phase, ts)
                if handoff_now:
                    handoff_cycle = n
                    # Bumpless handoff: initialize PI integrator with FLL word
                    self.loop_filter.reset(initial_integrator=float(control_word))
            else:
                control_word = self.loop_filter.step(adc_code)

        return SimulationResult(
            mode=self.config.pi_mode.upper(),
            time_us=time_us,
            freq_hz=freq_hz,
            freq_err_hz=freq_err_hz,
            phase_err_cycles=phase_err_cycles,
            adc_code=adc_code_arr,
            control_word=control_word_arr,
            fll_active=fll_active_arr,
            handoff_cycle=handoff_cycle,
        )
