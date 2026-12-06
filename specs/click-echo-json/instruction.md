# Add `click.echo_json` to Click

Command-line tools often print machine-readable JSON, and each one rewrites the same `click.echo(json.dumps(...))` boilerplate, forgetting about output streams, non-ASCII text or values JSON cannot represent. Add a small helper to Click.

The repository is checked out in `/app`. Make the change in the library source under `/app/src/click`. Do not edit the existing tests.

## Required behaviour

Add a function `echo_json` and export it as `click.echo_json`, next to `click.echo`:

```python
echo_json(data, file=None, err=False, indent=2, sort_keys=True, color=None) -> None
```

It serialises `data` to JSON text and prints it with `click.echo`, so it goes through the same stream handling (`file`, `err`, `color`) and ends with exactly one trailing newline.

- The text is what `json.dumps(data, indent=indent, sort_keys=sort_keys, ensure_ascii=False, default=str)` returns:
  - By default keys are sorted and the output is indented by 2 spaces.
  - `indent=None` gives compact single-line output (with the normal `", "` and `": "` separators).
  - `sort_keys=False` keeps the original key order.
  - Values JSON cannot represent natively (for example `datetime.date` or a path object) are written as their `str()` value rather than raising an error.
  - Non-ASCII characters are written as they are, not as `\uXXXX` escapes.
- `err=True` writes to standard error instead of standard output, and nothing goes to standard output.
- `file=` writes to the given open file object.
- Importing Click must not become heavier: do not import `json` at module import time; import it inside the function.
