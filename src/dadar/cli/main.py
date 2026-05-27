import click

from dadar.cli import (
    init_cmd,
    logs_cmd,
    run_cmd,
    shell_cmd,
    stage_cmd,
    status_cmd,
    stop_cmd,
    test_cmd,
)
from dadar.cli.table import group as table_group


@click.group()
def cli() -> None:
    """Dadar: FastAPI + rqlite, per-folder nodes."""


for mod in (init_cmd, run_cmd, status_cmd, shell_cmd, stop_cmd, logs_cmd, test_cmd, stage_cmd):
    cli.add_command(mod.cmd)
cli.add_command(table_group)


def main() -> None:
    cli()


if __name__ == "__main__":
    main()
