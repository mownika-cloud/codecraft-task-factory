#!/usr/bin/env python3
"""CodeCraft task factory for Harbor 0.25.

Turns feature specs (specs/<id>/{instruction.md,solution.patch,test_feature.py})
into validated Harbor task packages (tasks/<id>/...) for a chosen base commit
of pallets/click.

Stages (all automatic, nothing is hand-edited afterwards):
  1. check    - base commit is a full 40-char hash that exists upstream, every
                solution patch applies cleanly, and the feature is absent upstream.
  2. env      - build the Docker image for the base commit.
  3. derive   - run the real test suites in Docker to compute
                fail_to_pass.json / pass_to_pass.json (never written by hand).
  4. package  - write instruction.md, solution/, tests/, environment/, task.toml.
  5. harbor   - run Harbor's nop (expect 0.0) and oracle (expect 1.0) checks.
  6. mutate   - mutation-test the reference solution against the feature tests.

Usage:  python factory/factory.py <stage|all> [--base <40-char-sha>] [--only <id>]
"""
from __future__ import annotations

import argparse
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SPECS = ROOT / "specs"
TASKS = ROOT / "tasks"
EVIDENCE = ROOT / "evidence"
UPSTREAM = ROOT / "upstream-click"
REPO_URL = "https://github.com/pallets/click.git"
DEFAULT_BASE = "cf19179e8e2fd54c601378cec9e0d21bb12b6fb1"  # click 8.5.1 release
IMAGE = "codecraft-click-base"

DOCKERFILE = """\
FROM python:3.12-slim
RUN apt-get update \\
 && apt-get install -y --no-install-recommends git ca-certificates \\
 && rm -rf /var/lib/apt/lists/*
WORKDIR /app
RUN git init -q . \\
 && git remote add origin {repo} \\
 && git fetch -q --depth 1 origin {sha} \\
 && git checkout -q FETCH_HEAD
RUN pip install --no-cache-dir -e . pytest
ENV PYTHONDONTWRITEBYTECODE=1
"""

TASK_TOML = """\
schema_version = "1.4"
artifacts = []

[task]
name = "codecraft/{fid}"
version = "1.0.0"
description = "{title}"
authors = []
keywords = ["feature-development", "python", "click"]

[metadata]
repository = "{repo}"
base_commit = "{sha}"
repository_license = "BSD-3-Clause"
base_release = "click 8.5.1"
task_type = "feature"
difficulty = "{difficulty}"
fail_to_pass_count = {f2p}
pass_to_pass_count = {p2p}

[verifier]
timeout_sec = 900.0
environment_mode = "shared"
collect = []

[verifier.env]

[agent]
timeout_sec = 1800.0

[environment]
network_mode = "public"
build_timeout_sec = 900.0
os = "linux"
mcp_servers = []

[environment.env]

[solution.env]
"""

SOLVE_SH = """\
#!/bin/bash
set -euo pipefail
cd /app
git apply /solution/solution.patch
"""

TEST_SH = """\
#!/bin/bash
# Runs from /app. Writes the reward to /logs/verifier/reward.txt.
mkdir -p /logs/verifier
python /tests/run_tests.py
"""

RUN_TESTS = '''\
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
        print("\\n".join(broken[:20]))
    sys.exit(0)


main()
'''


def run(cmd, **kw):
    kw.setdefault("check", True)
    kw.setdefault("text", True)
    kw.setdefault("capture_output", True)
    kw.setdefault("encoding", "utf-8")
    kw.setdefault("errors", "replace")
    return subprocess.run(cmd, **kw)


def spec_ids(only: str | None):
    ids = sorted(p.name for p in SPECS.iterdir() if (p / "solution.patch").exists())
    return [i for i in ids if only in (None, i)]


def title_of(fid: str) -> str:
    first = (SPECS / fid / "instruction.md").read_text(encoding="utf-8").splitlines()[0]
    return first.lstrip("# ").strip().replace('"', "'")


def log(msg: str) -> None:
    print(f"[factory] {msg}", flush=True)


# ---------------------------------------------------------------- stage 1
def stage_check(base: str, ids) -> None:
    assert re.fullmatch(r"[0-9a-f]{40}", base), "base commit must be a full 40-char sha"
    if not UPSTREAM.exists():
        log(f"cloning {REPO_URL} into {UPSTREAM.name}/ ...")
        run(["git", "clone", "-q", REPO_URL, str(UPSTREAM)])
    run(["git", "cat-file", "-e", f"{base}^{{commit}}"], cwd=UPSTREAM)
    run(["git", "checkout", "-q", "--detach", base], cwd=UPSTREAM)
    for fid in ids:
        patch = SPECS / fid / "solution.patch"
        run(["git", "apply", "--check", str(patch)], cwd=UPSTREAM)
        log(f"check ok: {fid} patch applies cleanly at {base[:10]}")


