"""Reference clock model for the Hybrid SSPLL."""


class ReferenceClock:
    """Discrete-time reference clock running at f_ref (default 100 MHz).

    Phase is tracked in cycles (1 cycle = 2*pi radians) for exact alignment
    with the sub-sampling phase detector and DCO phase accumulator.
    """

    def __init__(self, f_ref_hz: float = 100.0e6) -> None:
        if f_ref_hz <= 0:
            raise ValueError("f_ref_hz must be positive.")
        self.f_ref_hz = float(f_ref_hz)
        self.ts_s = 1.0 / self.f_ref_hz
        self.phase_cycles = 0.0

    def reset(self) -> None:
        """Reset reference phase to zero."""
        self.phase_cycles = 0.0

    def step(self) -> float:
        """Advance reference phase by one sample period Ts = 1 / f_ref.

        Returns:
            Updated reference phase in cycles.
        """
        self.phase_cycles += self.f_ref_hz * self.ts_s
        return self.phase_cycles
