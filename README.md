# CodeCraft - Coding Task Factory (Innodata AI Hackathon, Track 1)

CodeCraft turns a real open-source repository into **validated, containerized feature-development tasks** in the Harbor 0.25 format. It targets `pallets/click` (Python) at the release commit `cf19179e8e2fd54c601378cec9e0d21bb12b6fb1` (click 8.5.1).

## What the pipeline automates

Run one command and each stage below happens with no manual edits to the outputs:

| Stage | What it does |
|---|---|
| `check` | Confirms the base is a full 40-char commit that exists upstream, and that every reference patch applies cleanly to it. |
| `env` | Builds a Docker image that fetches exactly that commit and installs click. |
| `derive` | Runs click's real test suite in Docker. The regression list (`pass_to_pass.json`) and the feature list (`fail_to_pass.json`) come from actual runs: the feature tests must all fail on the base and pass with the reference solution, and the reference solution must break no existing test. Any task failing this is rejected. |
| `package` | Writes the Harbor task folder: `instruction.md`, `solution/`, `tests/`, `environment/Dockerfile`, `task.toml` (with `base_commit`). |
| `harbor` | Runs Harbor's two required checks, `nop` (expect reward 0.0) and `oracle` (expect 1.0), on every task. |
| `mutate` | Mutation-tests each reference solution: single-line operator and constant changes are applied, and the feature tests must catch them. |

## The five generated tasks

All five are new feature work (no bug fixes), start from the same clean commit, and differ in behaviour, rules and interactions:

| Task | New behaviour | Area of click |
|---|---|---|
| `click-bytesize-type` | `click.BYTESIZE`: `10MB`, `1.5GiB` to integer bytes (decimal and binary units, whole-byte rule) | parameter types |
| `click-duration-type` | `click.DURATION`: `1h30m`, `250ms` to seconds (compound units, no repeated unit) | parameter types |
| `click-hexcolor-type` | `click.HEXCOLOR`: `#f80` / `#ff8800` to an `(r, g, b)` tuple | parameter types |
| `click-echo-json` | `click.echo_json(...)`: sorted/indented JSON through click's stream handling | output utilities |
| `click-group-aliases` | `Group.add_alias(...)`: alternative command names with canonical-name resolution and conflict rules | command resolution |

Evidence is in [`evidence/REPORT.md`](evidence/REPORT.md) (generated from the pipeline's own result files) and the pipeline-generated result files beside it (`harbor-results.json`, `mutation-results.json`). Raw Harbor logs are regenerated under `harbor-out/` when you run the pipeline.

## Requirements

- Docker running
- Git
- Python 3.10+ and Harbor: `pip install "harbor==0.25.*"` (the `harbor` command must be on PATH)

## Run it

```bash
python factory/factory.py all                  # clones click if needed, then check, build, derive, package, harbor, mutate
python factory/report.py                       # regenerates evidence/REPORT.md
```

Single stages: `python factory/factory.py <check|build|harbor|mutate> [--only <task-id>]`. Pre-generated packages are already in `tasks/`; validate any one with Harbor directly:

```bash
harbor run -p tasks/click-echo-json -a nop    -k 1 -o out --no-delete -y   # expect reward 0.0
harbor run -p tasks/click-echo-json -a oracle -k 1 -o out --no-delete -y   # expect reward 1.0
```

See [`TECHNICAL.md`](TECHNICAL.md) for design decisions, assumptions, reused components, models and the variation strategy; [`evidence/MANUAL_FIXES.md`](evidence/MANUAL_FIXES.md) lists every manual fix made during development; per-task verifier logs are in `evidence/logs/`.

## Task package layout

```
tasks/<id>/
  instruction.md          the only file the evaluated AI sees
  solution/solve.sh       applies solution/solution.patch (the reference implementation)
  tests/                  test_feature.py, run_tests.py, test.sh,
                          fail_to_pass.json, pass_to_pass.json (SWE-bench style)
  environment/Dockerfile  builds click at the recorded base commit
  task.toml               metadata incl. base_commit (full 40-char hash) and licence
```

Reward: 0.0 if any regression test fails, otherwise the share of feature tests that pass.

## Honest scope and limitations

- **Feature ideas, reference solutions and feature tests were authored with Claude (Claude Sonnet 5.5) and then committed as inputs under `specs/`.** The pipeline itself makes **no model calls**. It validates and packages whatever specs it is given and rejects any that fail validation. A model-driven "propose a feature" front stage is the natural extension, but it was not built; no API key was available during the hackathon window.
- `authoring/author_solutions.py` shows exactly how the reference patches were produced from the base commit.
- Only one repository (click) and one base commit were used. The pipeline's checks are repository-agnostic in design, but the Dockerfile template and test-id parsing are written for Python/pytest.
- No AI coding agents were evaluated against the tasks (no API key). Task difficulty labels are a size heuristic, not measured pass rates.
- Mutation testing uses simple single-line mutants; any survivors are listed in the report rather than hidden.
- Licensing: click is BSD-3-Clause (recorded in each `task.toml`). Generated features do not exist upstream at the base commit.

## Models and tools used

Claude Sonnet 5.5 (authoring the five feature specs, reference solutions, tests and the pipeline code, through Claude Code). Harbor 0.25.0, Docker, Git, pytest, Python 3.14 (host) / 3.12 (containers).

## Roadmap (not built yet)

Planned next steps, listed so the gaps above are clear. None of this is implemented or tested in this submission.

1. **Model-driven proposal stage:** an LLM reads a repository at a pinned commit and proposes feature specs; the existing check, derive, package, harbor and mutate stages then validate them unchanged.
2. **More repositories:** a per-language Dockerfile template and test-id parser so the same pipeline runs on repos beyond click.
3. **Agent evaluation:** run coding agents against the packaged tasks to replace the size heuristic with measured pass rates.
4. **Stricter tests:** tighten feature tests to kill the 7 surviving mutants listed in `evidence/REPORT.md`.
