import tempfile
import unittest

from prokat_app.db import connect, initialize_database
from prokat_app.orm import Client
from prokat_app.repositories import SQLRepository


class RepositoryTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.NamedTemporaryFile(suffix=".sqlite3", delete=False)
        self.tmp.close()
        initialize_database(self.tmp.name)
        self.conn = connect(self.tmp.name)

    def tearDown(self) -> None:
        self.conn.close()

    def test_sql_crud_with_filter(self) -> None:
        repo = SQLRepository(self.conn, "clients")
        created = repo.create(
            {
                "full_name": "Anna Sidorova",
                "phone": "+79990000002",
                "email": "anna@example.com",
                "driver_license": "BB654321",
            }
        )

        found = repo.list({"full_name": "Anna"})
        self.assertEqual(found[0]["id"], created["id"])

        updated = repo.update(created["id"], {"status": "blocked"})
        self.assertEqual(updated["status"], "blocked")

        repo.delete(created["id"])
        self.assertEqual(repo.list({"email": "anna@example.com"}), [])

    def test_orm_crud_with_filter(self) -> None:
        client = Client.create(
            self.conn,
            full_name="Pavel Orlov",
            phone="+79990000003",
            email="pavel@example.com",
            driver_license="CC111222",
        )
        client.status = "blocked"
        saved = client.save(self.conn)

        self.assertEqual(saved.status, "blocked")
        self.assertEqual(Client.filter(self.conn, full_name="Pavel")[0].email, "pavel@example.com")


if __name__ == "__main__":
    unittest.main()

