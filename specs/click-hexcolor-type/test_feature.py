import click
import pytest
from click.testing import CliRunner


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("#000000", (0, 0, 0)),
        ("#ffffff", (255, 255, 255)),
        ("#FFFFFF", (255, 255, 255)),
        ("#ff8000", (255, 128, 0)),
        ("ff8000", (255, 128, 0)),
        ("#fff", (255, 255, 255)),
        ("#f80", (255, 136, 0)),
        ("abc", (170, 187, 204)),
        ("  #0A0b0C ", (10, 11, 12)),
    ],
)
def test_valid_colors(text, expected):
    assert click.HEXCOLOR.convert(text, None, None) == expected


def test_tuple_passthrough_and_name():
    assert click.HEXCOLOR.convert((1, 2, 3), None, None) == (1, 2, 3)
    assert click.HEXCOLOR.name == "hexcolor"


@pytest.mark.parametrize(
    "text",
    ["", "#", "#12", "#1234", "#12345", "#1234567", "#ggg", "red", "##fff", "0xffffff"],
)
def test_invalid_colors(text):
    with pytest.raises(click.BadParameter, match="not a valid hex color"):
        click.HEXCOLOR.convert(text, None, None)


def test_in_option_with_default():
    @click.command()
    @click.option("--color", type=click.HEXCOLOR, default="#336699")
    def cli(color):
        click.echo(str(color))

    runner = CliRunner()
    assert runner.invoke(cli, []).output.strip() == "(51, 102, 153)"
    assert runner.invoke(cli, ["--color", "#fff"]).output.strip() == "(255, 255, 255)"
    bad = runner.invoke(cli, ["--color", "blue"])
    assert bad.exit_code == 2
    assert "not a valid hex color" in bad.output
