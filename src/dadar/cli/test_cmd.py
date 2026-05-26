import os
import sys

import click


@click.command("test")
@click.argument("pytest_args", nargs=-1, type=click.UNPROCESSED)
def cmd(pytest_args) -> None:
    """Run the test suite (pytest). Extra args are forwarded."""
    os.execvp(sys.executable, [sys.executable, "-m", "pytest", *pytest_args])
