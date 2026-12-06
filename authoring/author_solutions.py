"""Authoring helper: turns a feature definition into a solution.patch.

For each feature it resets the upstream checkout to the base commit, applies
the listed text edits, and records `git diff` as specs/<id>/solution.patch.
The pipeline (factory/) then consumes the spec directories.
"""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
UP = ROOT / "upstream-click"  # reference clone, never modified
WORK = ROOT / "authoring" / "work"  # one throwaway clone per feature
CUR = UP
SPECS = ROOT / "specs"


def sh(*args: str, cwd: Path | None = None) -> str:
    return subprocess.run(
        args, cwd=cwd or CUR, check=True, capture_output=True, text=True
    ).stdout


def edit(rel: str, old: str, new: str) -> None:
    p = CUR / rel
    text = p.read_text(encoding="utf-8")
    assert text.count(old) == 1, f"{rel}: anchor not unique/found: {old[:50]!r}"
    p.write_text(text.replace(old, new), encoding="utf-8", newline="\n")


TYPES_IMPORT_ANCHOR = "import os\nimport stat\n"
TYPES_INSERT_BEFORE = "class FileInfoDict(ParamTypeInfoDict):"
TYPES_CONST_ANCHOR = "UUID: t.Final[UUIDParameterType] = UUIDParameterType()\n"
INIT_ANCHOR = "from .types import UUID as UUID\n"


def feat_bytesize() -> None:
    edit("src/click/types.py", TYPES_IMPORT_ANCHOR, "import os\nimport re\nimport stat\n")
    edit(
        "src/click/types.py",
        TYPES_INSERT_BEFORE,
        '''class ByteSizeParamType(ParamType[int]):
    """Converts sizes like ``10MB`` or ``1.5GiB`` to an integer byte count."""

    name = "bytesize"

    _units: t.ClassVar[dict[str, int]] = {
        "b": 1,
        "kb": 1000,
        "mb": 1000**2,
        "gb": 1000**3,
        "tb": 1000**4,
        "kib": 1024,
        "mib": 1024**2,
        "gib": 1024**3,
        "tib": 1024**4,
    }

    def convert(
        self, value: int | str, param: Parameter | None, ctx: Context | None
    ) -> int:
        if isinstance(value, int) and not isinstance(value, bool):
            if value < 0:
                self.fail(
                    _("{value!r} is not a valid byte size.").format(value=value),
                    param,
                    ctx,
                )
            return value

        match = re.fullmatch(r"(\\d+)(?:\\.(\\d+))?\\s*([A-Za-z]*)", str(value).strip())
        factor = None
        if match is not None:
            factor = self._units.get(match.group(3).lower() or "b")

        if match is None or factor is None:
            self.fail(
                _("{value!r} is not a valid byte size.").format(value=value),
                param,
                ctx,
            )

        whole, fraction = match.group(1), match.group(2) or ""
        scaled = int(whole + fraction) * factor
        divisor = 10 ** len(fraction)

        if scaled % divisor:
            self.fail(
                _("{value!r} is not a whole number of bytes.").format(value=value),
                param,
                ctx,
            )

        return scaled // divisor

    def __repr__(self) -> str:
        return "BYTESIZE"


''' + TYPES_INSERT_BEFORE,
    )
    edit(
        "src/click/types.py",
        TYPES_CONST_ANCHOR,
        TYPES_CONST_ANCHOR + "\n#: A byte size parameter, e.g. ``10MB`` or ``1.5GiB``.\nBYTESIZE: t.Final[ByteSizeParamType] = ByteSizeParamType()\n",
    )
    edit("src/click/__init__.py", INIT_ANCHOR, INIT_ANCHOR + "from .types import BYTESIZE as BYTESIZE\n")


