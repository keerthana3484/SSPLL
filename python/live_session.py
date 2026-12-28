"""Incremental sample-by-sample simulation wrapper for HybridSSPLL."""

from typing import Any
import numpy as np

from config import SSPLLConfig
from sspll_model import HybridSSPLL, SimulationResult


class LiveSSPLLSession:
    """Stateful incremental wrapper around HybridSSPLL for live/interactive runs.

    Reproduces the exact execution order of `HybridSSPLL.run()` one sample at
    a time while maintaining live history and lock-status telemetry.
    """

    def __init__(self, config: SSPLLConfig) -> None:
        self.config = config
        self.reset()

    def reset(self) -> None:
        """Initialize a fresh simulation with the configured random seed."""
        self.sim = HybridSSPLL(self.config)
        self.sim.ref_clk.reset()
        self.sim.dco.reset()
        self.sim.fll.reset()
        self.sim.loop_filter.reset(0.0)

        self.cycle: int = 0
        self.control_word: int = 0
        self.handoff_cycle: int | None = None
        self.active_pi_mode: str = self.sim.loop_filter.mode_config.name
        self.lock_status: str = "FLL_ACQUIRING"

        # History buffers
        self.time_us: list[float] = []
        self.freq_hz: list[float] = []
        self.freq_err_hz: list[float] = []
        self.phase_err_cycles: list[float] = []
        self.adc_code: list[int] = []
        self.control_word_hist: list[int] = []
        self.integrator_hist: list[float] = []
        self.fll_active: list[bool] = []
        self.pi_mode_hist: list[str] = []

    @property
    def is_finished(self) -> bool:
        """Return True when all `num_ref_cycles` samples have been executed."""
        return self.cycle >= self.config.num_ref_cycles

    @property
    def remaining_cycles(self) -> int:
        """Return number of unexecuted reference cycles."""
        return max(0, self.config.num_ref_cycles - self.cycle)

    def set_pi_mode(self, mode: str) -> None:
        """Switch PI mode dynamically without resetting the loop filter integrator."""
        self.sim.loop_filter.set_mode(mode)
        self.active_pi_mode = self.sim.loop_filter.mode_config.name

    def _update_lock_status(self) -> None:
        """Update human-readable lock status from recent simulation samples."""
        if not self.sim.fll.is_acquired:
            self.lock_status = "FLL_ACQUIRING"
            return

        window = 20
        if len(self.phase_err_cycles) < window:
            self.lock_status = "PHASE_PULL_IN"
            return

        recent_phi = self.phase_err_cycles[-window:]
        recent_ferr = self.freq_err_hz[-window:]
        if max(abs(x) for x in recent_phi) < 0.05 and max(abs(f) for f in recent_ferr) < 500.0e3:
            self.lock_status = "LOCKED"
        else:
            self.lock_status = "PHASE_PULL_IN"

    def step_one(self) -> dict[str, Any] | None:
        """Execute exactly one simulation sample matching HybridSSPLL.run()."""
        if self.is_finished:
            return None

        ts = self.config.sample_period_s
        n = self.cycle
        t_us = float(n * ts * 1e6)

        # 1. Advance reference clock and DCO over one reference period Ts
        ref_phase = self.sim.ref_clk.step()
        dco_phase, dco_freq = self.sim.dco.step(self.control_word, ts)

        # 2. Sub-sampling phase detection + 8-bit ADC quantization
        phi_err, v_pd = self.sim.sspd.detect(dco_phase, ref_phase)
        adc_code = self.sim.adc.sample(v_pd)

        # 3. Record instantaneous state BEFORE controller update (matches run())
        freq_err = dco_freq - self.config.f_target_hz
        is_fll_active = not self.sim.fll.is_acquired
        recorded_control_word = self.control_word
        recorded_integrator = float(self.sim.loop_filter.integrator)

        self.time_us.append(t_us)
        self.freq_hz.append(dco_freq)
        self.freq_err_hz.append(freq_err)
        self.phase_err_cycles.append(phi_err)
        self.adc_code.append(adc_code)
        self.control_word_hist.append(recorded_control_word)
        self.integrator_hist.append(recorded_integrator)
        self.fll_active.append(is_fll_active)
        self.pi_mode_hist.append(self.active_pi_mode)

        # 4. Update active loop controller (FLL coarse acquisition -> SSPLL PI)
        if not self.sim.fll.is_acquired:
            self.control_word, handoff_now = self.sim.fll.step(dco_phase, ts)
            if handoff_now:
                self.handoff_cycle = n
                self.sim.loop_filter.reset(initial_integrator=float(self.control_word))
        else:
            self.control_word = self.sim.loop_filter.step(adc_code)

        self.cycle += 1
        self._update_lock_status()

        return {
            "cycle": n,
            "time_us": t_us,
            "freq_hz": dco_freq,
            "freq_err_hz": freq_err,
            "phase_err_cycles": phi_err,
            "adc_code": adc_code,
            "control_word": recorded_control_word,
            "integrator": recorded_integrator,
            "fll_active": is_fll_active,
            "pi_mode": self.active_pi_mode,
            "handoff_cycle": self.handoff_cycle,
            "lock_status": self.lock_status,
        }

    def step_many(self, k: int) -> dict[str, Any] | None:
        """Execute up to `k` simulation samples and return the latest snapshot."""
        if k < 0:
            raise ValueError("k must be non-negative.")
        latest: dict[str, Any] | None = None
        for _ in range(k):
            snap = self.step_one()
            if snap is None:
                break
            latest = snap
        return latest

    def to_simulation_result(self) -> SimulationResult:
        """Convert accumulated history into a SimulationResult object."""
        return SimulationResult(
            mode=self.active_pi_mode,
            time_us=np.array(self.time_us, dtype=np.float64),
            freq_hz=np.array(self.freq_hz, dtype=np.float64),
            freq_err_hz=np.array(self.freq_err_hz, dtype=np.float64),
            phase_err_cycles=np.array(self.phase_err_cycles, dtype=np.float64),
            adc_code=np.array(self.adc_code, dtype=np.int32),
            control_word=np.array(self.control_word_hist, dtype=np.int32),
            fll_active=np.array(self.fll_active, dtype=bool),
            handoff_cycle=self.handoff_cycle,
        )
