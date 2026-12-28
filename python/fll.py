"""Frequency-Locked Loop (FLL) assistance controller for coarse acquisition."""


class FLLAssistant:
    """Coarse frequency-acquisition assistant for the Hybrid SSPLL.

    Measures the DCO frequency error over a window of `window_cycles`
    reference periods and updates the DCO control word proportionally:

        f_est = (phi_dco[n] - phi_dco[n - W]) / (W * Ts)
        f_err = f_est - f_target
        u_fll <- u_fll - fll_gain * (f_err / K_dco)

    Handoff condition:
        The FLL remains active until |f_err| < handoff_threshold_hz (5 MHz)
        for `dwell_checks` consecutive measurement windows. Once satisfied,
        `is_acquired` becomes True and control transfers to the SSPLL phase loop
        (with bumpless handoff of `control_word` into the PI integrator).
    """

    def __init__(
        self,
        f_target_hz: float = 2.4e9,
        dco_gain_hz_per_lsb: float = 100.0e3,
        dco_bits: int = 12,
        handoff_threshold_hz: float = 5.0e6,
        window_cycles: int = 4,
        fll_gain: float = 0.25,
        dwell_checks: int = 5,
    ) -> None:
        if window_cycles < 1:
            raise ValueError("window_cycles must be >= 1.")
        if not (0.0 < fll_gain <= 1.0):
            raise ValueError("fll_gain must be in (0, 1].")
        if dwell_checks < 1:
            raise ValueError("dwell_checks must be >= 1.")

        self.f_target_hz = float(f_target_hz)
        self.dco_gain_hz_per_lsb = float(dco_gain_hz_per_lsb)
        self.min_word = -(1 << (dco_bits - 1))
        self.max_word = (1 << (dco_bits - 1)) - 1
        self.handoff_threshold_hz = float(handoff_threshold_hz)
        self.window_cycles = int(window_cycles)
        self.fll_gain = float(fll_gain)
        self.dwell_checks = int(dwell_checks)

        self.reset()

    def reset(self) -> None:
        """Reset FLL internal state."""
        self.control_word_float = 0.0
        self.control_word = 0
        self.is_acquired = False
        self._cycle_counter = 0
        self._last_dco_phase_cycles = 0.0
        self._below_thresh_streak = 0
        self.last_freq_error_est_hz = 0.0

    def step(self, dco_phase_cycles: float, ts_s: float) -> tuple[int, bool]:
        """Process one reference sample during FLL acquisition.

        Args:
            dco_phase_cycles: Current DCO phase in cycles.
            ts_s: Reference sample period in seconds.

        Returns:
            Tuple of (dco_control_word, handoff_just_completed).
        """
        if self.is_acquired:
            return self.control_word, False

        self._cycle_counter += 1
        if self._cycle_counter < self.window_cycles:
            return self.control_word, False

        delta_phi = dco_phase_cycles - self._last_dco_phase_cycles
        f_est_hz = delta_phi / (self.window_cycles * ts_s)
        f_err_hz = f_est_hz - self.f_target_hz
        self.last_freq_error_est_hz = f_err_hz

        self._last_dco_phase_cycles = dco_phase_cycles
        self._cycle_counter = 0

        if abs(f_err_hz) < self.handoff_threshold_hz:
            self._below_thresh_streak += 1
        else:
            self._below_thresh_streak = 0

        if self._below_thresh_streak >= self.dwell_checks:
            self.is_acquired = True
            return self.control_word, True

        step_lsb = -self.fll_gain * (f_err_hz / self.dco_gain_hz_per_lsb)
        self.control_word_float = max(
            float(self.min_word),
            min(float(self.max_word), self.control_word_float + step_lsb),
        )
        self.control_word = int(round(self.control_word_float))
        return self.control_word, False
