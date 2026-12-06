import json
import pytest
import click
from click.testing import CliRunner


def test_result_json_parses_stdout():
    @click.command()
    def cli():
        click.echo("diagnostic", err=True)
        click.echo(json.dumps({"ok": True, "count": 3}))

    runner = CliRunner()
    res = runner.invoke(cli)
    assert res.assert_exit_code(0) is res
    assert res.json() == {"ok": True, "count": 3}


def test_result_json_invalid_raises_value_error_with_context():
    @click.command()
    def cli():
        click.echo("not-json-output")

    runner = CliRunner()
    res = runner.invoke(cli)
    with pytest.raises(ValueError) as exc_info:
        res.json()
    assert "not-json-output" in str(exc_info.value)


def test_result_lines_property():
    @click.command()
    def cli():
        click.echo("first")
        click.echo("second")

    runner = CliRunner()
    res = runner.invoke(cli)
    assert res.lines == ["first", "second"]


def test_result_assert_exit_code_failure_includes_diagnostics():
    @click.command()
    def cli():
        click.echo("bad input", err=True)
        raise click.ClickException("boom")

    runner = CliRunner()
    res = runner.invoke(cli)
    with pytest.raises(AssertionError) as exc_info:
        res.assert_exit_code(0)
    msg = str(exc_info.value)
    assert "Expected exit code 0" in msg
    assert "got 1" in msg
    assert "bad input" in msg


def test_result_assert_exit_code_non_zero_match_and_chaining():
    @click.command()
    def cli():
        click.echo('{"status": "err"}')
        raise SystemExit(2)

    runner = CliRunner()
    data = runner.invoke(cli).assert_exit_code(2).json()
    assert data == {"status": "err"}
