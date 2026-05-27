from dadar.app import DadarApp

from widgets.routers import items_router
from widgets.tables import Items

app = DadarApp(tables=[Items], routers=[items_router])
