# Diagrams

## IDEF0

```mermaid
flowchart LR
    Input["Client request, transport data, paid plan"] --> Process["A0: Manage transport rental"]
    Control["Tariffs, rental rules, fine rules"] --> Process
    Mechanism["Python app, SQLite DB, HTTP API, manager"] --> Process
    Process --> Output["Rental, payment, fine, fuel expense reports"]
```

## IDEF3

```mermaid
flowchart LR
    Register["Register or authorize client"] --> ChoosePlan["Choose and pay plan"]
    ChoosePlan --> PickTransport["Pick available transport"]
    PickTransport --> StartRental["Start rental"]
    StartRental --> ReturnTransport["Return at any station"]
    ReturnTransport --> CheckOverdue{"Overdue?"}
    CheckOverdue -->|"Yes"| Fine["Create fine income"]
    CheckOverdue -->|"No"| Close["Close rental"]
    Fine --> Close
    Close --> Fuel{"Fuel required?"}
    Fuel -->|"Yes"| Refuel["Create fuel expense"]
    Fuel -->|"No"| Available["Transport is available"]
    Refuel --> Available
```

## DFD

```mermaid
flowchart LR
    Client["Client"] --> API["HTTP API"]
    Manager["Manager console / GUI"] --> API
    API --> Auth["Authorization"]
    API --> Rental["Rental management"]
    API --> CRUD["CRUD and search"]
    Auth --> DB[("SQLite database")]
    Rental --> DB
    CRUD --> DB
    DB --> Reports["Income and expense data"]
    Reports --> Manager
```

## Use Case Diagram

```mermaid
flowchart LR
    Client["Actor: Client"]
    Manager["Actor: Manager"]
    Admin["Actor: Admin"]
    Login["Authorize"]
    Plans["Buy paid period"]
    Rent["Rent transport"]
    Return["Return transport"]
    CRUD["Manage clients, stations, transport, plans"]
    Reports["View incomes and fuel expenses"]
    Client --> Login
    Client --> Plans
    Client --> Rent
    Client --> Return
    Manager --> Login
    Manager --> CRUD
    Manager --> Reports
    Admin --> CRUD
```

## Class Diagram

```mermaid
classDiagram
    class AuthService {
        +login(username, password)
        +require(token)
    }
    class RentalFacade {
        +start_rental(client_id, transport_id, station_id, starts_at, planned_ends_at)
        +finish_rental(rental_id, end_station_id, ends_at)
        +refuel_transport(transport_id, station_id, liters, amount)
    }
    class SQLRepository {
        +create(data)
        +get(id)
        +list(filters)
        +update(id, data)
        +delete(id)
    }
    class Model {
        +create(conn, fields)
        +get(conn, id)
        +filter(conn, filters)
        +save(conn)
        +delete(conn)
    }
    class Client
    class Transport
    class Station
    class Rental
    Model <|-- Client
    Model <|-- Transport
    Model <|-- Station
    Model <|-- Rental
    RentalFacade --> SQLRepository
    AuthService --> SQLRepository
```

## Sequence Diagram

```mermaid
sequenceDiagram
    actor Client
    participant GUI as Console/Tkinter client
    participant API as HTTP API
    participant Auth as AuthService
    participant Facade as RentalFacade
    participant DB as SQLite
    Client->>GUI: Enter login and rental command
    GUI->>API: POST /login
    API->>Auth: login()
    Auth->>DB: Find user and password hash
    DB-->>Auth: User row
    Auth-->>API: Token
    API-->>GUI: Token
    GUI->>API: POST /rentals/start
    API->>Facade: start_rental()
    Facade->>DB: Insert rental, update transport
    DB-->>Facade: Rental row
    Facade-->>API: Rental
    API-->>GUI: Rental JSON
```

## Database Schema

```mermaid
erDiagram
    CLIENTS ||--o{ USERS : owns
    CLIENTS ||--o{ PAID_PERIODS : pays
    CLIENTS ||--o{ RENTALS : starts
    CLIENTS ||--o{ INCOMES : generates
    PLANS ||--o{ PAID_PERIODS : selected
    STATIONS ||--o{ TRANSPORTS : contains
    STATIONS ||--o{ RENTALS : starts
    STATIONS ||--o{ FUEL_EXPENSES : records
    TRANSPORTS ||--o{ RENTALS : rented
    TRANSPORTS ||--o{ FUEL_EXPENSES : refueled
    RENTALS ||--o{ INCOMES : fines
```

