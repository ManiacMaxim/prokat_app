"""Raw SQL repositories for CRUD and filtered search."""

from __future__ import annotations

import sqlite3
from dataclasses import dataclass
from typing import Any


TABLE_FIELDS: dict[str, set[str]] = {
    "clients": {"full_name", "phone", "email", "driver_license", "status"},
    "stations": {"name", "address", "capacity"},
    "transports": {"inventory_number", "transport_type", "model", "station_id", "fuel_level", "status", "hourly_rate"},
    "plans": {"name", "duration_hours", "price", "max_active_transports"},
    "paid_periods": {"client_id", "plan_id", "starts_at", "ends_at", "paid_amount", "status"},
    "rentals": {
        "client_id",
        "transport_id",
        "start_station_id",
        "end_station_id",
        "starts_at",
        "planned_ends_at",
        "ends_at",
        "status",
        "fine_amount",
    },
    "incomes": {"client_id", "rental_id", "amount", "income_type"},
    "fuel_expenses": {"transport_id", "station_id", "amount", "liters"},
}


@dataclass
class SQLRepository:
    conn: sqlite3.Connection
    table: str

    def __post_init__(self) -> None:
        if self.table not in TABLE_FIELDS:
            raise ValueError(f"Unsupported table: {self.table}")

    @property
    def fields(self) -> set[str]:
        return TABLE_FIELDS[self.table]

    def create(self, data: dict[str, Any]) -> dict[str, Any]:
        clean = self._clean(data)
        if not clean:
            raise ValueError("No supported fields were provided")
        columns = ", ".join(clean)
        placeholders = ", ".join("?" for _ in clean)
        values = list(clean.values())
        cursor = self.conn.execute(
            f"INSERT INTO {self.table} ({columns}) VALUES ({placeholders})",
            values,
        )
        self.conn.commit()
        return self.get(cursor.lastrowid)

    def get(self, item_id: int) -> dict[str, Any]:
        row = self.conn.execute(f"SELECT * FROM {self.table} WHERE id = ?", (item_id,)).fetchone()
        if row is None:
            raise KeyError(f"{self.table} #{item_id} was not found")
        return dict(row)

    def list(self, filters: dict[str, Any] | None = None) -> list[dict[str, Any]]:
        filters = filters or {}
        clauses: list[str] = []
        values: list[Any] = []
        for key, value in filters.items():
            if key not in self.fields and key != "id":
                continue
            if isinstance(value, str):
                clauses.append(f"{key} LIKE ?")
                values.append(f"%{value}%")
            else:
                clauses.append(f"{key} = ?")
                values.append(value)
        where = f" WHERE {' AND '.join(clauses)}" if clauses else ""
        rows = self.conn.execute(f"SELECT * FROM {self.table}{where} ORDER BY id", values).fetchall()
        return [dict(row) for row in rows]

    def update(self, item_id: int, data: dict[str, Any]) -> dict[str, Any]:
        clean = self._clean(data)
        if not clean:
            raise ValueError("No supported fields were provided")
        assignments = ", ".join(f"{field} = ?" for field in clean)
        values = list(clean.values()) + [item_id]
        cursor = self.conn.execute(f"UPDATE {self.table} SET {assignments} WHERE id = ?", values)
        self.conn.commit()
        if cursor.rowcount == 0:
            raise KeyError(f"{self.table} #{item_id} was not found")
        return self.get(item_id)

    def delete(self, item_id: int) -> None:
        cursor = self.conn.execute(f"DELETE FROM {self.table} WHERE id = ?", (item_id,))
        self.conn.commit()
        if cursor.rowcount == 0:
            raise KeyError(f"{self.table} #{item_id} was not found")

    def _clean(self, data: dict[str, Any]) -> dict[str, Any]:
        return {key: value for key, value in data.items() if key in self.fields}

