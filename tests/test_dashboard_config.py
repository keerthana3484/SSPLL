"""Tests for Simulation Configuration controls and reset behavior in dashboard_app.py."""

import sys
from pathlib import Path
import numpy as np
import pytest
from streamlit.testing.v1 import AppTest

ROOT_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT_DIR / "python"))

from config import SSPLLConfig
from sspll_model import HybridSSPLL


def test_dashboard_default_config_matches_baseline() -> None:
    at = AppTest.from_file(str(ROOT_DIR / "python" / "dashboard_app.py"), default_timeout=30)
    at.run()
    assert not at.exception

    cfg = at.session_state["sspll_config"]
    assert cfg.initial_freq_offset_hz == pytest.approx(-80.0e6)
    assert cfg.adc_noise_lsb_rms == pytest.approx(1.0)
    assert cfg.dco_phase_noise_cycles_rms == pytest.approx(0.001)
    assert cfg.num_ref_cycles == 4000
    assert cfg.random_seed == 42

    # Run to completion and verify exact match with baseline HybridSSPLL
    at.button[4].click().run()  # Run to Completion
    assert not at.exception
    inc_res = at.session_state["sspll_session"].to_simulation_result()
    batch_res = HybridSSPLL(SSPLLConfig(pi_mode="MEDIUM")).run()
    np.testing.assert_array_equal(inc_res.control_word, batch_res.control_word)
    np.testing.assert_allclose(inc_res.freq_err_hz, batch_res.freq_err_hz, atol=1e-9)


def test_dashboard_apply_custom_configuration_and_reset() -> None:
    at = AppTest.from_file(str(ROOT_DIR / "python" / "dashboard_app.py"), default_timeout=30)
    at.run()
    assert not at.exception

    # Advance 50 cycles first
    at.button[3].click().run()
    assert at.session_state["sspll_session"].cycle == 50

    # Set custom parameters in the Simulation Configuration number_input widgets
    at.number_input[0].set_value(-40.0)   # Initial Freq Offset (MHz)
    at.number_input[1].set_value(0.5)     # ADC Noise (LSB RMS)
    at.number_input[2].set_value(0.002)   # DCO Phase Noise (cycles RMS)
    at.number_input[3].set_value(1000)    # Number of Reference Cycles
    at.number_input[4].set_value(123)     # Random Seed

    # Click Apply Configuration (button index 6)
    apply_btn = [b for b in at.button if b.label == "Apply Configuration"][0]
    apply_btn.click().run()
    assert not at.exception

    new_cfg = at.session_state["sspll_config"]
    new_session = at.session_state["sspll_session"]
    assert new_session.cycle == 0
    assert new_cfg.initial_freq_offset_hz == pytest.approx(-40.0e6)
    assert new_cfg.adc_noise_lsb_rms == pytest.approx(0.5)
    assert new_cfg.dco_phase_noise_cycles_rms == pytest.approx(0.002)
    assert new_cfg.num_ref_cycles == 1000
    assert new_cfg.random_seed == 123

    # Run custom config to completion and verify active session matches HybridSSPLL(new_cfg)
    run_btn = [b for b in at.button if b.label == "Run to Completion"][0]
    run_btn.click().run()
    assert new_session.cycle == 1000
    expected_custom = HybridSSPLL(new_cfg).run()
    np.testing.assert_array_equal(
        new_session.to_simulation_result().control_word,
        expected_custom.control_word,
    )

    # Reset Simulation must preserve custom config and reset cycle to 0
    reset_btn = [b for b in at.button if b.label == "Reset Simulation"][0]
    reset_btn.click().run()
    assert at.session_state["sspll_session"].cycle == 0
    assert at.session_state["sspll_session"].config == new_cfg
