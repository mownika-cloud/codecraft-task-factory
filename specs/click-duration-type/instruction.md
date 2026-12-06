# Add a `DURATION` parameter type to Click

Tools often take time limits such as `--timeout 90`, `--retry-after 1h30m` or `--poll 250ms`. Add a built-in Click parameter type so every tool does not have to write its own parser.

The repository is checked out in `/app`. Make the change in the library source under `/app/src/click`. Do not edit the existing tests.

## Required behaviour

Add a parameter type `DurationParamType` (its `name` is `"duration"`) and a ready-made instance exported as `click.DURATION`, next to `click.UUID`. It converts a value to a **float number of seconds**.

**Accepted text** (case-insensitive, surrounding whitespace ignored):
- A bare non-negative number (`"90"`, `"1.5"`) means seconds.
- One or more `<number><unit>` groups written together with no spaces, in any order, where the number may have a decimal part and the unit is one of:

| Unit | Seconds |
|---|---|
| `ms` | 0.001 |
| `s` | 1 |
| `m` | 60 |
| `h` | 3600 |
| `d` | 86400 |
| `w` | 604800 |

The groups are added together. Examples: `"45s"` -> `45.0`, `"250ms"` -> `0.25`, `"1h30m"` -> `5400.0`, `"1.5h"` -> `5400.0`, `"30s1m"` -> `90.0`, `"1d2h3m4s"` -> `93784.0`.

**Rules:**
- An `int` or `float` input is returned as a `float`; a negative one fails.
- Each unit may appear at most once. `"1h2h"` must fail with `click.BadParameter` and a message containing `repeats a unit`.
- Anything else must fail with `click.BadParameter` and a message containing `is not a valid duration`. That covers an empty string, `abc`, negative values (`-5`, `-1s`), an unknown unit (`1x`), a unit with no number (`h`), internal spaces (`1h 30m`, `5 s`), a trailing bare number (`1h30`) and a malformed number (`1..5s`).
- Use `self.fail(...)` so the usual `Error: Invalid value for ...` formatting appears in a command.
- Give the type a `repr` of `DURATION`.

Use it like any other type: `@click.option("--timeout", type=click.DURATION, default="30s")`. Defaults are converted too, so the default above gives `30.0`.
