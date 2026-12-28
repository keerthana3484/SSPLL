"""TEST 3: Programmable Digital PI Loop Filter verification."""

import sys
from pathlib import Path
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "python"))

from loop_filter import ProgrammablePILoopFilter


@pytest.mark.parametrize(
    "mode,expected_kp,expected_ki",
    [
        ("NARROW", 2.0**-5, 2.0**-12),
        ("MEDIUM", 2.0**-3, 2.0**-9),
        ("WIDE", 2.0**-2, 2.0**-7),
    ],
)
def test_pi_gains_and_calculations(
    mode: str, expected_kp: float, expected_ki: float
) -> None:
    lf = ProgrammablePILoopFilter(mode=mode, dco_bits=12, integrator_frac_bits=12)
    assert lf.mode_config.kp == pytest.approx(expected_kp)
    assert lf.mode_config.ki == pytest.approx(expected_ki)

    # Step with v[0] = 64, then v[1] = -32
    u0 = lf.step(64)
    i0_expected = expected_ki * 64.0
    assert lf.integrator == pytest.approx(i0_expected)
    assert u0 == round(expected_kp * 64.0 + i0_expected)

    u1 = lf.step(-32)
    i1_expected = i0_expected + expected_ki * (-32.0)
    assert lf.integrator == pytest.approx(i1_expected)
    assert u1 == round(expected_kp * (-32.0) + i1_expected)


def test_pi_signed_saturation_and_no_overflow() -> None:
    lf = ProgrammablePILoopFilter(mode="WIDE", dco_bits=12, integrator_frac_bits=12)
    # Drive strongly positive for enough cycles -> must saturate cleanly at +2047
    for _ in range(2500):
        out_pos = lf.step(127)
    assert out_pos == 2047
    assert lf.integrator <= 2047.0

    # Drive strongly negative -> must saturate cleanly at -2048
    for _ in range(5000):
        out_neg = lf.step(-128)
    assert out_neg == -2048
    assert lf.integrator >= -2048.0


def test_pi_reset_and_bumpless_preload() -> None:
    lf = ProgrammablePILoopFilter(mode="MEDIUM")
    for _ in range(20):
        lf.step(100)
    assert lf.integrator > 0.0

    lf.reset(0.0)
    assert lf.integrator == 0.0
    assert lf.step(0) == 0

    lf.reset(initial_integrator=800.0)
    assert lf.integrator == pytest.approx(800.0)
    assert lf.step(0) == 800
