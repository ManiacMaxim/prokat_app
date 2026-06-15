"""HTTP API server for the transport rental system."""

from __future__ import annotations

import argparse
import json
import threading
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

from .config import DEFAULT_DB_PATH, DEFAULT_HOST, DEFAULT_PORT
from .db import connect, initialize_database
from .orm import MODELS
from .repositories import SQLRepository, TABLE_FIELDS
from .services import AuthService, RentalFacade, utc_now


class AppState:
    def __init__(self, db_path: str | Path) -> None:
        initialize_database(db_path)
        self.conn = connect(db_path, check_same_thread=False)
        self.lock = threading.RLock()
        self.auth = AuthService(self.conn)
        self.rentals = RentalFacade(self.conn)


class RequestHandler(BaseHTTPRequestHandler):
    state: AppState

    def do_GET(self) -> None:
        self._dispatch("GET")

    def do_POST(self) -> None:
        self._dispatch("POST")

    def do_PUT(self) -> None:
        self._dispatch("PUT")

    def do_DELETE(self) -> None:
        self._dispatch("DELETE")

    def log_message(self, format: str, *args: object) -> None:
        return

    def _dispatch(self, method: str) -> None:
        with self.state.lock:
            parsed = urlparse(self.path)
            parts = [part for part in parsed.path.split("/") if part]
            query = parse_qs(parsed.query)
            try:
                if parts == ["health"]:
                    self._send({"status": "ok", "time": utc_now()})
                    return
                if parts == ["login"] and method == "POST":
                    body = self._body()
                    self._send(self.state.auth.login(body.get("username", ""), body.get("password", "")))
                    return

                user = self.state.auth.require(self._bearer_token())
                if len(parts) == 1 and parts[0] in TABLE_FIELDS:
                    self._collection(method, parts[0], query)
                    return
                if len(parts) == 2 and parts[0] in TABLE_FIELDS and parts[1].isdigit():
                    self._item(method, parts[0], int(parts[1]), query)
                    return
                if parts == ["rentals", "start"] and method == "POST":
                    self._send(self.state.rentals.start_rental(**self._body()), HTTPStatus.CREATED)
                    return
                if len(parts) == 3 and parts[0] == "rentals" and parts[2] == "finish" and method == "POST":
                    body = self._body()
                    self._send(
                        self.state.rentals.finish_rental(
                            int(parts[1]),
                            int(body["end_station_id"]),
                            body.get("ends_at", utc_now()),
                        )
                    )
                    return
                if parts == ["fuel-expenses", "refuel"] and method == "POST":
                    self._send(self.state.rentals.refuel_transport(**self._body()), HTTPStatus.CREATED)
                    return
                self._send({"error": "Route was not found", "user": user["username"]}, HTTPStatus.NOT_FOUND)
            except PermissionError as exc:
                self._send({"error": str(exc)}, HTTPStatus.UNAUTHORIZED)
            except KeyError as exc:
                self._send({"error": str(exc)}, HTTPStatus.NOT_FOUND)
            except (ValueError, TypeError) as exc:
                self._send({"error": str(exc)}, HTTPStatus.BAD_REQUEST)

    def _collection(self, method: str, table: str, query: dict[str, list[str]]) -> None:
        if method == "GET":
            filters = {key: values[0] for key, values in query.items() if key not in {"mode"}}
            self._send(self._list(table, filters, self._mode(query)))
            return
        if method == "POST":
            self._send(self._create(table, self._body(), self._mode(query)), HTTPStatus.CREATED)
            return
        self._send({"error": "Method is not allowed"}, HTTPStatus.METHOD_NOT_ALLOWED)

    def _item(self, method: str, table: str, item_id: int, query: dict[str, list[str]]) -> None:
        mode = self._mode(query)
        if method == "GET":
            self._send(self._get(table, item_id, mode))
            return
        if method == "PUT":
            self._send(self._update(table, item_id, self._body(), mode))
            return
        if method == "DELETE":
            self._delete(table, item_id, mode)
            self._send({"deleted": True})
            return
        self._send({"error": "Method is not allowed"}, HTTPStatus.METHOD_NOT_ALLOWED)

    def _create(self, table: str, data: dict, mode: str) -> dict:
        if mode == "orm":
            return MODELS[table].create(self.state.conn, **data).to_dict()
        return SQLRepository(self.state.conn, table).create(data)

    def _get(self, table: str, item_id: int, mode: str) -> dict:
        if mode == "orm":
            return MODELS[table].get(self.state.conn, item_id).to_dict()
        return SQLRepository(self.state.conn, table).get(item_id)

    def _list(self, table: str, filters: dict, mode: str) -> list[dict]:
        if mode == "orm":
            return [item.to_dict() for item in MODELS[table].filter(self.state.conn, **filters)]
        return SQLRepository(self.state.conn, table).list(filters)

    def _update(self, table: str, item_id: int, data: dict, mode: str) -> dict:
        if mode == "orm":
            item = MODELS[table].get(self.state.conn, item_id)
            for key, value in data.items():
                if key in item.fields:
                    setattr(item, key, value)
            return item.save(self.state.conn).to_dict()
        return SQLRepository(self.state.conn, table).update(item_id, data)

    def _delete(self, table: str, item_id: int, mode: str) -> None:
        if mode == "orm":
            MODELS[table].get(self.state.conn, item_id).delete(self.state.conn)
            return
        SQLRepository(self.state.conn, table).delete(item_id)

    def _mode(self, query: dict[str, list[str]]) -> str:
        mode = query.get("mode", ["sql"])[0]
        if mode not in {"sql", "orm"}:
            raise ValueError("mode must be sql or orm")
        return mode

    def _body(self) -> dict:
        length = int(self.headers.get("Content-Length", "0"))
        if length == 0:
            return {}
        return json.loads(self.rfile.read(length).decode("utf-8"))

    def _bearer_token(self) -> str | None:
        auth = self.headers.get("Authorization", "")
        if auth.startswith("Bearer "):
            return auth.removeprefix("Bearer ").strip()
        return None

    def _send(self, payload: object, status: HTTPStatus = HTTPStatus.OK) -> None:
        raw = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)


def create_server(host: str, port: int, db_path: str | Path) -> ThreadingHTTPServer:
    RequestHandler.state = AppState(db_path)
    return ThreadingHTTPServer((host, port), RequestHandler)


def main() -> None:
    parser = argparse.ArgumentParser(description="Run Prokat App HTTP server")
    parser.add_argument("--host", default=DEFAULT_HOST)
    parser.add_argument("--port", default=DEFAULT_PORT, type=int)
    parser.add_argument("--db", default=str(DEFAULT_DB_PATH))
    args = parser.parse_args()
    server = create_server(args.host, args.port, args.db)
    print(f"Prokat API is running at http://{args.host}:{args.port}")
    server.serve_forever()


if __name__ == "__main__":
    main()
