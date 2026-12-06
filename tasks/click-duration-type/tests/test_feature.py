import click
import pytest
from click.testing import CliRunner


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("0", 0.0),
        ("90", 90.0),
        ("1.5", 1.5),
        ("45s", 45.0),
        ("250ms", 0.25),
        ("2m", 120.0),
        ("1h", 3600.0),
        ("1d", 86400.0),
        ("2w", 1209600.0),
        ("1h30m", 5400.0),
        ("1.5h", 5400.0),
        ("1m30s", 90.0),
        ("30s1m", 90.0),
        ("1d2h3m4s", 93784.0),
        ("1s500ms", 1.5),
        ("  10S ", 10.0),
        ("1H", 3600.0),
    ],
)
def test_valid_durations(text, expected):
    assert click.DURATION.convert(text, None, None) == pytest.approx(expected)


def test_numbers_and_name():
    assert click.DURATION.convert(3, None, None) == 3.0
    assert isinstance(click.DURATION.convert(3, None, None), float)
    assert click.DURATION.convert(2.5, None, None) == 2.5
    assert click.DURATION.name == "duration"


@pytest.mark.parametrize(
    "text", ["", "abc", "-5", "-1s", "1x", "h", "1h 30m", "1h30", "1..5s", "5 s"]
)
def test_invalid_durations(text):
    with pytest.raises(click.BadParameter, match="not a valid duration"):
        click.DURATION.convert(text, None, None)


@pytest.mark.parametrize("text", ["1h2h", "5s5s", "1m2m3s"])
def test_repeated_units_rejected(text):
    with pytest.raises(click.BadParameter, match="repeats a unit"):
        click.DURATION.convert(text, None, None)


def test_negative_number_rejected():
    with pytest.raises(click.BadParameter):
        click.DURATION.convert(-1, None, None)


def test_in_option():
    @click.command()
    @click.option("--timeout", type=click.DURATION, default="30s")
    def cli(timeout):
        click.echo(repr(timeout))

    runner = CliRunner()
    assert runner.invoke(cli, []).output.strip() == "30.0"
    assert runner.invoke(cli, ["--timeout", "1m30s"]).output.strip() == "90.0"
    bad = runner.invoke(cli, ["--timeout", "soon"])
    assert bad.exit_code == 2
    assert "not a valid duration" in bad.output
