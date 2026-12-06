import datetime
import json
import pathlib

import click
from click.testing import CliRunner


def run(func):
    @click.command()
    def cli():
        func()

    return CliRunner().invoke(cli, [])


def test_default_is_sorted_and_indented():
    result = run(lambda: click.echo_json({"b": 1, "a": [1, 2]}))
    assert result.exit_code == 0
    assert result.output == '{\n  "a": [\n    1,\n    2\n  ],\n  "b": 1\n}\n'


def test_roundtrip():
    data = {"name": "x", "n": 3, "ok": True, "none": None, "nested": {"k": [1.5]}}
    result = run(lambda: click.echo_json(data))
    assert json.loads(result.output) == data


def test_compact_with_indent_none():
    result = run(lambda: click.echo_json({"b": 1, "a": 2}, indent=None))
    assert result.output == '{"a": 2, "b": 1}\n'


def test_sort_keys_false_keeps_order():
    result = run(
        lambda: click.echo_json({"b": 1, "a": 2}, indent=None, sort_keys=False)
    )
    assert result.output == '{"b": 1, "a": 2}\n'


def test_custom_indent():
    result = run(lambda: click.echo_json([1], indent=4))
    assert result.output == "[\n    1\n]\n"


def test_unserializable_values_use_str():
    when = datetime.date(2026, 12, 6)
    path = pathlib.PurePosixPath("/tmp/x")
    result = run(lambda: click.echo_json({"when": when, "path": path}, indent=None))
    assert result.output == '{"path": "/tmp/x", "when": "2026-12-06"}\n'


def test_non_ascii_written_as_is():
    result = run(lambda: click.echo_json({"name": "café ✓"}, indent=None))
    assert result.output == '{"name": "café ✓"}\n'


def test_err_stream():
    @click.command()
    def cli():
        click.echo_json({"a": 1}, indent=None, err=True)

    runner = CliRunner()
    result = runner.invoke(cli, [])
    assert result.stderr == '{"a": 1}\n'
    assert result.stdout == ""


def test_file_argument(tmp_path):
    target = tmp_path / "out.json"
    with open(target, "w", encoding="utf-8") as fh:
        click.echo_json({"z": 0}, file=fh, indent=None)
    assert target.read_text(encoding="utf-8") == '{"z": 0}\n'
