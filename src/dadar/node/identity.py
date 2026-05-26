import uuid
from pathlib import Path


def read_or_mint(folder: Path) -> str:
    path = folder / ".node_id"
    if path.exists():
        return path.read_text().strip()
    node_id = str(uuid.uuid4())
    folder.mkdir(parents=True, exist_ok=True)
    path.write_text(node_id + "\n")
    return node_id


def read(folder: Path) -> str | None:
    path = folder / ".node_id"
    return path.read_text().strip() if path.exists() else None
