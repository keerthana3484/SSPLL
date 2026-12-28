"""Stage 7: Python and Verilog DLF equivalence verification harness.

Generates shared stimulus sequences across NARROW, MEDIUM, and WIDE modes,
runs the bit-exact Q14.12 fixed-point Python reference and ProgrammablePILoopFilter,
attempts Icarus Verilog simulation of dlf.v + dlf_equiv_tb.v, and writes
results/python_verilog_comparison.csv.
"""

import csv
from pathlib import Path
import shutil
import subprocess

from loop_filter import ProgrammablePILoopFilter


MODE_SHIFTS = {
    "NARROW": (5, 12),
    "MEDIUM": (3, 9),
    "WIDE": (2, 7),
}


class FixedPointDLFReference:
    """Bit-exact Python model of verilog/dlf.v using 26-bit signed Q14.12."""

    Q_MIN = -2048 << 12
    Q_MAX = 2047 << 12
    HALF_LSB = 1 << 11

    def __init__(self) -> None:
        self.i_acc = 0
        self.u = 0

    def step(self, rst: int, en: int, kp_sh: int, ki_sh: int, v: int) -> int:
        if rst:
            self.i_acc = 0
            self.u = 0
            return self.u

        if en:
            v_q14_12 = int(v) << 12
            p_term = v_q14_12 >> kp_sh
            i_term = v_q14_12 >> ki_sh
            i_sum = self.i_acc + i_term

            if i_sum > self.Q_MAX:
                i_next = self.Q_MAX
            elif i_sum < self.Q_MIN:
                i_next = self.Q_MIN
            else:
                i_next = i_sum

            u_sum = p_term + i_next
            u_rounded = (u_sum + self.HALF_LSB) >> 12

            if u_rounded > 2047:
                u_sat = 2047
            elif u_rounded < -2048:
                u_sat = -2048
            else:
                u_sat = u_rounded

            self.i_acc = i_next
            self.u = u_sat

        return self.u


def build_stimulus() -> list[tuple[str, str, int, int, int, int, int]]:
    """Build deterministic stimulus covering all required Stage 7 sequences.

    Returns list of (mode, seq_name, rst, en, kp_sh, ki_sh, v).
    """
    rows: list[tuple[str, str, int, int, int, int, int]] = []

    for mode, (kp_sh, ki_sh) in MODE_SHIFTS.items():
        # 1. Synchronous reset
        for _ in range(2):
            rows.append((mode, "reset", 1, 0, kp_sh, ki_sh, 0))
        # 2. Constant positive input (+32)
        for _ in range(10):
            rows.append((mode, "const_pos", 0, 1, kp_sh, ki_sh, 32))
        # 3. Disable hold
        for _ in range(3):
            rows.append((mode, "enable_hold", 0, 0, kp_sh, ki_sh, 127))
        # 4. Constant negative input (-32)
        for _ in range(10):
            rows.append((mode, "const_neg", 0, 1, kp_sh, ki_sh, -32))
        # 5. Zero input
        for _ in range(5):
            rows.append((mode, "zero_input", 0, 1, kp_sh, ki_sh, 0))
        # 6. Alternating positive and negative inputs
        for k in range(10):
            val = 64 if (k % 2 == 0) else -64
            rows.append((mode, "alternating", 0, 1, kp_sh, ki_sh, val))
        # 7. Max positive (+127) and max negative (-128)
        for _ in range(5):
            rows.append((mode, "max_pos_127", 0, 1, kp_sh, ki_sh, 127))
        for _ in range(5):
            rows.append((mode, "max_neg_m128", 0, 1, kp_sh, ki_sh, -128))
        # 8. Reset during operation
        rows.append((mode, "mid_op_reset", 1, 1, kp_sh, ki_sh, 127))

    # 9. Saturation test in WIDE mode (+2047 and -2048)
    kp_w, ki_w = MODE_SHIFTS["WIDE"]
    rows.append(("WIDE", "sat_reset", 1, 0, kp_w, ki_w, 0))
    for _ in range(2200):
        rows.append(("WIDE", "sat_pos", 0, 1, kp_w, ki_w, 127))
    for _ in range(4400):
        rows.append(("WIDE", "sat_neg", 0, 1, kp_w, ki_w, -128))

    return rows


