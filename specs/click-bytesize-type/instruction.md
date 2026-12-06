# Add a `BYTESIZE` parameter type to Click

Click can already parse integers, floats, booleans, UUIDs and dates, but command-line tools that take a size (`--max-upload 10MB`, `--cache 1.5GiB`) have to write their own parser. Add a built-in parameter type for this.

The repository is checked out in `/app`. Make the change in the library source under `/app/src/click`. Do not edit the existing tests.

## Required behaviour

Add a parameter type `ByteSizeParamType` (its `name` is `"bytesize"`) and a ready-made instance exported as `click.BYTESIZE`, next to `click.UUID`. It converts a value to an **integer number of bytes**.

**Accepted text:** a non-negative number (digits, optionally with a decimal part such as `1.5`), then optionally whitespace, then an optional unit. Surrounding whitespace is ignored. Units are case-insensitive:

| Unit | Bytes |
|---|---|
| (none) or `B` | 1 |
| `KB`, `MB`, `GB`, `TB` | 1000, 1000^2, 1000^3, 1000^4 |
| `KiB`, `MiB`, `GiB`, `TiB` | 1024, 1024^2, 1024^3, 1024^4 |

Examples: `"512"` -> `512`, `"1kb"` -> `1000`, `"1KiB"` -> `1024`, `"1.5KiB"` -> `1536`, `"1.5 MB"` -> `1500000`.

**Rules:**
- A value that is already an `int` is returned unchanged, unless it is negative (then it fails).
- The result must be a whole number of bytes. `"1.5B"` or `"0.0001KB"` must fail with a message containing `whole number of bytes`.
- Anything else must fail with `click.BadParameter` and a message containing `is not a valid byte size`. That covers an empty string, `abc`, a negative number, an unknown unit such as `XB`, a number with no digits after the decimal point (`1.KB`), a unit with no number (`KB`), and stray text inside the number (`1 2KB`).
- Use `self.fail(...)` so the usual `Error: Invalid value for ...` formatting appears when the type is used in a command.
- Give the type a `repr` of `BYTESIZE`.

Use it like any other type: `@click.argument("size", type=click.BYTESIZE)`.
