
from datetime import datetime

from factories.records import (
    burned_calories,
    create_calories_log,
    create_activity_logged,
    create_weekly_goal_reached,
)
from models.const import LIFESTYLE_ACTIVITY, MIN_CAL_PER_WEEK, WEEKLY_GOAL
from models.data import PeriodWindow
from models.enums import ActivityLevel, Gender, Period

from rules.strategies import (
    DayPeriodStrategy,
    WeekPeriodStrategy,
    MonthPeriodStrategy,
)
from rules.commands import LogSessionCommand, UndoLogCommand


class BusinessRulesService:
    def __init__(self):
        self._period_strategies = {
            Period.DAY: DayPeriodStrategy(),
            Period.WEEK: WeekPeriodStrategy(),
            Period.MONTH: MonthPeriodStrategy(),
        }

    def resolve_period_window(self, period, now=None):
        try:
            selected_period = Period(period)
        except (ValueError, TypeError):
            return None

        strategy = self._period_strategies.get(selected_period)

        if strategy is None:
            return None

        moment = now if now is not None else datetime.now()
        start, end = strategy.window(moment)

        return PeriodWindow(
            period=selected_period.value,
            start=start,
            end=end,
        )

    def scale_weekly_calories(self, period, total):
        try:
            selected_period = Period(period)
        except (ValueError, TypeError):
            return None

        strategy = self._period_strategies.get(selected_period)

        if strategy is None:
            return None

        return strategy.weekly(total)

    def sum_burned_calories(
        self,
        activities,
        logs,
        start,
        end,
        announce_unknown=True,
    ):
        matched = []
        total = 0

        for item in logs:
            when = datetime.strptime(
                item.logged_at,
                "%Y-%m-%dT%H:%M:%S",
            )

            if when < start or when > end:
                continue

            per_hour = self._per_hour(item.type, activities)

            if per_hour is None:
                if announce_unknown:
                    print("skipping unknown activity", item.type)
                continue

            burned = burned_calories(
                per_hour,
                float(item.minutes),
            )

            total += burned

            matched.append(
                create_calories_log(
                    item.type,
                    item.minutes,
                    item.logged_at,
                    burned,
                )
            )

        return total, matched

    def choose_lifestyle(self, weekly_calories, gender):
        try:
            selected_gender = Gender(gender)
        except (ValueError, TypeError):
            return ActivityLevel.NOT_ACTIVE

        level = ActivityLevel.NOT_ACTIVE

        ordered_levels = (
            ActivityLevel.NOT_ACTIVE,
            ActivityLevel.LITTLE_ACTIVITY,
            ActivityLevel.MODERATE,
            ActivityLevel.ACTIVE,
            ActivityLevel.VERY_ACTIVE,
        )

        for activity_level in ordered_levels:
            band = LIFESTYLE_ACTIVITY[activity_level][selected_gender]

            if weekly_calories >= band[MIN_CAL_PER_WEEK]:
                level = activity_level

        return level

    def calculate_calories(self, activity_type, minutes, activities):
        per_hour = self._per_hour(activity_type, activities)

        if per_hour is None:
            return None

        return burned_calories(per_hour, minutes)

    def build_notices(
        self,
        activity_type,
        minutes,
        calories,
        week_total,
        logged_at,
    ):
        notices = [
            create_activity_logged(
                activity_type,
                minutes,
                calories,
                logged_at,
            )
        ]

        if week_total >= WEEKLY_GOAL:
            notices.append(
                create_weekly_goal_reached(
                    week_total,
                    logged_at,
                )
            )
            print("weekly goal reached", week_total)

        return notices

    def log_session(
        self,
        activities,
        logs,
        notices,
        activity_type,
        minutes,
        now=None,
    ):
        command = LogSessionCommand(
            self,
            activity_type,
            minutes,
            now,
        )

        return command.execute(activities, logs, notices)

    def undo_last(self, logs):
        command = UndoLogCommand()
        return command.execute(logs)

    def _per_hour(self, activity_type, activities):
        for activity in activities:
            if activity.name == activity_type:
                return activity.calories_per_60_min

        return None
