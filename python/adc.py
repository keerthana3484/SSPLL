"""8-bit signed ADC behavioral model with 1 LSB RMS Gaussian noise."""

import numpy as np


class ADC:
    """8-bit signed two's-complement ADC model.

    Maps an analog input voltage in [-full_scale_volts, +full_scale_volts]
    to signed integer codes in [-2^(N-1), 2^(N-1) - 1] (for 8-bit: [-128, +127]).
    Additive Gaussian noise with standard deviation `noise_lsb_rms` is added
    in the LSB domain prior to rounding and saturation clipping.
    """

    def __init__(
        self,
        bits: int = 8,
        full_scale_volts: float = 1.0,
        noise_lsb_rms: float = 1.0,
        rng: np.random.Generator | None = None,
    ) -> None:
        if bits < 2:
            raise ValueError("ADC bits must be >= 2.")
        if full_scale_volts <= 0:
            raise ValueError("full_scale_volts must be positive.")
        if noise_lsb_rms < 0:
            raise ValueError("noise_lsb_rms cannot be negative.")

        self.bits = int(bits)
        self.full_scale_volts = float(full_scale_volts)
        self.noise_lsb_rms = float(noise_lsb_rms)
        self.min_code = -(1 << (self.bits - 1))
        self.max_code = (1 << (self.bits - 1)) - 1
        self.lsb_per_volt = float(self.max_code) / self.full_scale_volts
        self.rng = rng if rng is not None else np.random.default_rng()

    def sample(self, analog_volts: float) -> int:
        """Quantize an analog voltage into a signed N-bit integer code."""
        ideal_lsb = analog_volts * self.lsb_per_volt
        noise_lsb = (
            float(self.rng.normal(0.0, self.noise_lsb_rms))
            if self.noise_lsb_rms > 0.0
            else 0.0
        )
        quantized = int(round(ideal_lsb + noise_lsb))
        if quantized < self.min_code:
            return self.min_code
        if quantized > self.max_code:
            return self.max_code
        return quantized
