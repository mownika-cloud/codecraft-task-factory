# Innodata submission form - ready-to-paste answers

**Challenges:** Coding Task Factory

**Prototype Brief** (max 1024 characters):

CodeCraft is an automated Coding Task Factory for Harbor 0.25. Given a pinned commit of pallets/click (8.5.1, full 40-char hash recorded in task.toml), it checks that each feature patch applies cleanly, builds a Docker environment, runs click's real test suite to derive fail_to_pass and pass_to_pass lists, and packages Harbor tasks (instruction.md, solution/, tests/, environment/, task.toml). It then runs Harbor's nop (0.0) and oracle (1.0) checks and mutation-tests each reference solution. Five distinct feature tasks are included: BYTESIZE type, DURATION type, HEXCOLOR type, echo_json, and Group command aliases. All 10 Harbor checks pass; 24 of 31 mutants were caught. Feature specs were authored with Claude and validated by the pipeline; the pipeline makes no model calls.

**Technology Stack being used** (max 1024 characters):

Python 3.14 (pipeline), Docker, Git, Harbor 0.25.0, pytest, pallets/click 8.5.1 as the base repository (BSD-3-Clause). Playwright, ffmpeg and edge-tts were used only to produce the demo video. Feature specs, reference solutions, tests and pipeline code were authored with Claude Sonnet 5.5 via Claude Code; the pipeline itself makes no model calls.

**GitHub Public Repository Link:**

https://github.com/mownika-cloud/codecraft-task-factory

**Demo Video Link:** (upload `demo/video/CodeCraft-demo.mp4` first, then paste its link here)

**Upload your solution deck (PDF, max 5 MB):** `deck/CodeCraft-deck.pdf` (188 KB)
