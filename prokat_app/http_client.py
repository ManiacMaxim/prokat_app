"""HTTP client used by console and GUI applications."""

from __future__ import annotations

import json
from typing import Any
from urllib.error import HTTPError
from urllib.parse import urlencode
from urllib.request import Request, urlopen


class APIClient:
    def __init__(self, base_url: str = "http://127.0.0.1:8080") -> None:
        self.base_url = base_url.rstrip("/")
        self.token: str | None = None

    def login(self, username: str, password: str) -> dict[str, Any]:
        payload = self.request("POST", "/login", {"username": username, "password": password}, auth=False)
        self.token = payload["token"]
        return payload

    def list(self, resource: str, mode: str = "sql", **filters: Any) -> list[dict[str, Any]]:
        return self.request("GET", f"/{resource}", query={"mode": mode, **filters})

    def create(self, resource: str, data: dict[str, Any], mode: str = "sql") -> dict[str, Any]:
        return self.request("POST", f"/{resource}", data, query={"mode": mode})

    def update(self, resource: str, item_id: int, data: dict[str, Any], mode: str = "sql") -> dict[str, Any]:
        return self.request("PUT", f"/{resource}/{item_id}", data, query={"mode": mode})

    def delete(self, resource: str, item_id: int, mode: str = "sql") -> dict[str, Any]:
        return self.request("DELETE", f"/{resource}/{item_id}", query={"mode": mode})

    def request(
        self,
        method: str,
        path: str,
        data: dict[str, Any] | None = None,
        query: dict[str, Any] | None = None,
        auth: bool = True,
    ) -> Any:
        url = f"{self.base_url}{path}"
        if query:
            clean_query = {key: value for key, value in query.items() if value not in (None, "")}
            if clean_query:
                url += f"?{urlencode(clean_query)}"
        raw = None if data is None else json.dumps(data).encode("utf-8")
        headers = {"Content-Type": "application/json"}
        if auth and self.token:
            headers["Authorization"] = f"Bearer {self.token}"
        req = Request(url, data=raw, headers=headers, method=method)
        try:
            with urlopen(req, timeout=5) as response:
                return json.loads(response.read().decode("utf-8"))
        except HTTPError as exc:
            body = json.loads(exc.read().decode("utf-8"))
            raise RuntimeError(body.get("error", str(exc))) from exc

