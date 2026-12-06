import click
import pytest
from click.testing import CliRunner


def make_cli():
    @click.command()
    @click.argument("size", type=click.BYTESIZE)
    def cli(size):
        click.echo(repr(size))

    return cli


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("0", 0),
        ("512", 512),
        ("10B", 10),
        ("1KB", 1000),
        ("1kb", 1000),
        ("2MB", 2_000_000),
        ("3GB", 3_000_000_000),
        ("1TB", 1_000_000_000_000),
        ("1KiB", 1024),
        ("1mib", 1024**2),
        ("2GiB", 2 * 1024**3),
        ("1.5KiB", 1536),
        ("1.5 MB", 1_500_000),
        ("  7 kb  ", 7000),
    ],
)
def test_valid_sizes(text, expected):
    assert click.BYTESIZE.convert(text, None, None) == expected


def test_int_passthrough_and_name():
    assert click.BYTESIZE.convert(42, None, None) == 42
    assert click.BYTESIZE.name == "bytesize"


@pytest.mark.parametrize(
    "text", ["", "abc", "-1KB", "1.KB", "1XB", "1 2KB", "KB", "1.5B", "0.0001KB"]
)
def test_invalid_sizes(text):
    with pytest.raises(click.BadParameter):
        click.BYTESIZE.convert(text, None, None)


def test_negative_int_rejected():
    with pytest.raises(click.BadParameter):
        click.BYTESIZE.convert(-5, None, None)


def test_whole_byte_message():
    with pytest.raises(click.BadParameter, match="whole number of bytes"):
        click.BYTESIZE.convert("1.5B", None, None)


def test_in_command():
    runner = CliRunner()
    ok = runner.invoke(make_cli(), ["2KiB"])
    assert ok.exit_code == 0
    assert ok.output.strip() == "2048"
    bad = runner.invoke(make_cli(), ["lots"])
    assert bad.exit_code == 2
    assert "not a valid byte size" in bad.output