def feat_duration() -> None:
    edit("src/click/types.py", TYPES_IMPORT_ANCHOR, "import os\nimport re\nimport stat\n")
    edit(
        "src/click/types.py",
        TYPES_INSERT_BEFORE,
        '''class DurationParamType(ParamType[float]):
    """Converts durations like ``90``, ``45s`` or ``1h30m`` to float seconds."""

    name = "duration"

    # Unit sizes in milliseconds, so sums stay exact before the final division.
    _units_ms: t.ClassVar[dict[str, float]] = {
        "ms": 1.0,
        "s": 1000.0,
        "m": 60_000.0,
        "h": 3_600_000.0,
        "d": 86_400_000.0,
        "w": 604_800_000.0,
    }

    def convert(
        self, value: int | float | str, param: Parameter | None, ctx: Context | None
    ) -> float:
        if isinstance(value, (int, float)) and not isinstance(value, bool):
            if value < 0:
                self.fail(
                    _("{value!r} is not a valid duration.").format(value=value),
                    param,
                    ctx,
                )
            return float(value)

        text = str(value).strip().lower()

        # A bare number is a number of seconds.
        if re.fullmatch(r"\\d+(?:\\.\\d+)?", text):
            return float(text)

        parts = re.findall(r"(\\d+(?:\\.\\d+)?)(ms|s|m|h|d|w)", text)

        if not parts or "".join(number + unit for number, unit in parts) != text:
            self.fail(
                _("{value!r} is not a valid duration.").format(value=value),
                param,
                ctx,
            )

        units = [unit for _number, unit in parts]

        if len(set(units)) != len(units):
            self.fail(
                _("{value!r} repeats a unit.").format(value=value), param, ctx
            )

        total_ms = sum(float(number) * self._units_ms[unit] for number, unit in parts)
        return total_ms / 1000.0

    def __repr__(self) -> str:
        return "DURATION"


''' + TYPES_INSERT_BEFORE,
    )
    edit(
        "src/click/types.py",
        TYPES_CONST_ANCHOR,
        TYPES_CONST_ANCHOR + "\n#: A duration parameter, e.g. ``45s`` or ``1h30m``, in seconds.\nDURATION: t.Final[DurationParamType] = DurationParamType()\n",
    )
    edit("src/click/__init__.py", INIT_ANCHOR, INIT_ANCHOR + "from .types import DURATION as DURATION\n")


def feat_hexcolor() -> None:
    edit("src/click/types.py", TYPES_IMPORT_ANCHOR, "import os\nimport re\nimport stat\n")
    edit(
        "src/click/types.py",
        TYPES_INSERT_BEFORE,
        '''class HexColorParamType(ParamType[tuple[int, int, int]]):
    """Converts ``#rgb`` / ``#rrggbb`` colors to an ``(r, g, b)`` tuple."""

    name = "hexcolor"

    def convert(
        self,
        value: tuple[int, int, int] | str,
        param: Parameter | None,
        ctx: Context | None,
    ) -> tuple[int, int, int]:
        if isinstance(value, tuple):
            return value

        text = str(value).strip()

        if text.startswith("#"):
            text = text[1:]

        if not re.fullmatch(r"[0-9a-fA-F]{3}|[0-9a-fA-F]{6}", text):
            self.fail(
                _("{value!r} is not a valid hex color.").format(value=value),
                param,
                ctx,
            )

        if len(text) == 3:
            text = "".join(char * 2 for char in text)

        return int(text[0:2], 16), int(text[2:4], 16), int(text[4:6], 16)

    def __repr__(self) -> str:
        return "HEXCOLOR"


''' + TYPES_INSERT_BEFORE,
    )
    edit(
        "src/click/types.py",
        TYPES_CONST_ANCHOR,
        TYPES_CONST_ANCHOR + "\n#: A hex color parameter, converted to an ``(r, g, b)`` tuple.\nHEXCOLOR: t.Final[HexColorParamType] = HexColorParamType()\n",
    )
    edit("src/click/__init__.py", INIT_ANCHOR, INIT_ANCHOR + "from .types import HEXCOLOR as HEXCOLOR\n")


