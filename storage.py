
import json
from pathlib import Path
from threading import RLock


class JSONStorage:
    """Read and write JSON data in the project's db directory."""

    def __init__(self, filename: str):
        project_dir = Path(__file__).resolve().parent
        self.db_dir = project_dir / "db"
        self.db_dir.mkdir(parents=True, exist_ok=True)

        self.file_path = self.db_dir / filename
        self.lock = RLock()

        if not self.file_path.exists():
            self.save([])

    def load(self) -> list:
        """Load records from the JSON file."""
        with self.lock:
            try:
                with self.file_path.open("r", encoding="utf-8") as file:
                    data = json.load(file)
            except json.JSONDecodeError as exc:
                raise ValueError(
                    f"Invalid JSON data in {self.file_path.name}"
                ) from exc

            if not isinstance(data, list):
                raise ValueError(
                    f"{self.file_path.name} must contain a JSON list"
                )

            return data

    def save(self, records: list) -> None:
        """Write records to the JSON file."""
        with self.lock:
            temporary_path = self.file_path.with_suffix(".tmp")

            with temporary_path.open("w", encoding="utf-8") as file:
                json.dump(records, file, indent=2, ensure_ascii=False)

            temporary_path.replace(self.file_path)
