
import json
import tempfile
import unittest
from pathlib import Path
from threading import RLock
from unittest.mock import patch

from storage import JSONStorage
from user_service import UserService
from team_service import TeamService


class TestTeamService(unittest.TestCase):

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp_dir.cleanup)

        def temporary_storage_init(storage, filename):
            storage.db_dir = Path(self.temp_dir.name)
            storage.db_dir.mkdir(parents=True, exist_ok=True)
            storage.file_path = storage.db_dir / filename
            storage.lock = RLock()

            if not storage.file_path.exists():
                storage.save([])

        with patch.object(
            JSONStorage, "__init__", temporary_storage_init
        ):
            self.users = UserService()
            self.teams = TeamService()

        self.admin_id = json.loads(
            self.users.create_user(json.dumps({
                "name": "admin",
                "display_name": "Team Admin",
            }))
        )["id"]

        self.member_id = json.loads(
            self.users.create_user(json.dumps({
                "name": "member",
                "display_name": "Team Member",
            }))
        )["id"]

        self.team_id = json.loads(
            self.teams.create_team(json.dumps({
                "name": "Engineering",
                "description": "Engineering team",
                "admin": self.admin_id,
            }))
        )["id"]

    def test_create_and_describe_team(self):
        team = json.loads(
            self.teams.describe_team(
                json.dumps({"id": self.team_id})
            )
        )

        self.assertEqual(team["name"], "Engineering")
        self.assertEqual(team["admin"], self.admin_id)

    def test_duplicate_team_name_is_rejected(self):
        with self.assertRaises(ValueError):
            self.teams.create_team(json.dumps({
                "name": "Engineering",
                "description": "Duplicate",
                "admin": self.admin_id,
            }))

    def test_add_and_list_members(self):
        self.teams.add_users_to_team(json.dumps({
            "id": self.team_id,
            "users": [self.member_id],
        }))

        members = json.loads(
            self.teams.list_team_users(
                json.dumps({"id": self.team_id})
            )
        )

        member_ids = {user["id"] for user in members}

        self.assertIn(self.admin_id, member_ids)
        self.assertIn(self.member_id, member_ids)

    def test_admin_cannot_be_removed(self):
        with self.assertRaises(ValueError):
            self.teams.remove_users_from_team(json.dumps({
                "id": self.team_id,
                "users": [self.admin_id],
            }))

    def test_get_user_teams(self):
        self.teams.add_users_to_team(json.dumps({
            "id": self.team_id,
            "users": [self.member_id],
        }))

        result = json.loads(
            self.users.get_user_teams(
                json.dumps({"id": self.member_id})
            )
        )

        self.assertEqual(len(result), 1)
        self.assertEqual(result[0]["name"], "Engineering")


if __name__ == "__main__":
    unittest.main()
