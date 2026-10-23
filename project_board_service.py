
import json
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

from project_board_base import ProjectBoardBase
from storage import JSONStorage


class ProjectBoardService(ProjectBoardBase):
    """Concrete implementation of the FactWise board and task APIs."""

    VALID_TASK_STATUSES = {"OPEN", "IN_PROGRESS", "COMPLETE"}

    def __init__(self):
        self.boards_storage = JSONStorage("boards.json")
        self.teams_storage = JSONStorage("teams.json")
        self.users_storage = JSONStorage("users.json")

        self.project_dir = Path(__file__).resolve().parent
        self.out_dir = self.project_dir / "out"
        self.out_dir.mkdir(parents=True, exist_ok=True)

    @staticmethod
    def _parse_request(request: str) -> dict:
        try:
            data = json.loads(request)
        except (json.JSONDecodeError, TypeError) as exc:
            raise ValueError("Request must be valid JSON") from exc

        if not isinstance(data, dict):
            raise ValueError("Request must be a JSON object")

        return data

    @staticmethod
    def _json_response(data) -> str:
        return json.dumps(data)

    @staticmethod
    def _validate_text(value, field: str, max_length: int) -> str:
        if not isinstance(value, str) or not value.strip():
            raise ValueError(f"{field} must be a non-empty string")

        value = value.strip()

        if len(value) > max_length:
            raise ValueError(
                f"{field} cannot exceed {max_length} characters"
            )

        return value

    @staticmethod
    def _now() -> str:
        return datetime.now(timezone.utc).isoformat()

    def _get_team(self, team_id: str) -> dict:
        teams = self.teams_storage.load()

        team = next(
            (item for item in teams if item["id"] == team_id),
            None,
        )

        if team is None:
            raise ValueError("Team not found")

        return team

    def _get_user(self, user_id: str) -> dict:
        users = self.users_storage.load()

        user = next(
            (item for item in users if item["id"] == user_id),
            None,
        )

        if user is None:
            raise ValueError("User not found")

        return user

    def _get_board(self, board_id: str, boards: list = None) -> dict:
        if boards is None:
            boards = self.boards_storage.load()

        board = next(
            (item for item in boards if item["id"] == board_id),
            None,
        )

        if board is None:
            raise ValueError("Board not found")

        return board

    def create_board(self, request: str):
        data = self._parse_request(request)

        name = self._validate_text(data.get("name"), "name", 64)

        description = data.get("description")
        if not isinstance(description, str):
            raise ValueError("description must be a string")

        if len(description) > 128:
            raise ValueError(
                "description cannot exceed 128 characters"
            )

        team_id = self._validate_text(
            data.get("team_id"), "team_id", 64
        )

        self._get_team(team_id)

        boards = self.boards_storage.load()

        duplicate = any(
            board["team_id"] == team_id and board["name"] == name
            for board in boards
        )

        if duplicate:
            raise ValueError(
                "Board name already exists for this team"
            )

        board_id = str(uuid4())

        board = {
            "id": board_id,
            "name": name,
            "description": description,
            "team_id": team_id,
            "creation_time": self._now(),
            "status": "OPEN",
            "end_time": None,
            "tasks": [],
        }

        boards.append(board)
        self.boards_storage.save(boards)

        return self._json_response({"id": board_id})

    def close_board(self, request: str) -> str:
        data = self._parse_request(request)
        board_id = self._validate_text(
            data.get("id"), "id", 64
        )

        boards = self.boards_storage.load()
        board = self._get_board(board_id, boards)

        if board["status"] == "CLOSED":
            raise ValueError("Board is already closed")

        incomplete_tasks = [
            task for task in board.get("tasks", [])
            if task["status"] != "COMPLETE"
        ]

        if incomplete_tasks:
            raise ValueError(
                "Cannot close board: all tasks must be COMPLETE"
            )

        board["status"] = "CLOSED"
        board["end_time"] = self._now()

        self.boards_storage.save(boards)

        return self._json_response({})

    def add_task(self, request: str) -> str:
        data = self._parse_request(request)

        # The base-class example omits the board ID. We require
        # board_id to identify the board that receives this task.
        board_id = self._validate_text(
            data.get("board_id"), "board_id", 64
        )

        title = self._validate_text(
            data.get("title"), "title", 64
        )

        description = data.get("description")
        if not isinstance(description, str):
            raise ValueError("description must be a string")

        if len(description) > 128:
            raise ValueError(
                "description cannot exceed 128 characters"
            )

        user_id = self._validate_text(
            data.get("user_id"), "user_id", 64
        )

        boards = self.boards_storage.load()
        board = self._get_board(board_id, boards)

        if board["status"] != "OPEN":
            raise ValueError("Tasks can only be added to OPEN boards")

        # A task's assignee must be a member of the board's team.
        team = self._get_team(board["team_id"])
        self._get_user(user_id)

        team_member_ids = set(team.get("users", []))
        team_member_ids.add(team["admin"])

        if user_id not in team_member_ids:
            raise ValueError(
                "Task assignee must belong to the board's team"
            )

        if any(
            task["title"] == title
            for task in board.get("tasks", [])
        ):
            raise ValueError("Task title already exists on this board")

        task_id = str(uuid4())

        task = {
            "id": task_id,
            "title": title,
            "description": description,
            "user_id": user_id,
            "creation_time": self._now(),
            "status": "OPEN",
        }

        board.setdefault("tasks", []).append(task)
        self.boards_storage.save(boards)

        return self._json_response({"id": task_id})

    def update_task_status(self, request: str):
        data = self._parse_request(request)

        task_id = self._validate_text(
            data.get("id"), "id", 64
        )
        status = data.get("status")

        if (
    not isinstance(status, str)
    or status not in self.VALID_TASK_STATUSES
):
            raise ValueError(
                "status must be OPEN, IN_PROGRESS, or COMPLETE"
            )

        boards = self.boards_storage.load()

        for board in boards:
            for task in board.get("tasks", []):
                if task["id"] == task_id:
                    if board["status"] != "OPEN":
                        raise ValueError(
                            "Cannot update tasks on a CLOSED board"
                        )

                    task["status"] = status
                    self.boards_storage.save(boards)
                    return self._json_response({})

        raise ValueError("Task not found")

    def list_boards(self, request: str) -> str:
        data = self._parse_request(request)

        team_id = self._validate_text(
            data.get("id"), "id", 64
        )

        self._get_team(team_id)

        boards = self.boards_storage.load()

        result = [
            {
                "id": board["id"],
                "name": board["name"],
            }
            for board in boards
            if board["team_id"] == team_id
            and board["status"] == "OPEN"
        ]

        return self._json_response(result)

    def export_board(self, request: str) -> str:
        data = self._parse_request(request)

        board_id = self._validate_text(
            data.get("id"), "id", 64
        )

        board = self._get_board(board_id)
        team = self._get_team(board["team_id"])

        users = self.users_storage.load()
        users_by_id = {
            user["id"]: user for user in users
        }

        tasks = board.get("tasks", [])

        lines = [
            "=" * 72,
            f"PROJECT BOARD: {board['name']}",
            "=" * 72,
            f"Board ID     : {board['id']}",
            f"Team         : {team['name']}",
            f"Description  : {board['description']}",
            f"Status       : {board['status']}",
            f"Created      : {board['creation_time']}",
            f"Closed       : {board.get('end_time') or 'Not closed'}",
            "",
            f"TASK SUMMARY ({len(tasks)} tasks)",
            "-" * 72,
        ]

        for status in ("OPEN", "IN_PROGRESS", "COMPLETE"):
            count = sum(
                1 for task in tasks if task["status"] == status
            )
            lines.append(f"{status:<15}: {count}")

        lines.extend(["", "TASK DETAILS", "-" * 72])

        if not tasks:
            lines.append("No tasks have been added to this board.")

        for index, task in enumerate(tasks, start=1):
            user = users_by_id.get(task["user_id"], {})
            assignee = user.get("display_name", "Unknown user")

            lines.extend([
                f"{index}. {task['title']}",
                f"   Task ID    : {task['id']}",
                f"   Status     : {task['status']}",
                f"   Assignee   : {assignee}",
                f"   Created    : {task['creation_time']}",
                f"   Description: {task['description']}",
                "",
            ])

        lines.append("=" * 72)
        lines.append("Generated by FactWise Team Project Planner")

        filename = f"board_{board_id}.txt"
        file_path = self.out_dir / filename
        file_path.write_text(
            "\n".join(lines) + "\n",
            encoding="utf-8",
        )

        return self._json_response({"out_file": filename})
