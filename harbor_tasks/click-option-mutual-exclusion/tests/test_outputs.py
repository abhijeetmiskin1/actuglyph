import click
from click.testing import CliRunner


def test_mutually_exclusive_options_reject_both_from_cli():
    @click.command()
    @click.option("--json", "as_json", is_flag=True, mutually_exclusive_with=["as_yaml"])
    @click.option("--yaml", "as_yaml", is_flag=True, mutually_exclusive_with=["as_json"])
    def cli(as_json, as_yaml):
        click.echo(f"json={as_json},yaml={as_yaml}")

    runner = CliRunner()
    res = runner.invoke(cli, ["--json", "--yaml"])
    assert res.exit_code == 2
    assert "mutually exclusive" in res.output.lower()
    assert "--json" in res.output
    assert "--yaml" in res.output


def test_mutually_exclusive_options_allow_single_option():
    @click.command()
    @click.option("--json", "as_json", is_flag=True, mutually_exclusive_with=["as_yaml"])
    @click.option("--yaml", "as_yaml", is_flag=True, mutually_exclusive_with=["as_json"])
    def cli(as_json, as_yaml):
        click.echo(f"json={as_json},yaml={as_yaml}")

    runner = CliRunner()
    res1 = runner.invoke(cli, ["--json"])
    assert res1.exit_code == 0
    assert res1.output.strip() == "json=True,yaml=False"

    res2 = runner.invoke(cli, ["--yaml"])
    assert res2.exit_code == 0
    assert res2.output.strip() == "json=False,yaml=True"


def test_mutually_exclusive_ignores_defaults():
    @click.command()
    @click.option("--host", default="localhost", mutually_exclusive_with=["socket"])
    @click.option("--socket", default="/tmp/app.sock", mutually_exclusive_with=["host"])
    def cli(host, socket):
        click.echo(f"{host}|{socket}")

    runner = CliRunner()
    # Neither passed explicitly -> defaults must not conflict
    res0 = runner.invoke(cli, [])
    assert res0.exit_code == 0
    # Only one passed explicitly -> other is still from DEFAULT -> no conflict
    res1 = runner.invoke(cli, ["--host", "127.0.0.1"])
    assert res1.exit_code == 0
    assert res1.output.strip() == "127.0.0.1|/tmp/app.sock"
    # Both passed explicitly -> conflict
    res2 = runner.invoke(cli, ["--host", "127.0.0.1", "--socket", "/tmp/x.sock"])
    assert res2.exit_code == 2


def test_mutually_exclusive_detects_envvar_conflict():
    @click.command()
    @click.option("--token", envvar="APP_TOKEN", mutually_exclusive_with=["password"])
    @click.option("--password", envvar="APP_PASS", mutually_exclusive_with=["token"])
    def cli(token, password):
        click.echo("ok")

    runner = CliRunner()
    res = runner.invoke(cli, ["--password", "secret"], env={"APP_TOKEN": "tok123"})
    assert res.exit_code == 2
    assert "mutually exclusive" in res.output.lower()


def test_mutually_exclusive_unidirectional_declaration():
    @click.command()
    @click.option("--fast", is_flag=True, mutually_exclusive_with=["thorough"])
    @click.option("--thorough", is_flag=True)
    def cli(fast, thorough):
        click.echo("ok")

    runner = CliRunner()
    res = runner.invoke(cli, ["--fast", "--thorough"])
    assert res.exit_code == 2


def test_mutually_exclusive_to_info_dict():
    opt = click.Option(["--json"], is_flag=True, mutually_exclusive_with=["yaml"])
    info = opt.to_info_dict()
    assert info["mutually_exclusive_with"] == ["yaml"]
