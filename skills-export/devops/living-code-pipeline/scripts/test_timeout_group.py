#!/usr/bin/env python3
"""Probe: a slot timeout must actually stop the model call.

`subprocess.run(..., capture_output=True)` kills only the direct child; the agent's grandchildren
inherit the stdout pipe, so `communicate()` blocks until they exit — the slot then outlives its
own budget and the scheduler kills it later, losing report/commit/delivery.

Correct pattern: separate session (`start_new_session=True`), SIGKILL to the whole process group
on timeout, output to temp files instead of pipes.

Run:  python3 test_timeout_group.py
"""
import os
import signal
import subprocess
import sys
import tempfile
import time


def run_group_timeout(cmd, child_timeout):
    out_f = tempfile.TemporaryFile("w+", encoding="utf-8", errors="replace")
    err_f = tempfile.TemporaryFile("w+", encoding="utf-8", errors="replace")
    try:
        proc = subprocess.Popen(cmd, stdout=out_f, stderr=err_f, text=True,
                                start_new_session=True)
        try:
            proc.wait(timeout=child_timeout)
        except subprocess.TimeoutExpired:
            try:
                os.killpg(os.getpgid(proc.pid), signal.SIGKILL)
            except (ProcessLookupError, PermissionError, OSError):
                try:
                    proc.kill()
                except Exception:
                    pass
            try:
                proc.wait(timeout=30)
            except subprocess.TimeoutExpired:
                pass
            out_f.seek(0); err_f.seek(0)
            return subprocess.CompletedProcess(cmd, 124, out_f.read(),
                                               f"TIMEOUT after {child_timeout}s — group killed")
        out_f.seek(0); err_f.seek(0)
        return subprocess.CompletedProcess(cmd, proc.returncode, out_f.read(), err_f.read())
    finally:
        for fh in (out_f, err_f):
            try:
                fh.close()
            except Exception:
                pass


def survivors(pattern: str) -> int:
    # bracket trick: the pattern text itself must not match the regex
    safe = pattern.replace(" ", "[ ]", 1)
    out = os.popen(f"pgrep -f '{safe}' | wc -l").read().strip()
    return int(out or 0)


def main() -> int:
    failures = []
    cmd = ["/bin/bash", "-c", "sleep 600 & sleep 600"]  # grandchild holds the stdout pipe
    t0 = time.time()
    r = run_group_timeout(cmd, 5)
    dt = time.time() - t0
    print(f"local implementation: rc={r.returncode} elapsed={dt:.1f}s")
    if r.returncode != 124:
        failures.append(f"expected rc=124, got {r.returncode}")
    if dt > 20:
        failures.append(f"timeout not enforced: waited {dt:.1f}s")
    left = survivors("sleep 600")
    print(f"surviving grandchildren: {left}")
    if left:
        failures.append(f"{left} grandchildren survived SIGKILL")

    # if the protocol engine is present, probe its helper too
    engine = "/home/thomas/LivingCode/orchestration/scripts/living_code_agent_wrapper.py"
    if os.path.exists(engine):
        sys.path.insert(0, os.path.dirname(engine))
        try:
            from living_code_agent_wrapper import _run_group_timeout
            t1 = time.time()
            r2 = _run_group_timeout(cmd, 5)
            dt2 = time.time() - t1
            print(f"engine helper: rc={r2.returncode} elapsed={dt2:.1f}s")
            if r2.returncode != 124 or dt2 > 20:
                failures.append(f"engine helper misbehaves: rc={r2.returncode} in {dt2:.1f}s")
        except Exception as exc:
            print(f"engine helper not probed: {type(exc).__name__}: {exc}")

    if failures:
        print("FAIL: " + "; ".join(failures))
        return 1
    print("PASS: timeout enforced, process group killed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
