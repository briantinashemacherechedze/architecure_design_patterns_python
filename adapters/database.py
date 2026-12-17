import json
from pathlib import Path

from factories.records import (
    create_activity_records,
    create_log_records,
    create_notice_records,
    create_user_records,
    records_to_dict,
)


class DatabaseAdapterError(Exception):
    pass


class DatabaseAdapter:
    _instance = None

    def __init__(self):
        self.data_dir = Path(__file__).resolve().parent.parent / "data"

    @classmethod
    def get_instance(cls):
        if cls._instance is None:
            cls._instance = cls()
        return cls._instance

    def read(self, filename):
        path = self.data_dir / filename
        try:
            with open(path, "r", encoding="utf-8") as file:
                return file.read()
        except Exception as error:
            raise DatabaseAdapterError(
                f"could not read {filename}"
            ) from error

    def read_json(self, filename):
        try:
            return json.loads(self.read(filename))
        except DatabaseAdapterError:
            if filename in ("logs.json", "notices.json"):
                return []
            raise
        except json.JSONDecodeError as error:
            raise DatabaseAdapterError(
                f"invalid JSON in {filename}"
            ) from error

    def write(self, filename, content):
        path = self.data_dir / filename
        try:
            with open(path, "w", encoding="utf-8") as file:
                file.write(content)
        except Exception as error:
            raise DatabaseAdapterError(
                f"could not write {filename}"
            ) from error

    def write_json(self, filename, data):
        self.write(filename, json.dumps(data, indent=2))

    def get_activities(self):
        return create_activity_records(
            self.read_json("activities.json")
        )

    def save_activities(self, activities):
        self.write_json(
            "activities.json",
            records_to_dict(activities),
        )

    def get_logs(self):
        return create_log_records(self.read_json("logs.json"))

    def save_logs(self, logs):
        self.write_json("logs.json", records_to_dict(logs))

    def get_notices(self):
        return create_notice_records(self.read_json("notices.json"))

    def save_notices(self, notices):
        self.write_json("notices.json", records_to_dict(notices))

    def get_user(self):
        try:
            data = self.read_json("user.json")
        except DatabaseAdapterError:
            return None

        return create_user_records(data)[0]

    def save_user(self, user):
        self.write_json(
            "user.json",
            records_to_dict([user])[0],
        )