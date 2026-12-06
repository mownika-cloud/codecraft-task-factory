import click
import pytest
from click.testing import CliRunner


def make_group():
    @click.group()
    def cli():
        pass

    @cli.command()
    def install():
        click.echo("installing")

    @cli.command()
    def remove():
        click.echo("removing")

    return cli


def test_alias_invokes_command():
    cli = make_group()
    cli.add_alias("i", "install")
    result = CliRunner().invoke(cli, ["i"])
    assert result.exit_code == 0
    assert result.output == "installing\n"


def test_multiple_aliases_for_one_command():
    cli = make_group()
    cli.add_alias("i", "install")
    cli.add_alias("add", "install")
    runner = CliRunner()
    assert runner.invoke(cli, ["add"]).output == "installing\n"
    assert runner.invoke(cli, ["i"]).output == "installing\n"


def test_aliases_not_listed():
    cli = make_group()
    cli.add_alias("i", "install")
    ctx = click.Context(cli)
    assert cli.list_commands(ctx) == ["install", "remove"]
    help_text = CliRunner().invoke(cli, ["--help"]).output
    assert "install" in help_text
    assert "\n  i " not in help_text


def test_get_command_resolves_alias():
    cli = make_group()
    cli.add_alias("rm", "remove")
    ctx = click.Context(cli)
    assert cli.get_command(ctx, "rm") is cli.commands["remove"]
    assert cli.get_command(ctx, "nope") is None


def test_canonical_name_reported():
    cli = make_group()
    cli.add_alias("i", "install")
    ctx = click.Context(cli)
    name, cmd, rest = cli.resolve_command(ctx, ["i", "--x"])
    assert name == "install"
    assert cmd is cli.commands["install"]
    assert rest == ["--x"]


def test_unknown_name_still_errors():
    cli = make_group()
    cli.add_alias("i", "install")
    result = CliRunner().invoke(cli, ["zzz"])
    assert result.exit_code == 2
    assert "No such command 'zzz'" in result.output


def test_add_alias_validation():
    cli = make_group()
    with pytest.raises(ValueError):
        cli.add_alias("x", "missing")
    with pytest.raises(ValueError):
        cli.add_alias("remove", "install")
    cli.add_alias("i", "install")
    with pytest.raises(ValueError):
        cli.add_alias("i", "remove")


def test_real_command_beats_alias_added_later():
    cli = make_group()
    cli.add_alias("up", "install")

    @cli.command()
    def up():
        click.echo("up!")

    result = CliRunner().invoke(cli, ["up"])
    assert result.output == "up!\n"
    assert CliRunner().invoke(cli, ["remove"]).output == "removing\n"
