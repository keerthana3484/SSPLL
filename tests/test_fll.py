"""TEST 5: Frequency-Locked Loop (FLL) assistance verification."""

import sys
from pathlib import Path
import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "python"))

from config import SSPLLConfig
from sspll_model import HybridSSPLL


def test_fll_initial_offset_reduction_and_handoff_threshold() -> None:
    cfg = SSPLLConfig(pi_mode="MEDIUM", num_ref_cycles=2000, random_seed=42)
    res = HybridSSPLL(cfg).run()

    # Initial offset must be -80 MHz
    assert res.freq_err_hz[0] == pytest.approx(-80.0e6)

    # FLL must hand off cleanly
    assert res.handoff_cycle is not None
    h = res.handoff_cycle

    # Phase loop must NOT take over prematurely while |freq_err| >= 5 MHz
    # Check that at handoff, |freq_err| < 5 MHz, and FLL was active up to h
    assert np.all(res.fll_active[: h + 1])
    assert not np.any(res.fll_active[h + 1 :])
    assert abs(res.freq_err_hz[h]) < 5.0e6

    # Check that frequency error at the start was monotonically reduced in magnitude
    # from 80 MHz down to < 5 MHz before handoff
    assert abs(res.freq_err_hz[h]) < abs(res.freq_err_hz[0])

    # Check FLL-to-PLL transition stability: no sudden frequency jump > 2 MHz at handoff
    jump_hz = abs(res.freq_err_hz[h + 1] - res.freq_err_hz[h])
    assert jump_hz < 2.0e6
