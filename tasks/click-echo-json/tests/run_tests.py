"""Verifier: reward 0.0 if any regression test fails, else the share of the
feature (fail_to_pass) tests that pass. Test ids come from the JSON lists."""
import json
import re
import subprocess
import sys
from pathlib import Path

TESTS = Path("/tests")
LOGS = Path("/logs/verifier")


def run(args, cwd):
    proc = subprocess.run(
        [sys.executable, "-m", "pytest", *args, "-rA", "-q", "-p", "no:cacheprovider",
         "--no-header"],
        cwd=cwd, capture_output=True, text=True,
    )
    passed = set()
    for line in proc.stdout.splitlines():
        m = re.match(r"PASSED (.*)$", line)
        if m:
            passed.add(m.group(1))
    return passed, proc.stdout


def main():
    f2p = json.loads((TESTS / "fail_to_pass.json").read_text())
    p2p = json.loads((TESTS / "pass_to_pass.json").read_text())
    feat_passed, feat_out = run(["test_feature.py"], TESTS)
    reg_passed, reg_out = run(["tests"], "/app")
    broken = [t for t in p2p if t not in reg_passed]
    got = [t for t in f2p if t in feat_passed]
    reward = 0.0 if broken else (len(got) / len(f2p) if f2p else 0.0)
    LOGS.mkdir(parents=True, exist_ok=True)
    (LOGS / "reward.txt").write_text(str(reward))
    (LOGS / "details.json").write_text(json.dumps({
        "reward": reward, "feature_passed": len(got), "feature_total": len(f2p),
        "regressions": broken[:50], "regression_count": len(broken)}, indent=2))
    print(f"feature {len(got)}/{len(f2p)}, regressions {len(broken)}, reward {reward}")
    if broken:
        print("\n".join(broken[:20]))
    sys.exit(0)


main()
