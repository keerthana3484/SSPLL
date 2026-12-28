"""TEST 4: Digitally Controlled Oscillator (DCO) verification."""

import sys
from pathlib import Path
import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "python"))

from dco import DCO


def test_dco_target_frequency_and_tuning_gain() -> None:
    dco = DCO(
        f_target_hz=2.4e9,
        initial_freq_offset_hz=-80.0e6,
        gain_hz_per_lsb=100.0e3,
        bits=12,
        phase_noise_cycles_rms=0.0,
    )
    ts = 10.0e-9
    assert dco.f_target_hz == 2.4e9

    _, f_zero = dco.step(0, ts)
    assert f_zero == pytest.approx(2.32e9)

    _, f_pos = dco.step(100, ts)
    assert f_pos - f_zero == pytest.approx(100 * 100.0e3)

    _, f_neg = dco.step(-100, ts)
    assert f_neg - f_zero == pytest.approx(-100 * 100.0e3)

    _, f_target = dco.step(800, ts)
    assert f_target == pytest.approx(2.4e9)


def test_dco_12bit_signed_limits_and_phase_accumulation() -> None:
    dco = DCO(phase_noise_cycles_rms=0.0)
    ts = 10.0e-9

    _, f_max = dco.step(5000, ts)  # clamps to +2047
    assert f_max == pytest.approx(2.32e9 + 2047 * 100.0e3)

    dco.reset()
    _, f_min = dco.step(-5000, ts)  # clamps to -2048
    assert f_min == pytest.approx(2.32e9 - 2048 * 100.0e3)

    dco.reset()
    phi1, _ = dco.step(800, ts)
    phi2, _ = dco.step(800, ts)
    assert phi1 == pytest.approx(24.0)
    assert phi2 == pytest.approx(48.0)


def test_dco_phase_noise_rms() -> None:
    dco = DCO(phase_noise_cycles_rms=0.001, rng=np.random.default_rng(101))
    ts = 10.0e-9
    prev = 0.0
    errs = []
    for _ in range(4000):
        cur, _ = dco.step(800, ts)
        errs.append((cur - prev) - 24.0)
        prev = cur
    assert abs(float(np.mean(errs))) < 1e-4
    assert 0.0009 < float(np.std(errs)) < 0.0011