# ---------------------------------------------------------------- stage 2
def stage_env(base: str) -> Path:
    env_dir = ROOT / "build" / "env"
    env_dir.mkdir(parents=True, exist_ok=True)
    (env_dir / "Dockerfile").write_text(
        DOCKERFILE.format(repo=REPO_URL, sha=base), encoding="utf-8", newline="\n"
    )
    log("building Docker image (first build downloads python + clones click)...")
    run(["docker", "build", "-q", "-t", IMAGE, str(env_dir)])
    return env_dir


def docker_run(script: str, mounts: dict[Path, str]) -> str:
    cmd = ["docker", "run", "--rm"]
    for host, target in mounts.items():
        cmd += ["-v", f"{host}:{target}:ro"]
    cmd += [IMAGE, "bash", "-c", script]
    proc = run(cmd, check=False)
    return proc.stdout + proc.stderr


def passed_ids(output: str) -> list[str]:
    return [m.group(1) for m in re.finditer(r"^PASSED (.*)$", output, re.M)]


PYTEST = "python -m pytest -rA -q -p no:cacheprovider --no-header"


# ---------------------------------------------------------------- stage 3
def stage_derive(ids) -> dict[str, dict]:
    log("running click's own suite in Docker to find the regression-test list...")
    base_out = docker_run(f"cd /app && {PYTEST} tests", {})
    p2p_all = passed_ids(base_out)
    log(f"baseline: {len(p2p_all)} existing tests pass")
    (EVIDENCE).mkdir(exist_ok=True)
    (EVIDENCE / "baseline-suite.txt").write_text(
        "\n".join(base_out.splitlines()[-5:]), encoding="utf-8")
    derived = {}
    for fid in ids:
        spec = SPECS / fid
        mounts = {spec: "/spec"}
        before = docker_run(f"mkdir -p /t && cp /spec/test_feature.py /t/ && cd /t && {PYTEST} test_feature.py", mounts)
        after = docker_run(
            f"cd /app && git apply /spec/solution.patch && mkdir -p /t && cp /spec/test_feature.py /t/ "
            f"&& cd /t && {PYTEST} test_feature.py && cd /app && {PYTEST} tests", mounts)
        feat_before = [i for i in passed_ids(before)]
        after_ids = passed_ids(after)
        feat_after = [i for i in after_ids if i.startswith("test_feature.py")]
        reg_after = set(i for i in after_ids if i.startswith("tests/"))
        assert not feat_before, f"{fid}: feature tests already pass at baseline: {feat_before[:3]}"
        assert feat_after, f"{fid}: no feature test passes with the reference solution"
        p2p = [i for i in p2p_all if i in reg_after]
        lost = [i for i in p2p_all if i not in reg_after]
        assert not lost, f"{fid}: reference solution breaks existing tests: {lost[:3]}"
        derived[fid] = {"f2p": sorted(feat_after), "p2p": sorted(p2p)}
        log(f"derive ok: {fid}: {len(feat_after)} fail_to_pass, {len(p2p)} pass_to_pass")
    return derived


# ---------------------------------------------------------------- stage 4
def stage_package(base: str, ids, derived) -> None:
    for fid in ids:
        spec, out = SPECS / fid, TASKS / fid
        for d in ("environment", "solution", "tests"):
            (out / d).mkdir(parents=True, exist_ok=True)
        w = lambda p, s: (out / p).write_text(s, encoding="utf-8", newline="\n")
        w("instruction.md", (spec / "instruction.md").read_text(encoding="utf-8"))
        w("environment/Dockerfile", DOCKERFILE.format(repo=REPO_URL, sha=base))
        w("solution/solve.sh", SOLVE_SH)
        shutil.copyfile(spec / "solution.patch", out / "solution" / "solution.patch")
        shutil.copyfile(spec / "test_feature.py", out / "tests" / "test_feature.py")
        w("tests/test.sh", TEST_SH)
        w("tests/run_tests.py", RUN_TESTS)
        d = derived[fid]
        w("tests/fail_to_pass.json", json.dumps(d["f2p"], indent=2) + "\n")
        w("tests/pass_to_pass.json", json.dumps(d["p2p"], indent=2) + "\n")
        patch_lines = (spec / "solution.patch").read_text(encoding="utf-8").count("\n+")
        difficulty = "easy" if patch_lines < 60 else "medium"
        w("task.toml", TASK_TOML.format(
            fid=fid, title=title_of(fid), repo=REPO_URL.removesuffix(".git"), sha=base,
            difficulty=difficulty, f2p=len(d["f2p"]), p2p=len(d["p2p"])))
        log(f"packaged: tasks/{fid}")


# ---------------------------------------------------------------- stage 5
def harbor_exe() -> str:
    return shutil.which("harbor") or str(
        Path(sys.executable).parent / ("harbor.exe" if sys.platform == "win32" else "harbor"))


