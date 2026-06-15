"""Small ORM-style data mapper used alongside raw SQL repositories."""

from __future__ import annotations

import sqlite3
from typing import Any, ClassVar


class Model:
    table: ClassVar[str]
    fields: ClassVar[tuple[str, ...]]

    def __init__(self, **kwargs: Any) -> None:
        self.id = kwargs.get("id")
        for field in self.fields:
            setattr(self, field, kwargs.get(field))

    @classmethod
    def create(cls, conn: sqlite3.Connection, **kwargs: Any) -> "Model":
        columns = [field for field in cls.fields if field in kwargs]
        if not columns:
            raise ValueError("No supported fields were provided")
        placeholders = ", ".join("?" for _ in columns)
        cursor = conn.execute(
            f"INSERT INTO {cls.table} ({', '.join(columns)}) VALUES ({placeholders})",
            [kwargs[column] for column in columns],
        )
        conn.commit()
        return cls.get(conn, cursor.lastrowid)

    @classmethod
    def get(cls, conn: sqlite3.Connection, item_id: int) -> "Model":
        row = conn.execute(f"SELECT * FROM {cls.table} WHERE id = ?", (item_id,)).fetchone()
        if row is None:
            raise KeyError(f"{cls.table} #{item_id} was not found")
        return cls(**dict(row))

    @classmethod
    def filter(cls, conn: sqlite3.Connection, **filters: Any) -> list["Model"]:
        clauses: list[str] = []
        values: list[Any] = []
        allowed = set(cls.fields) | {"id"}
        for key, value in filters.items():
            if key not in allowed:
                continue
            if isinstance(value, str):
                clauses.append(f"{key} LIKE ?")
                values.append(f"%{value}%")
            else:
                clauses.append(f"{key} = ?")
                values.append(value)
        where = f" WHERE {' AND '.join(clauses)}" if clauses else ""
        rows = conn.execute(f"SELECT * FROM {cls.table}{where} ORDER BY id", values).fetchall()
        return [cls(**dict(row)) for row in rows]

    def save(self, conn: sqlite3.Connection) -> "Model":
        values = {field: getattr(self, field) for field in self.fields if getattr(self, field, None) is not None}
        if self.id is None:
            created = self.create(conn, **values)
            self.id = created.id
            return created
        assignments = ", ".join(f"{field} = ?" for field in values)
        conn.execute(f"UPDATE {self.table} SET {assignments} WHERE id = ?", [*values.values(), self.id])
        conn.commit()
        return self.get(conn, self.id)

    def delete(self, conn: sqlite3.Connection) -> None:
        if self.id is None:
            raise ValueError("Cannot delete an unsaved model")
        cursor = conn.execute(f"DELETE FROM {self.table} WHERE id = ?", (self.id,))
        conn.commit()
        if cursor.rowcount == 0:
            raise KeyError(f"{self.table} #{self.id} was not found")

    def to_dict(self) -> dict[str, Any]:
        return {"id": self.id, **{field: getattr(self, field) for field in self.fields}}


class Client(Model):
    table = "clients"
    fields = ("full_name", "phone", "email", "driver_license", "status")


class Station(Model):
    table = "stations"
    fields = ("name", "address", "capacity")


class Transport(Model):
    table = "transports"
    fields = ("inventory_number", "transport_type", "model", "station_id", "fuel_level", "status", "hourly_rate")


class Plan(Model):
    table = "plans"
    fields = ("name", "duration_hours", "price", "max_active_transports")


class PaidPeriod(Model):
    table = "paid_periods"
    fields = ("client_id", "plan_id", "starts_at", "ends_at", "paid_amount", "status")


class Rental(Model):
    table = "rentals"
    fields = (
        "client_id",
        "transport_id",
        "start_station_id",
        "end_station_id",
        "starts_at",
        "planned_ends_at",
        "ends_at",
        "status",
        "fine_amount",
    )


class Income(Model):
    table = "incomes"
    fields = ("client_id", "rental_id", "amount", "income_type")


class FuelExpense(Model):
    table = "fuel_expenses"
    fields = ("transport_id", "station_id", "amount", "liters")


MODELS: dict[str, type[Model]] = {
    "clients": Client,
    "stations": Station,
    "transports": Transport,
    "plans": Plan,
    "paid_periods": PaidPeriod,
    "rentals": Rental,
    "incomes": Income,
    "fuel_expenses": FuelExpense,
}

