from datetime import datetime

from models.data import LoggedSession, UndoneLog
from factories.records import create_log_row


class LogSessionCommand:
    def __init__(self, service, activity_type, minutes, now=None):
        self.service = service
        self.activity_type = activity_type
        self.minutes = minutes
        self.now = now

    def execute(self, activities, logs, notices):
        calories = self.service.calculate_calories(
            self.activity_type,
            self.minutes,
            activities,
        )

        if calories is None:
            return None

        moment = self.now if self.now is not None else datetime.now()
        logged_at = moment.strftime("%Y-%m-%dT%H:%M:%S")

        entry = create_log_row(
            self.activity_type,
            self.minutes,
            logged_at,
        )

        logs.append(entry)

        week_window = self.service.resolve_period_window(
            "week",
            moment,
        )

        week_total, _ = self.service.sum_burned_calories(
            activities,
            logs,
            week_window.start,
            week_window.end,
            announce_unknown=False,
        )

        new_notices = self.service.build_notices(
            self.activity_type,
            self.minutes,
            calories,
            week_total,
            logged_at,
        )

        notices.extend(new_notices)

        return LoggedSession(
            entry=entry,
            calories=calories,
            week_total=week_total,
            logs=logs,
            notices=notices,
        )


class UndoLogCommand:
    def execute(self, logs):
        if not logs:
            return None

        removed = logs.pop()

        return UndoneLog(entry=removed)