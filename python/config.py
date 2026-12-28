"""Simulation configuration for the Hybrid SSPLL behavioral model.

All parameters from the project specification are centralized here.
Assumptions for unspecified circuit details are explicitly documented.
"""

from dataclasses import dataclass, field
from typing import Dict


@dataclass(frozen=True)
class PIModeConfig:
    """Proportional and integral gains for a programmable PI mode."""

    name: str
    kp: float
    ki: float


PI_MODES: Dict[str, PIModeConfig] = {
    "NARROW": PIModeConfig(name="NARROW", kp=2.0**-5, ki=2.0**-12),
    "MEDIUM": PIModeConfig(name="MEDIUM", kp=2.0**-3, ki=2.0**-9),
    "WIDE": PIModeConfig(name="WIDE", kp=2.0**-2, ki=2.0**-7),
}


@dataclass(frozen=True)
class SSPLLConfig:
    """Top-level configuration for the Hybrid SSPLL behavioral simulation."""

    # --- Specified System Parameters ---
    f_ref_hz: float = 100.0e6           # Reference frequency: 100 MHz
    f_target_hz: float = 2.4e9          # Target output frequency: 2.4 GHz
    multiplication_factor: int = 24     # N = 24 (24 * 100 MHz = 2.4 GHz)
    initial_freq_offset_hz: float = -80.0e6  # Initial frequency offset: -80 MHz

    # --- Detector & ADC Parameters ---
    adc_bits: int = 8                   # 8-bit ADC (signed: -128 to +127)
    adc_noise_lsb_rms: float = 1.0      # 1 LSB RMS Gaussian noise
    sspd_full_scale_volts: float = 1.0  # Normalized SSPD output amplitude (V)

    # --- DCO Parameters ---
    dco_bits: int = 12                  # 12-bit signed control word (-2048 to +2047)
    dco_gain_hz_per_lsb: float = 100.0e3  # 100 kHz per LSB
    dco_phase_noise_cycles_rms: float = 0.001  # 0.001 cycle RMS per sample

    # --- Loop Filter Parameters ---
    pi_mode: str = "MEDIUM"             # One of: NARROW, MEDIUM, WIDE
    integrator_frac_bits: int = 12      # Fractional precision to resolve Ki = 2^-12

    # --- FLL Assistance Parameters (Assumed & Documented) ---
    fll_handoff_threshold_hz: float = 5.0e6  # Handover when |f_err| < 5 MHz
    fll_window_cycles: int = 4               # Reference cycles per FLL update
    fll_gain: float = 0.25                   # FLL proportional step factor
    fll_dwell_checks: int = 5                # Consecutive checks < 5 MHz before handoff

    # --- Simulation Control ---
    num_ref_cycles: int = 4000          # Total reference cycles (4000 * 10 ns = 40 us)
    random_seed: int = 42               # Fixed seed for reproducibility

    def __post_init__(self) -> None:
        if self.f_ref_hz <= 0:
            raise ValueError("f_ref_hz must be positive.")
        if self.f_target_hz <= 0:
            raise ValueError("f_target_hz must be positive.")
        if self.multiplication_factor <= 0:
            raise ValueError("multiplication_factor must be positive.")
        if abs(self.f_ref_hz * self.multiplication_factor - self.f_target_hz) > 1.0:
            raise ValueError(
                "f_ref_hz * multiplication_factor must equal f_target_hz."
            )
        if self.adc_bits < 2:
            raise ValueError("adc_bits must be >= 2.")
        if self.adc_noise_lsb_rms < 0:
            raise ValueError("adc_noise_lsb_rms cannot be negative.")
        if self.dco_bits < 2:
            raise ValueError("dco_bits must be >= 2.")
        if self.dco_gain_hz_per_lsb <= 0:
            raise ValueError("dco_gain_hz_per_lsb must be positive.")
        if self.dco_phase_noise_cycles_rms < 0:
            raise ValueError("dco_phase_noise_cycles_rms cannot be negative.")
        if self.pi_mode.upper() not in PI_MODES:
            raise ValueError(
                f"Invalid pi_mode '{self.pi_mode}'. Choose from {list(PI_MODES)}."
            )
        if self.fll_window_cycles < 1:
            raise ValueError("fll_window_cycles must be >= 1.")
        if not (0.0 < self.fll_gain <= 1.0):
            raise ValueError("fll_gain must be in (0, 1].")
        if self.fll_dwell_checks < 1:
            raise ValueError("fll_dwell_checks must be >= 1.")
        if self.num_ref_cycles < 1:
            raise ValueError("num_ref_cycles must be >= 1.")

    @property
    def sample_period_s(self) -> float:
        """Reference sample period Ts = 1 / f_ref."""
        return 1.0 / self.f_ref_hz

    @property
    def pi_gains(self) -> PIModeConfig:
        """Return the active PIModeConfig."""
        return PI_MODES[self.pi_mode.upper()]
