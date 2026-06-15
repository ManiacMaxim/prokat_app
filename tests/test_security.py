import unittest

from prokat_app.security import hash_password, verify_password


class SecurityTests(unittest.TestCase):
    def test_password_is_hashed_and_verified(self) -> None:
        password_hash = hash_password("secret")

        self.assertNotIn("secret", password_hash)
        self.assertTrue(verify_password("secret", password_hash))
        self.assertFalse(verify_password("wrong", password_hash))


if __name__ == "__main__":
    unittest.main()

