"""Digitally Controlled Oscillator (DCO) behavioral model."""

import numpy as np


class DCO:
    """Discrete-time DCO model centered at f_target + initial_freq_offset.

    When control_word = 0, the free-running frequency is:
        f_free = f_target + initial_freq_offset  (2.4 GHz - 80 MHz = 2.32 GHz)

    With K_dco = 100 kHz/LSB and 12-bit signed control [-2048, +2047], locking
    to f_target = 2.4 GHz requires a steady-state control word of +800 LSB.
    """

    def __init__(
        self,
        f_target_hz: float = 2.4e9,
        initial_freq_offset_hz: float = -80.0e6,
        gain_hz_per_lsb: float = 100.0e3,
        bits: int = 12,
        phase_noise_cycles_rms: float = 0.001,
        rng: np.random.Generator | None = None,
    ) -> None:
        if f_target_hz <= 0:
            raise ValueError("f_target_hz must be positive.")
        if gain_hz_per_lsb <= 0:
            raise ValueError("gain_hz_per_lsb must be positive.")
        if bits < 2:
            raise ValueError("DCO bits must be >= 2.")
        if phase_noise_cycles_rms < 0:
            raise ValueError("phase_noise_cycles_rms cannot be negative.")

        self.f_target_hz = float(f_target_hz)
        self.initial_freq_offset_hz = float(initial_freq_offset_hz)
        self.f_free_hz = self.f_target_hz + self.initial_freq_offset_hz
        self.gain_hz_per_lsb = float(gain_hz_per_lsb)
        self.bits = int(bits)
        self.min_word = -(1 << (self.bits - 1))
        self.max_word = (1 << (self.bits - 1)) - 1
        self.phase_noise_cycles_rms = float(phase_noise_cycles_rms)
        self.rng = rng if rng is not None else np.random.default_rng()

        self.phase_cycles = 0.0
        self.current_freq_hz = self.f_free_hz

    def reset(self) -> None:
        """Reset DCO phase and frequency to free-running state."""
        self.phase_cycles = 0.0
        self.current_freq_hz = self.f_free_hz

    def saturate_word(self, control_word: int) -> int:
        """Clamp control word to signed N-bit range."""
        word = int(control_word)
        if word < self.min_word:
            return self.min_word
        if word > self.max_word:
            return self.max_word
        return word

    def step(self, control_word: int, dt_s: float) -> tuple[float, float]:
        """Advance DCO phase by dt_s using the given signed control word.

        Args:
            control_word: Signed 12-bit DCO tuning word.
            dt_s: Sample period Ts in seconds.

        Returns:
            Tuple of (updated_phase_cycles, instantaneous_freq_hz).
        """
        word = self.saturate_word(control_word)
        self.current_freq_hz = self.f_free_hz + word * self.gain_hz_per_lsb
        noise_cycles = (
            float(self.rng.normal(0.0, self.phase_noise_cycles_rms))
            if self.phase_noise_cycles_rms > 0.0
            else 0.0
        )
        self.phase_cycles += self.current_freq_hz * dt_s + noise_cycles
        return self.phase_cycles, self.current_freq_hz
