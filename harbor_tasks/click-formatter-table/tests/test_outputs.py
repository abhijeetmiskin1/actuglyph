import pytest
import click


def test_write_table_basic_and_indentation():
    fmt = click.HelpFormatter(indent_increment=2)
    with fmt.section("Metrics"):
        fmt.write_table(
            ["Name", "Score"],
            [("alpha", "10"), ("beta-long", "100")],
            align=["left", "right"],
        )
    out = fmt.getvalue()
    lines = out.splitlines()
    assert lines[0] == "Metrics:"
    assert lines[1] == "  Name       Score"
    assert lines[2] == "  ---------  -----"
    assert lines[3] == "  alpha         10"
    assert lines[4] == "  beta-long    100"


def test_write_table_no_separator():
    fmt = click.HelpFormatter()
    fmt.write_table(["A", "B"], [("1", "2")], header_separator=None)
    lines = fmt.getvalue().splitlines()
    assert len(lines) == 2
    assert lines[0] == "A  B"
    assert lines[1] == "1  2"


def test_write_table_center_alignment():
    fmt = click.HelpFormatter()
    fmt.write_table(["Col"], [("x",), ("12345",)], align=["center"], header_separator=None)
    lines = fmt.getvalue().splitlines()
    assert lines[0] == " Col"
    assert lines[1] == "  x"
    assert lines[2] == "12345"


def test_write_table_ansi_aware_widths():
    fmt = click.HelpFormatter()
    styled = click.style("ok", fg="green")
    fmt.write_table(["Status", "Value"], [(styled, "42")], header_separator=None)
    lines = fmt.getvalue().splitlines()
    assert click.unstyle(lines[1]) == "ok      42"


def test_write_table_validation_errors():
    fmt = click.HelpFormatter()
    with pytest.raises(ValueError):
        fmt.write_table([], [])
    with pytest.raises(ValueError):
        fmt.write_table(["A", "B"], [("only-one",)])
    with pytest.raises(ValueError):
        fmt.write_table(["A", "B"], [("1", "2")], align=["left"])
    with pytest.raises(ValueError):
        fmt.write_table(["A"], [("1",)], align=["justify"])