def feat_echo_json() -> None:
    edit(
        "src/click/utils.py",
        "def format_filename(",
        '''def echo_json(
    data: t.Any,
    file: t.IO[t.Any] | None = None,
    err: bool = False,
    indent: int | None = 2,
    sort_keys: bool = True,
    color: bool | None = None,
) -> None:
    """Serialize ``data`` as JSON and print it like :func:`echo`.

    Values JSON cannot represent natively are converted with ``str``,
    and non-ASCII characters are written as-is.
    """
    import json

    text = json.dumps(
        data, indent=indent, sort_keys=sort_keys, ensure_ascii=False, default=str
    )
    echo(text, file=file, err=err, color=color)


def format_filename(''',
    )
    edit("src/click/__init__.py", "from .utils import echo as echo\n", "from .utils import echo as echo\nfrom .utils import echo_json as echo_json\n")


def feat_aliases() -> None:
    edit(
        "src/click/core.py",
        "        #: The registered subcommands by their exported names.\n        self.commands = commands\n",
        "        #: The registered subcommands by their exported names.\n        self.commands = commands\n\n        #: Alternative names that resolve to a registered subcommand.\n        self.aliases: dict[str, str] = {}\n",
    )
    edit(
        "src/click/core.py",
        '''        return self.commands.get(cmd_name)

    def list_commands(self, ctx: Context) -> list[str]:
        """Returns a list of subcommand names in the order they should appear."""
        return sorted(self.commands)
''',
        '''        cmd = self.commands.get(cmd_name)

        if cmd is None and cmd_name in self.aliases:
            return self.commands.get(self.aliases[cmd_name])

        return cmd

    def add_alias(self, alias: str, name: str) -> None:
        """Make ``alias`` resolve to the registered subcommand ``name``.

        Aliases are not listed by :meth:`list_commands`. A registered
        command always wins over an alias of the same name.

        :raises ValueError: if ``name`` is not registered, or ``alias``
            is already a command name or an existing alias.
        """
        if name not in self.commands:
            raise ValueError(f"No command named {name!r} is registered.")

        if alias in self.commands or alias in self.aliases:
            raise ValueError(f"The name {alias!r} is already in use.")

        self.aliases[alias] = name

    def list_commands(self, ctx: Context) -> list[str]:
        """Returns a list of subcommand names in the order they should appear."""
        return sorted(self.commands)
''',
    )
    edit(
        "src/click/core.py",
        "        return cmd_name if cmd else None, cmd, args[1:]\n\n    def shell_complete(self, ctx: Context, incomplete: str) -> list[CompletionItem]:\n        \"\"\"Return a list of completions for the incomplete value. Looks\n        at the names of options, subcommands, and chained",
        "        if cmd is not None and cmd_name not in self.commands:\n            # Report the canonical name when an alias was used.\n            cmd_name = self.aliases.get(cmd_name, cmd_name)\n\n        return cmd_name if cmd else None, cmd, args[1:]\n\n    def shell_complete(self, ctx: Context, incomplete: str) -> list[CompletionItem]:\n        \"\"\"Return a list of completions for the incomplete value. Looks\n        at the names of options, subcommands, and chained",
    )


FEATURES = {
    "click-bytesize-type": feat_bytesize,
    "click-duration-type": feat_duration,
    "click-hexcolor-type": feat_hexcolor,
    "click-echo-json": feat_echo_json,
    "click-group-aliases": feat_aliases,
}


def main() -> None:
    global CUR
    base = sys.argv[1]
    WORK.mkdir(parents=True, exist_ok=True)
    for fid, fn in FEATURES.items():
        CUR = WORK / fid
        if not CUR.exists():
            sh("git", "clone", "-q", "--no-checkout", str(UP), str(CUR), cwd=ROOT)
        sh("git", "checkout", "-q", "--detach", base)
        fn()
        patch = sh("git", "diff", "--no-color")
        out = SPECS / fid
        out.mkdir(parents=True, exist_ok=True)
        (out / "solution.patch").write_text(patch, encoding="utf-8", newline="\n")
        print(f"{fid}: {len(patch.splitlines())} patch lines")


if __name__ == "__main__":
    main()
