"""TEST 2: 8-bit ADC behavioral verification."""

import sys
from pathlib import Path
import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "python"))

from adc import ADC


def test_adc_positive_negative_and_zero_inputs() -> None:
    adc = ADC(bits=8, full_scale_volts=1.0, noise_lsb_rms=0.0)
    assert adc.sample(0.0) == 0
    assert adc.sample(0.5) == 64
    assert adc.sample(-0.5) == -64
    assert adc.sample(0.25) == 32
    assert adc.sample(-0.25) == -32


def test_adc_min_max_and_saturation_clipping() -> None:
    adc = ADC(bits=8, full_scale_volts=1.0, noise_lsb_rms=0.0)
    assert adc.min_code == -128
    assert adc.max_code == 127

    assert adc.sample(1.0) == 127
    assert adc.sample(-1.0) == -127
    assert adc.sample(-128.0 / 127.0) == -128

    # Over-range clipping
    assert adc.sample(5.0) == 127
    assert adc.sample(-5.0) == -128


def test_adc_noise_reproducibility_and_rms() -> None:
    adc1 = ADC(bits=8, full_scale_volts=1.0, noise_lsb_rms=1.0, rng=np.random.default_rng(77))
    adc2 = ADC(bits=8, full_scale_volts=1.0, noise_lsb_rms=1.0, rng=np.random.default_rng(77))

    seq1 = [adc1.sample(0.0) for _ in range(2000)]
    seq2 = [adc2.sample(0.0) for _ in range(2000)]
    assert seq1 == seq2

    arr = np.array(seq1, dtype=np.float64)
    assert abs(float(np.mean(arr))) < 0.1
    assert 0.9 < float(np.std(arr)) < 1.15
