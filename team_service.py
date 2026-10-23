
import json
from datetime import datetime, timezone
from uuid import uuid4

from team_base import TeamBase
from storage import JSONStorage


class TeamService(TeamBase):
    """Concrete implementation of the FactWise team APIs."""

    def __init__(self):
        self.teams_storage = JSONStorage("teams.json")
        self.users_storage = JSONStorage("users.json")

    @staticmethod
    def _parse_request(request: str) -> dict:
        """Parse and validate a JSON request object."""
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

    def _get_user(self, user_id: str) -> dict:
        """Return an existing user or raise an error."""
        users = self.users_storage.load()

        user = next(
            (item for item in users if item["id"] == user_id),
            None,
        )

        if user is None:
            raise ValueError(f"User not found: {user_id}")

        return user

    def _get_team(self, team_id: str, teams: list = None) -> dict:
        """Return an existing team or raise an error."""
        if teams is None:
            teams = self.teams_storage.load()

        team = next(
            (item for item in teams if item["id"] == team_id),
            None,
        )

        if team is None:
            raise ValueError(f"Team not found: {team_id}")

        return team

    def create_team(self, request: str) -> str:
        data = self._parse_request(request)

        name = self._validate_text(data.get("name"), "name", 64)
        description = data.get("description")

        if not isinstance(description, str):
            raise ValueError("description must be a string")

        if len(description) > 128:
            raise ValueError(
                "description cannot exceed 128 characters"
            )

        admin_id = self._validate_text(data.get("admin"), "admin", 64)

        # The administrator must already exist.
        self._get_user(admin_id)

        teams = self.teams_storage.load()

        if any(team["name"] == name for team in teams):
            raise ValueError("Team name already exists")

        team_id = str(uuid4())

        team = {
            "id": team_id,
            "name": name,
            "description": description,
            "admin": admin_id,
            "users": [],
            "creation_time": datetime.now(timezone.utc).isoformat(),
        }

        teams.append(team)
        self.teams_storage.save(teams)

        return self._json_response({"id": team_id})

    def list_teams(self) -> str:
        teams = self.teams_storage.load()

        result = [
            {
                "name": team["name"],
                "description": team["description"],
                "creation_time": team["creation_time"],
                "admin": team["admin"],
            }
            for team in teams
        ]

        return self._json_response(result)

    def describe_team(self, request: str) -> str:
        data = self._parse_request(request)
        team_id = self._validate_text(data.get("id"), "id", 64)

        team = self._get_team(team_id)

        result = {
            "name": team["name"],
            "description": team["description"],
            "creation_time": team["creation_time"],
            "admin": team["admin"],
        }

        return self._json_response(result)

    def update_team(self, request: str) -> str:
        data = self._parse_request(request)
        team_id = self._validate_text(data.get("id"), "id", 64)
        updates = data.get("team")

        if not isinstance(updates, dict):
            raise ValueError("'team' must be a JSON object")

        teams = self.teams_storage.load()
        team = self._get_team(team_id, teams)

        # Validate all changes before saving anything.
        new_name = team["name"]
        new_description = team["description"]
        new_admin = team["admin"]

        if "name" in updates:
            new_name = self._validate_text(
                updates["name"], "name", 64
            )

            if any(
                other["id"] != team_id
                and other["name"] == new_name
                for other in teams
            ):
                raise ValueError("Team name already exists")

        if "description" in updates:
            new_description = updates["description"]

            if not isinstance(new_description, str):
                raise ValueError("description must be a string")

            if len(new_description) > 128:
                raise ValueError(
                    "description cannot exceed 128 characters"
                )

        if "admin" in updates:
            new_admin = self._validate_text(
                updates["admin"], "admin", 64
            )
            self._get_user(new_admin)

        team["name"] = new_name
        team["description"] = new_description
        team["admin"] = new_admin

        self.teams_storage.save(teams)

        return self._json_response({})

    def add_users_to_team(self, request: str):
        data = self._parse_request(request)
        team_id = self._validate_text(data.get("id"), "id", 64)
        user_ids = data.get("users")

        if not isinstance(user_ids, list):
            raise ValueError("users must be a list")

        if len(user_ids) > 50:
            raise ValueError("At most 50 users can be added per request")

        if any(not isinstance(uid, str) or not uid.strip()
               for uid in user_ids):
            raise ValueError("Every user ID must be a non-empty string")

        if len(set(user_ids)) != len(user_ids):
            raise ValueError("Duplicate user IDs in request")

        teams = self.teams_storage.load()
        team = self._get_team(team_id, teams)

        # Validate every user before changing the team.
        for user_id in user_ids:
            self._get_user(user_id)

        existing_members = set(team.get("users", []))

        if any(uid in existing_members for uid in user_ids):
            raise ValueError("A user is already a member of this team")

        team["users"] = list(team.get("users", [])) + user_ids
        self.teams_storage.save(teams)

        return self._json_response({})

    def remove_users_from_team(self, request: str):
        data = self._parse_request(request)
        team_id = self._validate_text(data.get("id"), "id", 64)
        user_ids = data.get("users")

        if not isinstance(user_ids, list):
            raise ValueError("users must be a list")

        if len(user_ids) > 50:
            raise ValueError("At most 50 users can be removed per request")

        if any(not isinstance(uid, str) or not uid.strip()
               for uid in user_ids):
            raise ValueError("Every user ID must be a non-empty string")

        if len(set(user_ids)) != len(user_ids):
            raise ValueError("Duplicate user IDs in request")

        teams = self.teams_storage.load()
        team = self._get_team(team_id, teams)

        # Do not allow removal of the team administrator.
        if team["admin"] in user_ids:
            raise ValueError("The team administrator cannot be removed")

        existing_members = set(team.get("users", []))

        missing_members = [
            uid for uid in user_ids if uid not in existing_members
        ]

        if missing_members:
            raise ValueError(
                f"Users are not members of this team: {missing_members}"
            )

        team["users"] = [
            uid for uid in team.get("users", [])
            if uid not in set(user_ids)
        ]

        self.teams_storage.save(teams)

        return self._json_response({})

    def list_team_users(self, request: str):
        data = self._parse_request(request)
        team_id = self._validate_text(data.get("id"), "id", 64)

        team = self._get_team(team_id)

        users = self.users_storage.load()
        users_by_id = {user["id"]: user for user in users}

        # Include the admin, even if not explicitly in the users list.
        member_ids = list(dict.fromkeys(
            [team["admin"]] + team.get("users", [])
        ))

        result = []

        for user_id in member_ids:
            user = users_by_id.get(user_id)

            if user is None:
                raise ValueError(
                    f"Team references a nonexistent user: {user_id}"
                )

            result.append({
                "id": user["id"],
                "name": user["name"],
                "display_name": user["display_name"],
            })

        return self._json_response(result)
