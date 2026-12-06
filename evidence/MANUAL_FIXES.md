# Manual fixes made during development

Documented as the hackathon guide asks. Shipped evidence (`REPORT.md`, `harbor-results.json`, `mutation-results.json`, `logs/`) comes from runs made **after** these fixes.

| # | What happened | Fix | Re-run |
|---|---|---|---|
| 1 | First Harbor/mutation batch: the mutation stage reported 0 of 31 mutants killed. Cause: the container script read `$?` after a command substitution had reset it. | Captured the exit code into a variable first (`factory/factory.py`, `stage_mutate`). | Mutation stage re-run: 24 of 31 killed. |
| 2 | Harbor failed on `click-bytesize-type` on Windows: it read `instruction.md` with a legacy code page and choked on superscript characters. | Replaced non-ASCII characters in all instruction files with plain ASCII (`authoring/ascii_fix.py`), in both `specs/` and `tasks/`. | Harbor stage re-run for all five tasks: 10 of 10 as expected. |
| 3 | Authoring script (`authoring/author_solutions.py`) originally used `git reset --hard` on the reference clone. | Switched to one throwaway clone per feature (nothing is reset or deleted). | Patches regenerated. |
| 4 | Pipeline required click to be cloned by hand. | `factory.py check` now clones it automatically if missing. | n/a |

No task output (`instruction.md`, patches, tests, JSON lists) was hand-edited after the pipeline generated it, apart from fix 2, which was applied to the spec and package copies identically.
