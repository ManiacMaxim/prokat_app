"""SQLite database setup and seed data."""

from __future__ import annotations

import sqlite3
from pathlib import Path

from .config import DEFAULT_DB_PATH
from .security import hash_password


SCHEMA = """
PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    username TEXT NOT NULL UNIQUE,
    password_hash TEXT NOT NULL,
    role TEXT NOT NULL CHECK (role IN ('admin', 'manager', 'client')),
    client_id INTEGER,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (client_id) REFERENCES clients(id) ON DELETE SET NULL
);

CREATE TABLE IF NOT EXISTS clients (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    full_name TEXT NOT NULL,
    phone TEXT NOT NULL UNIQUE,
    email TEXT NOT NULL UNIQUE,
    driver_license TEXT,
    status TEXT NOT NULL DEFAULT 'active',
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS stations (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    address TEXT NOT NULL,
    capacity INTEGER NOT NULL CHECK (capacity > 0)
);

CREATE TABLE IF NOT EXISTS transports (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    inventory_number TEXT NOT NULL UNIQUE,
    transport_type TEXT NOT NULL CHECK (transport_type IN ('car', 'bike', 'gyro', 'motorcycle')),
    model TEXT NOT NULL,
    station_id INTEGER,
    fuel_level INTEGER NOT NULL DEFAULT 100 CHECK (fuel_level BETWEEN 0 AND 100),
    status TEXT NOT NULL DEFAULT 'available',
    hourly_rate REAL NOT NULL CHECK (hourly_rate >= 0),
    FOREIGN KEY (station_id) REFERENCES stations(id) ON DELETE SET NULL
);

CREATE TABLE IF NOT EXISTS plans (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL UNIQUE,
    duration_hours INTEGER NOT NULL CHECK (duration_hours > 0),
    price REAL NOT NULL CHECK (price >= 0),
    max_active_transports INTEGER NOT NULL DEFAULT 1 CHECK (max_active_transports > 0)
);

CREATE TABLE IF NOT EXISTS paid_periods (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    client_id INTEGER NOT NULL,
    plan_id INTEGER NOT NULL,
    starts_at TEXT NOT NULL,
    ends_at TEXT NOT NULL,
    paid_amount REAL NOT NULL CHECK (paid_amount >= 0),
    status TEXT NOT NULL DEFAULT 'active',
    FOREIGN KEY (client_id) REFERENCES clients(id) ON DELETE CASCADE,
    FOREIGN KEY (plan_id) REFERENCES plans(id) ON DELETE RESTRICT
);

CREATE TABLE IF NOT EXISTS rentals (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    client_id INTEGER NOT NULL,
    transport_id INTEGER NOT NULL,
    start_station_id INTEGER NOT NULL,
    end_station_id INTEGER,
    starts_at TEXT NOT NULL,
    planned_ends_at TEXT NOT NULL,
    ends_at TEXT,
    status TEXT NOT NULL DEFAULT 'active',
    fine_amount REAL NOT NULL DEFAULT 0 CHECK (fine_amount >= 0),
    FOREIGN KEY (client_id) REFERENCES clients(id) ON DELETE CASCADE,
    FOREIGN KEY (transport_id) REFERENCES transports(id) ON DELETE RESTRICT,
    FOREIGN KEY (start_station_id) REFERENCES stations(id) ON DELETE RESTRICT,
    FOREIGN KEY (end_station_id) REFERENCES stations(id) ON DELETE RESTRICT
);

CREATE TABLE IF NOT EXISTS incomes (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    client_id INTEGER NOT NULL,
    rental_id INTEGER,
    amount REAL NOT NULL CHECK (amount >= 0),
    income_type TEXT NOT NULL CHECK (income_type IN ('plan', 'fine', 'rental')),
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (client_id) REFERENCES clients(id) ON DELETE CASCADE,
    FOREIGN KEY (rental_id) REFERENCES rentals(id) ON DELETE SET NULL
);

CREATE TABLE IF NOT EXISTS fuel_expenses (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    transport_id INTEGER NOT NULL,
    station_id INTEGER NOT NULL,
    amount REAL NOT NULL CHECK (amount >= 0),
    liters REAL NOT NULL CHECK (liters >= 0),
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (transport_id) REFERENCES transports(id) ON DELETE CASCADE,
    FOREIGN KEY (station_id) REFERENCES stations(id) ON DELETE CASCADE
);
"""


def connect(db_path: str | Path = DEFAULT_DB_PATH, check_same_thread: bool = True) -> sqlite3.Connection:
    conn = sqlite3.connect(db_path, check_same_thread=check_same_thread)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def initialize_database(db_path: str | Path = DEFAULT_DB_PATH, seed: bool = True) -> None:
    conn = connect(db_path)
    try:
        conn.executescript(SCHEMA)
        if seed:
            seed_database(conn)
        conn.commit()
    finally:
        conn.close()


def seed_database(conn: sqlite3.Connection) -> None:
    exists = conn.execute("SELECT COUNT(*) FROM users").fetchone()[0]
    if exists:
        return

    conn.execute(
        "INSERT INTO clients(full_name, phone, email, driver_license) VALUES (?, ?, ?, ?)",
        ("Ivan Petrov", "+79990000001", "ivan@example.com", "AA123456"),
    )
    client_id = conn.execute("SELECT id FROM clients WHERE email = ?", ("ivan@example.com",)).fetchone()[0]

    users = [
        ("admin", hash_password("admin123"), "admin", None),
        ("client", hash_password("client123"), "client", client_id),
    ]
    conn.executemany(
        "INSERT INTO users(username, password_hash, role, client_id) VALUES (?, ?, ?, ?)",
        users,
    )
    conn.executemany(
        "INSERT INTO stations(name, address, capacity) VALUES (?, ?, ?)",
        [
            ("Central", "Lenina 1", 30),
            ("University", "Mira 14", 20),
            ("Airport", "Terminal 2", 50),
        ],
    )
    conn.executemany(
        """
        INSERT INTO transports(inventory_number, transport_type, model, station_id, fuel_level, hourly_rate)
        VALUES (?, ?, ?, ?, ?, ?)
        """,
        [
            ("CAR-001", "car", "Lada Vesta", 1, 85, 550),
            ("BIKE-001", "bike", "Forward Apache", 2, 100, 120),
            ("GYRO-001", "gyro", "Ninebot Mini", 2, 90, 180),
            ("MOTO-001", "motorcycle", "Yamaha MT-03", 3, 70, 430),
        ],
    )
    conn.executemany(
        "INSERT INTO plans(name, duration_hours, price, max_active_transports) VALUES (?, ?, ?, ?)",
        [
            ("Hourly", 1, 500, 1),
            ("Day", 24, 2500, 2),
            ("Week", 168, 12000, 3),
        ],
    )
