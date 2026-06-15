"""Console client for Prokat App."""

from __future__ import annotations

import argparse
import json
from typing import Any

from .http_client import APIClient


def parse_pairs(values: list[str]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for value in values:
        if "=" not in value:
            raise SystemExit(f"Expected key=value, got {value!r}")
        key, raw = value.split("=", 1)
        result[key] = coerce(raw)
    return result


def coerce(value: str) -> Any:
    if value.isdigit():
        return int(value)
    try:
        return float(value)
    except ValueError:
        return value


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Prokat App console client")
    parser.add_argument("--url", default="http://127.0.0.1:8080")
    parser.add_argument("--username", default="admin")
    parser.add_argument("--password", default="admin123")
    parser.add_argument("--mode", choices=["sql", "orm"], default="sql")

    sub = parser.add_subparsers(dest="command", required=True)
    list_cmd = sub.add_parser("list")
    list_cmd.add_argument("resource")
    list_cmd.add_argument("filters", nargs="*")

    create_cmd = sub.add_parser("create")
    create_cmd.add_argument("resource")
    create_cmd.add_argument("fields", nargs="+")

    update_cmd = sub.add_parser("update")
    update_cmd.add_argument("resource")
    update_cmd.add_argument("id", type=int)
    update_cmd.add_argument("fields", nargs="+")

    delete_cmd = sub.add_parser("delete")
    delete_cmd.add_argument("resource")
    delete_cmd.add_argument("id", type=int)

    start_cmd = sub.add_parser("start-rental")
    start_cmd.add_argument("fields", nargs="+")

    finish_cmd = sub.add_parser("finish-rental")
    finish_cmd.add_argument("id", type=int)
    finish_cmd.add_argument("fields", nargs="+")

    refuel_cmd = sub.add_parser("refuel")
    refuel_cmd.add_argument("fields", nargs="+")
    return parser


def main() -> None:
    args = build_parser().parse_args()
    client = APIClient(args.url)
    client.login(args.username, args.password)

    if args.command == "list":
        result = client.list(args.resource, args.mode, **parse_pairs(args.filters))
    elif args.command == "create":
        result = client.create(args.resource, parse_pairs(args.fields), args.mode)
    elif args.command == "update":
        result = client.update(args.resource, args.id, parse_pairs(args.fields), args.mode)
    elif args.command == "delete":
        result = client.delete(args.resource, args.id, args.mode)
    elif args.command == "start-rental":
        result = client.request("POST", "/rentals/start", parse_pairs(args.fields))
    elif args.command == "finish-rental":
        result = client.request("POST", f"/rentals/{args.id}/finish", parse_pairs(args.fields))
    elif args.command == "refuel":
        result = client.request("POST", "/fuel-expenses/refuel", parse_pairs(args.fields))
    else:
        raise SystemExit("Unsupported command")

    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()

