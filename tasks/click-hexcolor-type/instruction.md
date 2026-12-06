# Add a `HEXCOLOR` parameter type to Click

Command-line tools that draw, theme or label things often take a colour such as `--color "#ff8000"`. Add a built-in Click parameter type that validates and converts hex colours so each tool does not need its own regular expression.

The repository is checked out in `/app`. Make the change in the library source under `/app/src/click`. Do not edit the existing tests.

## Required behaviour

Add a parameter type `HexColorParamType` (its `name` is `"hexcolor"`) and a ready-made instance exported as `click.HEXCOLOR`, next to `click.UUID`. It converts a value to a **tuple `(red, green, blue)` of three integers from 0 to 255**.

**Accepted text:**
- Six hex digits, with an optional leading `#`: `"#ff8000"` or `"ff8000"` -> `(255, 128, 0)`.
- Three hex digits (shorthand), with an optional leading `#`, where each digit is doubled: `"#f80"` -> `(255, 136, 0)`, `"abc"` -> `(170, 187, 204)`.
- Hex digits are case-insensitive, and surrounding whitespace is ignored (`"  #0A0b0C "` -> `(10, 11, 12)`).

**Rules:**
- A value that is already a `tuple` is returned unchanged (this is how defaults can be given).
- Anything else must fail with `click.BadParameter` and a message containing `is not a valid hex color`. That covers an empty string, a lone `#`, the wrong number of digits (2, 4, 5 or 7), non-hex characters (`#ggg`), colour names (`red`), a doubled hash (`##fff`) and a `0x` prefix.
- Use `self.fail(...)` so the usual `Error: Invalid value for ...` formatting appears in a command.
- Give the type a `repr` of `HEXCOLOR`.

Use it like any other type: `@click.option("--color", type=click.HEXCOLOR, default="#336699")`. The default above gives `(51, 102, 153)`.
