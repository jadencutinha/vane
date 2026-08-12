from __future__ import annotations

from typer.testing import CliRunner

from vane import __version__
from vane.cli import app

runner = CliRunner()


def test_help_lists_commands() -> None:
    result = runner.invoke(app, ["--help"])
    assert result.exit_code == 0
    for command in ("account", "orders", "positions", "clock", "order", "smoke"):
        assert command in result.stdout


def test_version_command() -> None:
    result = runner.invoke(app, ["version"])
    assert result.exit_code == 0
    assert __version__ in result.stdout
