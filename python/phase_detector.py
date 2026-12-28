"""Sub-Sampling Phase Detector (SSPD) behavioral model."""

import math


def wrap_phase_cycles(phase_cycles: float) -> float:
    """Wrap a phase value in cycles into the principal interval [-0.5, +0.5)."""
    return ((phase_cycles + 0.5) % 1.0) - 0.5


class SubSamplingPhaseDetector:
    """Models a sub-sampling phase detector (SSPD) sampled at f_ref.

    Physical behavior:
        At each reference rising edge, the SSPD samples the 2.4 GHz DCO
        waveform. Because f_target = N * f_ref (N = 24), an ideal locked DCO
        advances by exactly N cycles per reference period. The sub-sampled
        phase error in DCO cycles is:

            delta_phi = wrap_[-0.5, 0.5)(phi_dco - N * phi_ref)

        Sampling a sinusoidal DCO waveform produces an analog error voltage:

            v_pd = A_fs * sin(2 * pi * delta_phi)

        where A_fs is the normalized full-scale detector amplitude (default 1.0 V).
        For small phase errors (|delta_phi| << 0.25 cycles), the small-signal
        detector gain is K_sspd = 2 * pi * A_fs V/cycle (or 1.0 V/rad).
    """

    def __init__(
        self,
        multiplication_factor: int = 24,
        full_scale_volts: float = 1.0,
    ) -> None:
        if multiplication_factor <= 0:
            raise ValueError("multiplication_factor must be positive.")
        if full_scale_volts <= 0:
            raise ValueError("full_scale_volts must be positive.")
        self.multiplication_factor = int(multiplication_factor)
        self.full_scale_volts = float(full_scale_volts)

    def detect(
        self, dco_phase_cycles: float, ref_phase_cycles: float
    ) -> tuple[float, float]:
        """Compute wrapped phase error and SSPD output voltage.

        Args:
            dco_phase_cycles: Instantaneous DCO phase in cycles.
            ref_phase_cycles: Instantaneous reference phase in cycles.

        Returns:
            Tuple of (phase_error_cycles, detector_voltage_v).
        """
        raw_error_cycles = (
            self.multiplication_factor * ref_phase_cycles - dco_phase_cycles
        )
        phase_error_cycles = wrap_phase_cycles(raw_error_cycles)
        detector_voltage_v = self.full_scale_volts * math.sin(
            2.0 * math.pi * phase_error_cycles
        )
        return phase_error_cycles, detector_voltage_v
