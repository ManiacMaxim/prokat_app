"""Business services and the Facade design pattern for rental workflows."""

from __future__ import annotations

import sqlite3
from datetime import datetime, timezone
from typing import Any

from .security import make_token, verify_password


def utc_now() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


class AuthService:
    def __init__(self, conn: sqlite3.Connection) -> None:
        self.conn = conn
        self.tokens: dict[str, dict[str, Any]] = {}

    def login(self, username: str, password: str) -> dict[str, Any]:
        row = self.conn.execute("SELECT * FROM users WHERE username = ?", (username,)).fetchone()
        if row is None or not verify_password(password, row["password_hash"]):
            raise PermissionError("Invalid username or password")
        token = make_token()
        user = {"id": row["id"], "username": row["username"], "role": row["role"], "client_id": row["client_id"]}
        self.tokens[token] = user
        return {"token": token, "user": user}

    def require(self, token: str | None) -> dict[str, Any]:
        if not token or token not in self.tokens:
            raise PermissionError("Authorization token is required")
        return self.tokens[token]


class RentalFacade:
    """Facade pattern: coordinates rental, income, transport, and fuel records."""

    def __init__(self, conn: sqlite3.Connection) -> None:
        self.conn = conn

    def start_rental(
        self,
        client_id: int,
        transport_id: int,
        start_station_id: int,
        starts_at: str,
        planned_ends_at: str,
    ) -> dict[str, Any]:
        transport = self.conn.execute("SELECT * FROM transports WHERE id = ?", (transport_id,)).fetchone()
        if transport is None:
            raise KeyError("Transport was not found")
        if transport["status"] != "available":
            raise ValueError("Transport is not available")

        cursor = self.conn.execute(
            """
            INSERT INTO rentals(client_id, transport_id, start_station_id, starts_at, planned_ends_at)
            VALUES (?, ?, ?, ?, ?)
            """,
            (client_id, transport_id, start_station_id, starts_at, planned_ends_at),
        )
        self.conn.execute("UPDATE transports SET status = 'rented', station_id = NULL WHERE id = ?", (transport_id,))
        self.conn.commit()
        return self._get_rental(cursor.lastrowid)

    def finish_rental(self, rental_id: int, end_station_id: int, ends_at: str) -> dict[str, Any]:
        rental = self.conn.execute("SELECT * FROM rentals WHERE id = ?", (rental_id,)).fetchone()
        if rental is None:
            raise KeyError("Rental was not found")
        if rental["status"] != "active":
            raise ValueError("Rental is already closed")

        planned = datetime.fromisoformat(rental["planned_ends_at"])
        actual = datetime.fromisoformat(ends_at)
        overdue_hours = max(0.0, (actual - planned).total_seconds() / 3600)
        fine = round(overdue_hours * 300, 2)

        self.conn.execute(
            """
            UPDATE rentals
            SET end_station_id = ?, ends_at = ?, status = 'closed', fine_amount = ?
            WHERE id = ?
            """,
            (end_station_id, ends_at, fine, rental_id),
        )
        self.conn.execute(
            "UPDATE transports SET status = 'available', station_id = ? WHERE id = ?",
            (end_station_id, rental["transport_id"]),
        )
        if fine:
            self.conn.execute(
                "INSERT INTO incomes(client_id, rental_id, amount, income_type) VALUES (?, ?, ?, 'fine')",
                (rental["client_id"], rental_id, fine),
            )
        self.conn.commit()
        return self._get_rental(rental_id)

    def refuel_transport(self, transport_id: int, station_id: int, liters: float, amount: float) -> dict[str, Any]:
        cursor = self.conn.execute(
            "INSERT INTO fuel_expenses(transport_id, station_id, liters, amount) VALUES (?, ?, ?, ?)",
            (transport_id, station_id, liters, amount),
        )
        self.conn.execute("UPDATE transports SET fuel_level = 100 WHERE id = ?", (transport_id,))
        self.conn.commit()
        return dict(self.conn.execute("SELECT * FROM fuel_expenses WHERE id = ?", (cursor.lastrowid,)).fetchone())

    def _get_rental(self, rental_id: int) -> dict[str, Any]:
        return dict(self.conn.execute("SELECT * FROM rentals WHERE id = ?", (rental_id,)).fetchone())