def stage_harbor(ids) -> dict:
    results = {}
    for fid in ids:
        for agent, expected in (("nop", 0.0), ("oracle", 1.0)):
            out = ROOT / "harbor-out" / fid / agent
            out.mkdir(parents=True, exist_ok=True)
            log(f"harbor run {agent}: {fid}")
            proc = run([harbor_exe(), "run", "-p", str(TASKS / fid), "-a", agent, "-k", "1",
                        "-o", str(out), "--no-delete", "-y"], check=False,
                       env={**__import__("os").environ, "PYTHONIOENCODING": "utf-8"})
            (out / "harbor.log").write_text(proc.stdout + proc.stderr, encoding="utf-8")
            reward = None
            for p in out.rglob("reward.txt"):
                reward = float(p.read_text().strip())
            ok = reward == expected
            results[f"{fid}:{agent}"] = {"reward": reward, "expected": expected, "ok": ok}
            log(f"  -> reward {reward} (expected {expected}) {'OK' if ok else 'FAIL'}")
    EVIDENCE.mkdir(exist_ok=True)
    (EVIDENCE / "harbor-results.json").write_text(json.dumps(results, indent=2), encoding="utf-8")
    return results


# ---------------------------------------------------------------- stage 6
MUTATIONS = [
    (r"==", "!="), (r"!=", "=="), (r" < ", " <= "), (r" > ", " >= "), (r" <= ", " < "),
    (r" and ", " or "), (r" or ", " and "), (r"\bTrue\b", "False"), (r"\bFalse\b", "True"),
    (r"\bnot ", ""), (r"\+ 1\b", "+ 2"), (r"\b1000\b", "999"), (r"\b1024\b", "1000"),
    (r"\[0-9a-fA-F\]\{3\}\|", ""), (r"\.lower\(\)", ""), (r"\.strip\(\)", ""),
    (r"\*\* ", "* "), (r"return int\(", "return float("),
]


def make_mutants(patch: str, limit: int = 14):
    lines = patch.split("\n")
    mutants = []
    in_doc = False
    for idx, line in enumerate(lines):
        if not line.startswith("+") or line.startswith("+++"):
            continue
        body = line[1:]
        if body.count('"""') % 2 == 1:
            in_doc = not in_doc
            continue
        s = body.strip()
        if in_doc or not s or s.startswith("#") or s.startswith('"') or s.startswith("from ") or s.startswith("import "):
            continue
        for pat, rep in MUTATIONS:
            if re.search(pat, body):
                new = re.sub(pat, rep, body, count=1)
                if new != body:
                    mutated = lines.copy()
                    mutated[idx] = "+" + new
                    mutants.append((f"L{idx}:{pat}->{rep!r}".replace("\\", ""), "\n".join(mutated)))
                    break
    step = max(1, len(mutants) // limit)
    return mutants[::step][:limit]


def stage_mutate(ids) -> dict:
    summary = {}
    for fid in ids:
        spec = SPECS / fid
        mdir = ROOT / "build" / "mutants" / fid
        mdir.mkdir(parents=True, exist_ok=True)
        mutants = make_mutants((spec / "solution.patch").read_text(encoding="utf-8"))
        names = []
        for n, (label, text) in enumerate(mutants):
            (mdir / f"m{n:02d}.patch").write_text(text, encoding="utf-8", newline="\n")
            names.append(label)
        script = (
            "mkdir -p /t && cp /spec/test_feature.py /t/ && cd /app && "
            "for p in /mut/*.patch; do git checkout -q -- . ; "
            "if git apply \"$p\" 2>/dev/null; then "
            "(cd /t && python -m pytest test_feature.py -q -p no:cacheprovider --no-header -x >/dev/null 2>&1); "
            "rc=$?; echo \"RESULT $(basename $p) $rc\"; else echo \"RESULT $(basename $p) APPLYFAIL\"; fi; done"
        )
        out = docker_run(script, {spec: "/spec", mdir: "/mut"})
        killed = survived = 0
        rows = []
        for m in re.finditer(r"RESULT (m\d+)\.patch (\S+)", out):
            idx = int(m.group(1)[1:])
            code = m.group(2)
            if code == "APPLYFAIL":
                continue
            status = "killed" if code != "0" else "SURVIVED"
            killed += status == "killed"
            survived += status == "SURVIVED"
            rows.append({"mutant": names[idx], "status": status})
        summary[fid] = {"mutants": killed + survived, "killed": killed, "survived": survived, "detail": rows}
        log(f"mutation: {fid}: {killed}/{killed + survived} mutants killed")
    EVIDENCE.mkdir(exist_ok=True)
    (EVIDENCE / "mutation-results.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    return summary


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("stage", choices=["check", "build", "harbor", "mutate", "all"])
    ap.add_argument("--base", default=DEFAULT_BASE)
    ap.add_argument("--only")
    a = ap.parse_args()
    ids = spec_ids(a.only)
    if a.stage in ("check", "build", "all"):
        stage_check(a.base, ids)
    if a.stage in ("build", "all"):
        stage_env(a.base)
        derived = stage_derive(ids)
        stage_package(a.base, ids, derived)
    if a.stage in ("harbor", "all"):
        res = stage_harbor(ids)
        if not all(r["ok"] for r in res.values()):
            log("some Harbor checks FAILED - see evidence/harbor-results.json")
    if a.stage in ("mutate", "all"):
        stage_mutate(ids)


if __name__ == "__main__":
    main()
