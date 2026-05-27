import click

from dadar.cli.table import drop_cmd, list_cmd, new_cmd


@click.group("table")
def group() -> None:
    """Inspect, scaffold, and drop tables."""


group.add_command(list_cmd.cmd)
group.add_command(new_cmd.cmd)
group.add_command(drop_cmd.cmd)
