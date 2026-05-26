from dadar.orm.client import Client


def create_table(client: Client, name: str, fields: dict[str, str]) -> None:
    cols = ", ".join(f"{col} {ddl}" for col, ddl in fields.items())
    client.execute(f"CREATE TABLE IF NOT EXISTS {name} ({cols})")


def drop_table(client: Client, name: str) -> None:
    client.execute(f"DROP TABLE IF EXISTS {name}")
