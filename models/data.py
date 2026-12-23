
from dataclasses import dataclass, asdict
from typing import Any


@dataclass
class LogRequest:
    type: str
    minutes: float


@dataclass
class ActivityRequest:
    name: str
    calories_per_60_min: float


@dataclass
class PeriodRequest:
    period: str


@dataclass
class UserRequest:
    age: float
    gender: str
    weight_kg: float
    height_cm: float
    goal: str


@dataclass
class LogResponse:
    type: str
    minutes: float
    calories: int
    logged_at: str
    weekly_calories: int
    weekly_goal: int
    goal_reached: bool


@dataclass
class ActivityResponse:
    name: str
    calories_per_60_min: float


@dataclass
class CaloriesLog:
    type: str
    minutes: float
    logged_at: str
    calories: int


@dataclass
class CaloriesResponse:
    period: str
    window_from: str
    window_to: str
    total_calories: int
    count: int
    logs: list[CaloriesLog]

    def to_dict(self):
        return {
            "period": self.period,
            "from": self.window_from,
            "to": self.window_to,
            "total_calories": self.total_calories,
            "count": self.count,
            "logs": [asdict(log) for log in self.logs],
        }


@dataclass
class UserProfileResponse:
    age: float
    gender: str
    weight_kg: float
    height_cm: float
    goal: str


@dataclass
class TargetsResponse:
    period: str
    calories_burned: int
    weekly_calories: int
    activity_level: str
    activity: str
    daily_targets: dict[str, Any] | None
    bmr: int | None
    tdee: int | None


@dataclass
class RequestStatsResponse:
    count: int
    last_path: str | None
    last_seconds: float | None


@dataclass
class ErrorResponse:
    error: str


@dataclass
class LogRow:
    type: str
    minutes: float
    logged_at: str


@dataclass
class ActivityRecord:
    name: str
    calories_per_60_min: float


@dataclass
class UserRecord:
    age: float
    gender: str
    weight_kg: float
    height_cm: float
    goal: str


@dataclass
class ActivityLogged:
    event: str
    type: str
    minutes: float
    calories: int
    at: str


@dataclass
class WeeklyGoalReached:
    event: str
    calories: int
    goal: int
    at: str

@dataclass
class MacrosQuery:
    age: float
    gender: str
    weight_kg: float
    height_cm: float
    activity: str
    goal: str


@dataclass
class PeriodWindow:
    period: str
    start: Any
    end: Any


@dataclass
class LoggedSession:
    entry: LogRow
    calories: int
    week_total: int
    logs: list[LogRow]
    notices: list[Any]


@dataclass
class UndoneLog:
    entry: LogRow