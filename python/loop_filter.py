"""Programmable Digital PI Loop Filter model."""

from config import PI_MODES, PIModeConfig


class ProgrammablePILoopFilter:
    """Discrete-time programmable digital PI loop filter.

    Implements:
        I[n] = I[n-1] + Ki * v[n]
        u[n] = Kp * v[n] + I[n]

    Integrates with fixed-point fractional precision (`integrator_frac_bits`,
    default 12 bits so Ki = 2^-12 is resolved without dead-zone loss) and
    saturates both the integrator (anti-windup) and the final DCO control word
    to a signed 12-bit integer in [-2048, +2047].
    """

    def __init__(
        self,
        mode: str = "MEDIUM",
        dco_bits: int = 12,
        integrator_frac_bits: int = 12,
    ) -> None:
        if dco_bits < 2:
            raise ValueError("dco_bits must be >= 2.")
        if integrator_frac_bits < 0:
            raise ValueError("integrator_frac_bits must be >= 0.")

        self.dco_bits = int(dco_bits)
        self.min_out = -(1 << (self.dco_bits - 1))
        self.max_out = (1 << (self.dco_bits - 1)) - 1
        self.frac_scale = float(1 << int(integrator_frac_bits))

        self.mode_config: PIModeConfig = self._validate_mode(mode)
        self.integrator: float = 0.0

    @staticmethod
    def _validate_mode(mode: str) -> PIModeConfig:
        key = mode.upper()
        if key not in PI_MODES:
            raise ValueError(
                f"Invalid PI mode '{mode}'. Valid modes: {list(PI_MODES.keys())}"
            )
        return PI_MODES[key]

    def set_mode(self, mode: str) -> None:
        """Dynamically switch PI bandwidth mode without resetting integrator."""
        self.mode_config = self._validate_mode(mode)

    def reset(self, initial_integrator: float = 0.0) -> None:
        """Reset or pre-load the integrator (supports bumpless FLL handoff)."""
        clamped = max(float(self.min_out), min(float(self.max_out), float(initial_integrator)))
        self.integrator = round(clamped * self.frac_scale) / self.frac_scale

    def _quantize_integrator(self, value: float) -> float:
        """Quantize integrator to `integrator_frac_bits` and clamp for anti-windup."""
        quantized = round(value * self.frac_scale) / self.frac_scale
        if quantized < self.min_out:
            return float(self.min_out)
        if quantized > self.max_out:
            return float(self.max_out)
        return quantized

    def step(self, error_lsb: int) -> int:
        """Update PI filter state for one sample and return saturated 12-bit word."""
        kp = self.mode_config.kp
        ki = self.mode_config.ki

        self.integrator = self._quantize_integrator(
            self.integrator + ki * float(error_lsb)
        )
        u_raw = kp * float(error_lsb) + self.integrator
        u_int = int(round(u_raw))

        if u_int < self.min_out:
            return self.min_out
        if u_int > self.max_out:
            return self.max_out
        return u_int
