# Prokat App

Python coursework project for a transport rental company.

The system includes:

- SQLite database schema and seed data.
- Password hashing and token-based authorization.
- CRUD operations implemented through raw SQL repositories and ORM-style models.
- HTTP API server.
- Console client communicating with the server over HTTP.
- Tkinter desktop client communicating with the server over HTTP.
- Unit and end-to-end tests.
- Mermaid diagrams for IDEF0, IDEF3, DFD, UML, and database schema.

## Quick Start

```powershell
python -m prokat_app.server
```

In another terminal:

```powershell
python -m prokat_app.console_client --help
python -m prokat_app.gui_client
```

Default seeded users:

- `admin` / `admin123`
- `client` / `client123`

## Tests

```powershell
python -m unittest discover -s tests
```

