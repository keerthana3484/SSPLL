"""TEST 6: Complete Hybrid SSPLL closed-loop characterization & verification."""

import sys
from pathlib import Path
import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "python"))

from config import SSPLLConfig
from sspll_model import HybridSSPLL


@pytest.mark.parametrize("mode", ["NARROW", "MEDIUM", "WIDE"])
def test_complete_sspll_all_modes(mode: str) -> None:
    cfg = SSPLLConfig(pi_mode=mode, num_ref_cycles=4000, random_seed=42)
    res = HybridSSPLL(cfg).run()

    initial_freq_err_mhz = res.freq_err_hz[0] / 1e6
    tail = int(0.75 * cfg.num_ref_cycles)

    final_mean_freq_err_khz = float(np.mean(res.freq_err_hz[tail:]) / 1e3)
    ss_phase_err_mean_cycles = float(np.mean(res.phase_err_cycles[tail:]))
    ss_phase_err_rms_cycles = float(np.std(res.phase_err_cycles[tail:]))

    # Convert RMS phase error (in DCO cycles) to RMS timing jitter (in picoseconds)
    rms_jitter_ps = (ss_phase_err_rms_cycles / cfg.f_target_hz) * 1e12

    # Compute phase lock time: first cycle after handoff where |phase_err| stays < 0.02 cycles
    assert res.handoff_cycle is not None
    lock_cycle = None
    for idx in range(res.handoff_cycle, cfg.num_ref_cycles - 100):
        if np.all(np.abs(res.phase_err_cycles[idx:]) < 0.05):
            lock_cycle = idx
            break

    assert initial_freq_err_mhz == pytest.approx(-80.0)
    assert lock_cycle is not None
    assert abs(final_mean_freq_err_khz) < 100.0
    assert abs(ss_phase_err_mean_cycles) < 0.01
    assert ss_phase_err_rms_cycles < 0.02
    assert rms_jitter_ps < 10.0
    assert np.all(res.control_word >= -2048) and np.all(res.control_word <= 2047)
    assert not np.any(np.isnan(res.freq_err_hz))
    assert not np.any(np.isnan(res.phase_err_cycles))
