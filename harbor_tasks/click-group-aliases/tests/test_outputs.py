import pytest
import click
from click.testing import CliRunner


def test_group_command_decorator_aliases_invoke():
    @click.group()
    def cli():
        pass

    @cli.command(aliases=["d", "dep"])
    @click.argument("target")
    def deploy(target):
        """Deploy the application."""
        click.echo(f"deploying:{target}")

    runner = CliRunner()
    assert runner.invoke(cli, ["deploy", "prod"]).output.strip() == "deploying:prod"
    assert runner.invoke(cli, ["d", "prod"]).output.strip() == "deploying:prod"
    assert runner.invoke(cli, ["dep", "staging"]).output.strip() == "deploying:staging"


def test_group_add_command_aliases_and_list_commands_no_duplicates():
    cli = click.Group()

    @click.command()
    def status():
        """Show status."""
        click.echo("ok")

    cli.add_command(status, aliases=["st", "s"])
    ctx = click.Context(cli)
    assert cli.list_commands(ctx) == ["status"]
    assert cli.get_command(ctx, "st") is status
    assert cli.get_command(ctx, "s") is status


def test_group_help_displays_aliases():
    @click.group()
    def cli():
        pass

    @cli.command(aliases=["d", "dep"])
    def deploy():
        """Deploy app."""

    @cli.command()
    def check():
        """Run checks."""

    runner = CliRunner()
    res = runner.invoke(cli, ["--help"])
    assert res.exit_code == 0
    assert "deploy (d, dep)" in res.output
    assert "check (" not in res.output


def test_group_alias_collision_raises_value_error():
    cli = click.Group()

    @click.command()
    def build():
        pass

    @click.command()
    def bundle():
        pass

    cli.add_command(build, aliases=["b"])
    with pytest.raises(ValueError):
        cli.add_command(bundle, aliases=["b"])

    with pytest.raises(ValueError):
        cli.add_command(bundle, aliases=["build"])


def test_group_alias_empty_or_self_raises_value_error():
    cli = click.Group()

    @click.command()
    def run():
        pass

    with pytest.raises(ValueError):
        cli.add_command(run, aliases=[""])

    with pytest.raises(ValueError):
        cli.add_command(run, aliases=["run"])


def test_group_to_info_dict_exposes_command_aliases():
    @click.group()
    def cli():
        pass

    @cli.command(aliases=["co"])
    def checkout():
        pass

    ctx = click.Context(cli)
    info = cli.to_info_dict(ctx)
    assert info["command_aliases"] == {"co": "checkout"}
