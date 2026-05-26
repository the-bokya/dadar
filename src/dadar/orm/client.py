from dataclasses import dataclass
from typing import Any

import httpx


@dataclass
class ExecuteResult:
    last_insert_id: int | None
    rows_affected: int


class Client:
    """HTTP wrapper around one rqlite node's API."""

    def __init__(self, base_url: str, timeout: float = 5.0):
        self.base_url = base_url.rstrip("/")
        self._http = httpx.Client(base_url=self.base_url, timeout=timeout)

    def close(self) -> None:
        self._http.close()

    def execute(self, sql: str, params: list[Any] | None = None) -> ExecuteResult:
        body = [[sql, *(params or [])]]
        r = self._http.post("/db/execute", json=body, params={"timings": "false"})
        r.raise_for_status()
        result = r.json()["results"][0]
        if "error" in result:
            raise RqliteError(result["error"])
        return ExecuteResult(
            last_insert_id=result.get("last_insert_id"),
            rows_affected=result.get("rows_affected", 0),
        )

    def execute_many(self, statements: list[tuple[str, list[Any]]]) -> list[ExecuteResult]:
        body = [[sql, *params] for sql, params in statements]
        r = self._http.post("/db/execute", json=body, params={"transaction": "true"})
        r.raise_for_status()
        out = []
        for res in r.json()["results"]:
            if "error" in res:
                raise RqliteError(res["error"])
            out.append(ExecuteResult(
                last_insert_id=res.get("last_insert_id"),
                rows_affected=res.get("rows_affected", 0),
            ))
        return out

    def query(self, sql: str, params: list[Any] | None = None, level: str = "strong") -> list[dict]:
        body = [[sql, *(params or [])]]
        r = self._http.post(
            "/db/query",
            json=body,
            params={"level": level, "associative": "true"},
        )
        r.raise_for_status()
        result = r.json()["results"][0]
        if "error" in result:
            raise RqliteError(result["error"])
        return result.get("rows", [])

    def status(self) -> dict:
        r = self._http.get("/status")
        r.raise_for_status()
        return r.json()


class RqliteError(RuntimeError):
    pass
