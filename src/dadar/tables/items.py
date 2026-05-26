from dadar.orm import ORM


class Items(ORM):
    name = "items"
    fields = {
        "id": "INTEGER PRIMARY KEY AUTOINCREMENT",
        "title": "TEXT NOT NULL",
        "qty": "INTEGER NOT NULL DEFAULT 0",
    }
