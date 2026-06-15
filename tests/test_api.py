import tempfile
import threading
import unittest

from prokat_app.http_client import APIClient
from prokat_app.server import create_server


class APITests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.NamedTemporaryFile(suffix=".sqlite3", delete=False)
        self.tmp.close()
        self.server = create_server("127.0.0.1", 0, self.tmp.name)
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()
        host, port = self.server.server_address
        self.client = APIClient(f"http://{host}:{port}")
        self.client.login("admin", "admin123")

    def tearDown(self) -> None:
        self.server.shutdown()
        self.server.server_close()
        self.thread.join(timeout=2)

    def test_api_crud_sql_and_orm(self) -> None:
        station = self.client.create("stations", {"name": "North", "address": "Severnaya 7", "capacity": 15})
        self.assertEqual(station["name"], "North")

        stations = self.client.list("stations", mode="orm", name="North")
        self.assertEqual(stations[0]["address"], "Severnaya 7")

        updated = self.client.update("stations", station["id"], {"capacity": 16}, mode="orm")
        self.assertEqual(updated["capacity"], 16)

        deleted = self.client.delete("stations", station["id"])
        self.assertTrue(deleted["deleted"])

    def test_rental_facade_creates_fine_for_overdue_return(self) -> None:
        rental = self.client.request(
            "POST",
            "/rentals/start",
            {
                "client_id": 1,
                "transport_id": 1,
                "start_station_id": 1,
                "starts_at": "2026-06-16T10:00:00+00:00",
                "planned_ends_at": "2026-06-16T11:00:00+00:00",
            },
        )
        closed = self.client.request(
            "POST",
            f"/rentals/{rental['id']}/finish",
            {"end_station_id": 2, "ends_at": "2026-06-16T13:00:00+00:00"},
        )

        self.assertEqual(closed["status"], "closed")
        self.assertEqual(closed["fine_amount"], 600)


if __name__ == "__main__":
    unittest.main()

