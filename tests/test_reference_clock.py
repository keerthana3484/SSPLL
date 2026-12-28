"""TEST 1: Reference Clock verification."""

import sys
from pathlib import Path
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "python"))

from reference_clock import ReferenceClock


def test_reference_frequency_and_sample_timing() -> None:
    clk = ReferenceClock(100.0e6)
    assert clk.f_ref_hz == 100.0e6
    assert clk.ts_s == pytest.approx(10.0e-9, rel=1e-12)


def test_reference_phase_accumulation_and_reset() -> None:
    clk = ReferenceClock(100.0e6)
    assert clk.phase_cycles == 0.0

    for expected in range(1, 101):
        phase = clk.step()
        assert phase == pytest.approx(float(expected), rel=1e-12)

    clk.reset()
    assert clk.phase_cycles == 0.0
    assert clk.step() == pytest.approx(1.0, rel=1e-12)
