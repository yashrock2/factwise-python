
import json
from datetime import datetime, timezone
from uuid import uuid4

from user_base import UserBase
from storage import JSONStorage


class UserService(UserBase):
    """Concrete implementation of the FactWise user APIs."""

    def __init__(self):
        self.users_storage = JSONStorage("users.json")
        self.teams_storage = JSONStorage("teams.json")

    @staticmethod
    def _parse_request(request: str) -> dict:
        """Convert JSON input into a Python dictionary."""
        try:
            data = json.loads(request)
        except (json.JSONDecodeError, TypeError) as exc:
            raise ValueError("Request must be valid JSON") from exc

        if not isinstance(data, dict):
            raise ValueError("Request must be a JSON object")

        return data

    @staticmethod
    def _json_response(data) -> str:
        """Convert Python data into a JSON response string."""
        return json.dumps(data)

    @staticmethod
    def _validate_text(value, field: str, max_length: int) -> str:
        """Validate a required text field."""
        if not isinstance(value, str) or not value.strip():
            raise ValueError(f"{field} must be a non-empty string")

        value = value.strip()

        if len(value) > max_length:
            raise ValueError(
                f"{field} cannot exceed {max_length} characters"
            )

        return value

    def create_user(self, request: str) -> str:
        data = self._parse_request(request)

        name = self._validate_text(data.get("name"), "name", 64)
        display_name = self._validate_text(
            data.get("display_name"), "display_name", 64
        )

        users = self.users_storage.load()

        # Usernames must be unique.
        if any(user["name"] == name for user in users):
            raise ValueError("Username already exists")

        user_id = str(uuid4())
        creation_time = datetime.now(timezone.utc).isoformat()

        user = {
            "id": user_id,
            "name": name,
            "display_name": display_name,
            "description": "",
            "creation_time": creation_time,
        }

        users.append(user)
        self.users_storage.save(users)

        return self._json_response({"id": user_id})

    def list_users(self) -> str:
        users = self.users_storage.load()

        result = [
            {
                "name": user["name"],
                "display_name": user["display_name"],
                "creation_time": user["creation_time"],
            }
            for user in users
        ]

        return self._json_response(result)

    def describe_user(self, request: str) -> str:
        data = self._parse_request(request)
        user_id = self._validate_text(data.get("id"), "id", 64)

        users = self.users_storage.load()

        user = next(
            (item for item in users if item["id"] == user_id),
            None,
        )

        if user is None:
            raise ValueError("User not found")

        result = {
            "name": user["name"],
            "description": user.get("description", ""),
            "creation_time": user["creation_time"],
        }

        return self._json_response(result)

    def update_user(self, request: str) -> str:
        data = self._parse_request(request)
        user_id = self._validate_text(data.get("id"), "id", 64)
        updates = data.get("user")

        if not isinstance(updates, dict):
            raise ValueError("'user' must be a JSON object")

        # The assessment explicitly prohibits username changes.
        if "name" in updates:
            raise ValueError("Username cannot be updated")

        if "display_name" not in updates:
            raise ValueError("display_name is required")

        display_name = self._validate_text(
            updates["display_name"], "display_name", 128
        )

        users = self.users_storage.load()

        user = next(
            (item for item in users if item["id"] == user_id),
            None,
        )

        if user is None:
            raise ValueError("User not found")

        user["display_name"] = display_name
        self.users_storage.save(users)

        return self._json_response({})

    def get_user_teams(self, request: str) -> str:
        data = self._parse_request(request)
        user_id = self._validate_text(data.get("id"), "id", 64)

        users = self.users_storage.load()

        if not any(user["id"] == user_id for user in users):
            raise ValueError("User not found")

        teams = self.teams_storage.load()
        result = []

        for team in teams:
            member_ids = team.get("users", [])

            # The team administrator is also considered a team member.
            is_member = (
                user_id == team.get("admin")
                or user_id in member_ids
            )

            if is_member:
                result.append({
                    "name": team["name"],
                    "description": team.get("description", ""),
                    "creation_time": team["creation_time"],
                })

        return self._json_response(result)
