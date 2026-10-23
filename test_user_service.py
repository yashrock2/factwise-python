
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from user_service import UserService
from storage import JSONStorage


class TestUserService(unittest.TestCase):

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp_dir.cleanup)

        self.original_init = JSONStorage.__init__

        def temporary_storage_init(storage, filename):
            storage.db_dir = Path(self.temp_dir.name)
            storage.db_dir.mkdir(parents=True, exist_ok=True)
            storage.file_path = storage.db_dir / filename

            from threading import RLock
            storage.lock = RLock()

            if not storage.file_path.exists():
                storage.save([])

        with patch.object(
            JSONStorage, "__init__", temporary_storage_init
        ):
            self.service = UserService()

    def test_create_and_list_user(self):
        response = json.loads(
            self.service.create_user(json.dumps({
                "name": "vinayak",
                "display_name": "Vinayak Nayak",
            }))
        )

        self.assertIn("id", response)

        users = json.loads(self.service.list_users())
        self.assertEqual(len(users), 1)
        self.assertEqual(users[0]["name"], "vinayak")

    def test_duplicate_username_is_rejected(self):
        request = json.dumps({
            "name": "vinayak",
            "display_name": "Vinayak Nayak",
        })

        self.service.create_user(request)

        with self.assertRaises(ValueError):
            self.service.create_user(request)

    def test_username_cannot_be_updated(self):
        response = json.loads(
            self.service.create_user(json.dumps({
                "name": "vinayak",
                "display_name": "Vinayak Nayak",
            }))
        )

        with self.assertRaises(ValueError):
            self.service.update_user(json.dumps({
                "id": response["id"],
                "user": {
                    "name": "another_name",
                    "display_name": "Another Name",
                },
            }))


if __name__ == "__main__":
    unittest.main()
