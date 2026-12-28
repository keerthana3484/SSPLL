"""Tests for the incremental LiveSSPLLSession wrapper."""

import sys
from pathlib import Path
import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "python"))

from config import SSPLLConfig
from live_session import LiveSSPLLSession
from sspll_model import HybridSSPLL


@pytest.mark.parametrize("mode", ["NARROW", "MEDIUM", "WIDE"])
def test_batch_vs_incremental_exact_equivalence(mode: str) -> None:
    cfg = SSPLLConfig(pi_mode=mode, num_ref_cycles=4000, random_seed=42)

    batch_res = HybridSSPLL(cfg).run()

    session = LiveSSPLLSession(cfg)
    # Step incrementally using a mix of step_one and step_many
    session.step_one()
    session.step_many(58)
    session.step_many(500)
    session.step_many(4000)  # Should stop cleanly at num_ref_cycles
    assert session.is_finished
    assert session.cycle == cfg.num_ref_cycles

    inc_res = session.to_simulation_result()

    assert inc_res.handoff_cycle == batch_res.handoff_cycle
    np.testing.assert_allclose(inc_res.time_us, batch_res.time_us, atol=1e-15, rtol=0.0)
    np.testing.assert_allclose(inc_res.freq_hz, batch_res.freq_hz, atol=1e-9, rtol=0.0)
    np.testing.assert_allclose(inc_res.freq_err_hz, batch_res.freq_err_hz, atol=1e-9, rtol=0.0)
    np.testing.assert_allclose(
        inc_res.phase_err_cycles, batch_res.phase_err_cycles, atol=1e-15, rtol=0.0
    )
    np.testing.assert_array_equal(inc_res.adc_code, batch_res.adc_code)
    np.testing.assert_array_equal(inc_res.control_word, batch_res.control_word)
    np.testing.assert_array_equal(inc_res.fll_active, batch_res.fll_active)


def test_live_session_reset_reproducibility_and_history_lengths() -> None:
    cfg = SSPLLConfig(pi_mode="MEDIUM", num_ref_cycles=200, random_seed=99)
    session = LiveSSPLLSession(cfg)

    snap0 = session.step_one()
    assert snap0 is not None
    assert snap0["cycle"] == 0
    assert snap0["fll_active"] is True
    assert session.lock_status == "FLL_ACQUIRING"

    session.step_many(99)
    assert session.cycle == 100
    assert len(session.time_us) == 100
    assert len(session.integrator_hist) == 100
    assert len(session.pi_mode_hist) == 100
    first_run_words = list(session.control_word_hist)

    session.reset()
    assert session.cycle == 0
    assert len(session.time_us) == 0
    assert session.handoff_cycle is None
    assert session.lock_status == "FLL_ACQUIRING"

    session.step_many(100)
    assert session.control_word_hist == first_run_words


def test_live_mode_switching_preserves_integrator_and_locks() -> None:
    cfg = SSPLLConfig(pi_mode="WIDE", num_ref_cycles=1000, random_seed=42)
    session = LiveSSPLLSession(cfg)

    # Run past FLL handoff in WIDE mode
    session.step_many(200)
    assert session.handoff_cycle is not None
    integrator_before = session.sim.loop_filter.integrator

    # Switch to NARROW mid-run without resetting integrator
    session.set_pi_mode("NARROW")
    assert session.active_pi_mode == "NARROW"
    assert session.sim.loop_filter.integrator == pytest.approx(integrator_before)

    session.step_many(800)
    assert session.lock_status == "LOCKED"
    assert session.pi_mode_hist[199] == "WIDE"
    assert session.pi_mode_hist[200] == "NARROW"


def test_step_many_invalid_k_raises() -> None:
    session = LiveSSPLLSession(SSPLLConfig(num_ref_cycles=50))
    with pytest.raises(ValueError):
        session.step_many(-1)
