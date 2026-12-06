import pytest
import click
from click.testing import CliRunner


def test_choice_alias_converts_to_canonical_value():
    @click.command()
    @click.option(
        "--answer",
        type=click.Choice(["yes", "no", "maybe"], aliases={"y": "yes", "n": "no"}),
    )
    def cli(answer):
        click.echo(f"answer={answer}")

    runner = CliRunner()
    assert runner.invoke(cli, ["--answer", "y"]).output.strip() == "answer=yes"
    assert runner.invoke(cli, ["--answer", "n"]).output.strip() == "answer=no"
    assert runner.invoke(cli, ["--answer", "maybe"]).output.strip() == "answer=maybe"


def test_choice_alias_case_insensitive():
    c = click.Choice(
        ["production", "staging"],
        case_sensitive=False,
        aliases={"prod": "production", "stg": "staging"},
    )
    assert c.convert("PROD", None, None) == "production"
    assert c.convert("StG", None, None) == "staging"


def test_choice_alias_case_sensitive_rejects_wrong_case():
    c = click.Choice(
        ["production", "staging"],
        case_sensitive=True,
        aliases={"prod": "production"},
    )
    assert c.convert("prod", None, None) == "production"
    with pytest.raises(click.BadParameter):
        c.convert("PROD", None, None)


def test_choice_alias_invalid_target_raises_value_error():
    with pytest.raises(ValueError):
        click.Choice(["yes", "no"], aliases={"m": "maybe"})


def test_choice_alias_empty_key_raises_value_error():
    with pytest.raises(ValueError):
        click.Choice(["yes", "no"], aliases={"": "yes"})


def test_choice_alias_to_info_dict():
    c = click.Choice(["yes", "no"], aliases={"y": "yes"})
    info = c.to_info_dict()
    assert info["aliases"] == {"y": "yes"}
    assert info["choices"] == ("yes", "no")


def test_choice_alias_shell_complete():
    c = click.Choice(["production", "staging"], aliases={"prod": "production", "stg": "staging"})
    cmd = click.Command("cli", params=[click.Option(["--env"], type=c)])
    ctx = click.Context(cmd)
    values = [item.value for item in c.shell_complete(ctx, cmd.params[0], "p")]
    assert "production" in values
    assert "prod" in values
    assert "staging" not in values
