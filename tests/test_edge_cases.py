"""TEST 7: Edge cases, fault handling, and extreme operating conditions."""

import sys
from pathlib import Path
import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "python"))

from adc import ADC
from config import SSPLLConfig
from dco import DCO
from fll import FLLAssistant
from loop_filter import ProgrammablePILoopFilter
from phase_detector import SubSamplingPhaseDetector
from reference_clock import ReferenceClock
from sspll_model import HybridSSPLL


def test_very_large_and_zero_detector_error() -> None:
    pd = SubSamplingPhaseDetector(multiplication_factor=24, full_scale_volts=1.0)
    adc = ADC(bits=8, full_scale_volts=1.0, noise_lsb_rms=0.0)

    # Very large phase difference (1000.25 cycles) wraps cleanly to -0.25 cycles -> -127 LSB
    phi_large, v_large = pd.detect(dco_phase_cycles=1024.25, ref_phase_cycles=1.0)
    assert phi_large == pytest.approx(-0.25)
    assert adc.sample(v_large) == -127

    # Zero detector error
    phi_zero, v_zero = pd.detect(dco_phase_cycles=24.0, ref_phase_cycles=1.0)
    assert phi_zero == pytest.approx(0.0)
    assert adc.sample(v_zero) == 0


def test_max_positive_and_negative_control_words() -> None:
    dco = DCO(phase_noise_cycles_rms=0.0)
    ts = 10.0e-9

    _, f_pos_sat = dco.step(2047, ts)
    _, f_pos_over = dco.step(99999, ts)
    assert f_pos_sat == pytest.approx(f_pos_over)

    _, f_neg_sat = dco.step(-2048, ts)
    _, f_neg_over = dco.step(-99999, ts)
    assert f_neg_sat == pytest.approx(f_neg_over)


def test_reset_during_operation() -> None:
    clk = ReferenceClock(100.0e6)
    dco = DCO(phase_noise_cycles_rms=0.0)
    lf = ProgrammablePILoopFilter(mode="WIDE")
    fll = FLLAssistant()

    for _ in range(10):
        clk.step()
        dco.step(500, clk.ts_s)
        lf.step(50)
        fll.step(dco.phase_cycles, clk.ts_s)

    clk.reset()
    dco.reset()
    lf.reset()
    fll.reset()

    assert clk.phase_cycles == 0.0
    assert dco.phase_cycles == 0.0
    assert dco.current_freq_hz == dco.f_free_hz
    assert lf.integrator == 0.0
    assert fll.control_word == 0
    assert not fll.is_acquired


def test_invalid_configurations_raise_value_error() -> None:
    with pytest.raises(ValueError):
        SSPLLConfig(pi_mode="UNKNOWN")
    with pytest.raises(ValueError):
        SSPLLConfig(f_ref_hz=-100.0e6)
    with pytest.raises(ValueError):
        SSPLLConfig(multiplication_factor=10)
    with pytest.raises(ValueError):
        ADC(bits=1)
    with pytest.raises(ValueError):
        DCO(gain_hz_per_lsb=0.0)
    with pytest.raises(ValueError):
        FLLAssistant(fll_gain=0.0)


def test_extreme_noise_input_remains_bounded() -> None:
    cfg = SSPLLConfig(
        pi_mode="MEDIUM",
        adc_noise_lsb_rms=50.0,
        dco_phase_noise_cycles_rms=0.05,
        num_ref_cycles=1000,
        random_seed=99,
    )
    res = HybridSSPLL(cfg).run()
    assert np.all(res.adc_code >= -128) and np.all(res.adc_code <= 127)
    assert np.all(res.control_word >= -2048) and np.all(res.control_word <= 2047)
    assert not np.any(np.isnan(res.freq_err_hz))
