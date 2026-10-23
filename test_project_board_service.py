
import json
import tempfile
import unittest
from pathlib import Path
from threading import RLock
from unittest.mock import patch

from storage import JSONStorage
from user_service import UserService
from team_service import TeamService
from project_board_service import ProjectBoardService


class TestProjectBoardService(unittest.TestCase):

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp_dir.cleanup)

        def temporary_storage_init(storage, filename):
            storage.db_dir = Path(self.temp_dir.name) / "db"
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
            self.boards = ProjectBoardService()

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

        self.teams.add_users_to_team(json.dumps({
            "id": self.team_id,
            "users": [self.member_id],
        }))

        self.board_id = json.loads(
            self.boards.create_board(json.dumps({
                "name": "Release 1",
                "description": "First release",
                "team_id": self.team_id,
            }))
        )["id"]

    def create_task(self, title="Build API", user_id=None):
        return json.loads(
            self.boards.add_task(json.dumps({
                "board_id": self.board_id,
                "title": title,
                "description": "Implement and test the API",
                "user_id": user_id or self.member_id,
            }))
        )["id"]

    def test_create_and_list_board(self):
        result = json.loads(
            self.boards.list_boards(
                json.dumps({"id": self.team_id})
            )
        )

        self.assertEqual(len(result), 1)
        self.assertEqual(result[0]["id"], self.board_id)
        self.assertEqual(result[0]["name"], "Release 1")

    def test_duplicate_board_name_is_rejected(self):
        with self.assertRaises(ValueError):
            self.boards.create_board(json.dumps({
                "name": "Release 1",
                "description": "Duplicate",
                "team_id": self.team_id,
            }))

    def test_task_creation_and_duplicate_validation(self):
        task_id = self.create_task()
        self.assertTrue(task_id)

        with self.assertRaises(ValueError):
            self.create_task()

    def test_task_assignee_must_belong_to_team(self):
        outsider_id = json.loads(
            self.users.create_user(json.dumps({
                "name": "outsider",
                "display_name": "Outside User",
            }))
        )["id"]

        with self.assertRaises(ValueError):
            self.create_task(user_id=outsider_id)

    def test_cannot_close_board_with_incomplete_task(self):
        self.create_task()

        with self.assertRaises(ValueError):
            self.boards.close_board(
                json.dumps({"id": self.board_id})
            )

    def test_complete_task_then_close_board(self):
        task_id = self.create_task()

        self.boards.update_task_status(json.dumps({
            "id": task_id,
            "status": "COMPLETE",
        }))

        self.boards.close_board(
            json.dumps({"id": self.board_id})
        )

        result = json.loads(
            self.boards.list_boards(
                json.dumps({"id": self.team_id})
            )
        )

        self.assertEqual(result, [])

    def test_invalid_task_status_is_rejected(self):
        task_id = self.create_task()

        with self.assertRaises(ValueError):
            self.boards.update_task_status(json.dumps({
                "id": task_id,
                "status": "INVALID",
            }))

    def test_export_board(self):
        self.create_task()

        # Use a temporary output directory so the test
        # does not write files into the real project.
        self.boards.out_dir = (
            Path(self.temp_dir.name) / "out"
        )
        self.boards.out_dir.mkdir(
            parents=True,
            exist_ok=True,
        )

        response = json.loads(
            self.boards.export_board(
                json.dumps({"id": self.board_id})
            )
        )

        self.assertIn("out_file", response)

        export_path = (
            self.boards.out_dir / response["out_file"]
        )

        self.assertTrue(export_path.exists())

        contents = export_path.read_text(encoding="utf-8")
        self.assertIn("Release 1", contents)
        self.assertIn("Build API", contents)


if __name__ == "__main__":
    unittest.main()