def main() -> None:
    root_dir = Path(__file__).resolve().parent.parent
    results_dir = root_dir / "results"
    verilog_dir = root_dir / "verilog"
    results_dir.mkdir(parents=True, exist_ok=True)

    stim_path = results_dir / "equiv_stimulus.txt"
    verilog_out_path = results_dir / "verilog_outputs.txt"
    csv_path = results_dir / "python_verilog_comparison.csv"

    stimulus = build_stimulus()
    with stim_path.open("w", encoding="utf-8") as f:
        for _, _, rst, en, kp_sh, ki_sh, v in stimulus:
            f.write(f"{rst} {en} {kp_sh} {ki_sh} {v}\n")

    # Run Python fixed-point reference and ProgrammablePILoopFilter
    fp_ref = FixedPointDLFReference()
    py_lf = ProgrammablePILoopFilter(mode="WIDE", dco_bits=12, integrator_frac_bits=12)
    py_lf_u = 0

    py_fp_outputs: list[int] = []
    py_lf_outputs: list[int] = []
    for mode, _, rst, en, kp_sh, ki_sh, v in stimulus:
        u_fp = fp_ref.step(rst, en, kp_sh, ki_sh, v)
        py_fp_outputs.append(u_fp)

        py_lf.set_mode(mode)
        if rst:
            py_lf.reset(0.0)
            py_lf_u = 0
        elif en:
            py_lf_u = py_lf.step(v)
        py_lf_outputs.append(py_lf_u)

    # Attempt Icarus Verilog compilation & simulation from project root
    (results_dir / "waveforms").mkdir(parents=True, exist_ok=True)
    verilog_outputs: dict[int, int] = {}
    iverilog_exe = shutil.which("iverilog")
    vvp_exe = shutil.which("vvp")
    verilog_executed = False
    verilog_error_msg: str | None = None

    if not iverilog_exe or not vvp_exe:
        verilog_error_msg = "iverilog/vvp not found in PATH."
    else:
        sim_bin = "results/dlf_equiv_sim"
        comp = subprocess.run(
            [
                iverilog_exe,
                "-g2012",
                "-Wall",
                "-o",
                sim_bin,
                "verilog/dlf.v",
                "verilog/dlf_equiv_tb.v",
            ],
            cwd=root_dir,
            capture_output=True,
            text=True,
            check=False,
        )
        if comp.stdout.strip():
            print(f"[iverilog stdout]\n{comp.stdout.strip()}")
        if comp.stderr.strip():
            print(f"[iverilog stderr]\n{comp.stderr.strip()}")

        if comp.returncode != 0:
            verilog_error_msg = f"iverilog compilation failed (exit code {comp.returncode})."
        else:
            sim = subprocess.run(
                [vvp_exe, sim_bin],
                cwd=root_dir,
                capture_output=True,
                text=True,
                check=False,
            )
            if sim.stdout.strip():
                print(f"[vvp stdout]\n{sim.stdout.strip()}")
            if sim.stderr.strip():
                print(f"[vvp stderr]\n{sim.stderr.strip()}")

            if sim.returncode != 0:
                verilog_error_msg = f"vvp simulation failed (exit code {sim.returncode})."
            elif not verilog_out_path.exists():
                verilog_error_msg = f"Expected output file not found: {verilog_out_path}"
            else:
                for line in verilog_out_path.read_text(encoding="utf-8").splitlines():
                    parts = line.strip().split()
                    if len(parts) == 2:
                        verilog_outputs[int(parts[0])] = int(parts[1])
                if len(verilog_outputs) != len(stimulus):
                    verilog_error_msg = (
                        f"Expected {len(stimulus)} Verilog outputs, "
                        f"but got {len(verilog_outputs)}."
                    )
                else:
                    verilog_executed = True

    # Write comparison CSV
    first_mismatch = None
    mismatches = 0
    with csv_path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow([
            "cycle", "mode", "sequence", "rst", "en", "kp_sh", "ki_sh", "v",
            "python_q14_12_u", "python_loop_filter_u", "verilog_u", "match_status"
        ])
        for cyc, (mode, seq, rst, en, kp_sh, ki_sh, v) in enumerate(stimulus):
            u_fp = py_fp_outputs[cyc]
            u_lf = py_lf_outputs[cyc]
            if verilog_executed and cyc in verilog_outputs:
                u_v = verilog_outputs[cyc]
                status = "MATCH" if u_fp == u_v else "MISMATCH"
                if status == "MISMATCH":
                    mismatches += 1
                    if first_mismatch is None:
                        first_mismatch = (cyc, u_fp, u_v)
            else:
                u_v = "NOT_EXECUTED"
                status = "VERILOG_NOT_EXECUTED"
            writer.writerow([cyc, mode, seq, rst, en, kp_sh, ki_sh, v, u_fp, u_lf, u_v, status])

    lf_diff = sum(1 for a, b in zip(py_fp_outputs, py_lf_outputs) if a != b)
    print(f"Total stimulus cycles: {len(stimulus)}")
    print(f"Python Q14.12 vs ProgrammablePILoopFilter exact matches: {len(stimulus) - lf_diff}/{len(stimulus)} (0.5-LSB tie diffs: {lf_diff})")
    if verilog_executed:
        print(f"Verilog executed: {len(stimulus) - mismatches}/{len(stimulus)} matched, mismatches={mismatches}")
        if first_mismatch:
            print(f"First mismatch at cycle {first_mismatch[0]}: Python={first_mismatch[1]}, Verilog={first_mismatch[2]}")
    else:
        print(f"Verilog execution: FAILED/BLOCKED ({verilog_error_msg})")
    print(f"Saved comparison CSV: {csv_path}")


if __name__ == "__main__":
    main()
