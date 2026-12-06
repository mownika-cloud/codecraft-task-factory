# Add command aliases to `click.Group`

Users like short names for subcommands (`git co`, `pip i`). Today a Click group can only expose a command under the single name it was registered with. Add alias support to `click.Group`.

The repository is checked out in `/app`. Make the change in the library source under `/app/src/click`. Do not edit the existing tests.

## Required behaviour

Add `Group.add_alias(alias: str, name: str) -> None`.

- After `group.add_alias("i", "install")`, running `cli i` runs the `install` command exactly as `cli install` does. A command can have several aliases.
- Aliases are stored in a new dict attribute `Group.aliases` (alias name to command name), created for every group.
- Aliases must **not** appear in `list_commands()` or in the `--help` command listing; only the real commands do.
- `Group.get_command(ctx, name)` resolves an alias to the real command object, and still returns `None` for unknown names.
- `Group.resolve_command(...)` must report the **canonical** command name (`"install"`, not `"i"`) as the first item of its result when an alias was used.
- A registered command always wins over an alias of the same name, even if the command is added after the alias.
- Unknown names must still fail the usual way, with `No such command 'zzz'.`
- `add_alias` raises `ValueError` if `name` is not a registered command, or if `alias` is already a command name or an existing alias.
