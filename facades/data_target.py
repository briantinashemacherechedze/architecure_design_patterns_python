
import json
from datetime import datetime, timedelta

from adapters.database import DatabaseAdapter
from adapters.macros import MacrosAdapter
from factories.records import (
    burned_calories,
    create_period_request,
    create_targets_response,
)
from models.const import LIFESTYLE_ACTIVITY, MIN_CAL_PER_WEEK
from models.enums import ActivityLevel, Gender, Period


class DataTargetFacadeError(Exception):
    def __init__(self, message, status_code):
        super().__init__(message)
        self.status_code = status_code


class DataTargetFacade:
    def __init__(self):
        self.database = DatabaseAdapter.get_instance()
        self.macros = MacrosAdapter.get_instance()

    def get_activities(self):
        return self.database.get_activities()

    def save_activities(self, activities):
        self.database.save_activities(activities)

    def get_logs(self):
        return self.database.get_logs()

    def save_logs(self, logs):
        self.database.save_logs(logs)

    def get_notices(self):
        return self.database.get_notices()

    def save_notices(self, notices):
        self.database.save_notices(notices)

    def get_user(self):
        return self.database.get_user()

    def save_user(self, user):
        self.database.save_user(user)

    def get_targets(
        self,
        age,
        gender,
        weight_kg,
        height_cm,
        level,
        goal,
    ):
        return self.macros.get_targets(
            age,
            gender,
            weight_kg,
            height_cm,
            level,
            goal,
        )

    def get_daily_targets(self, period):
        try:
            period_request = create_period_request(period)
            selected_period = Period(period_request.period)
        except (ValueError, TypeError) as error:
            raise DataTargetFacadeError(
                "period must be day, week or month", 400
            ) from error

        now = datetime.now()

        if selected_period == Period.DAY:
            start = now - timedelta(days=1)
        elif selected_period == Period.WEEK:
            start = now - timedelta(days=7)
        else:
            start = now - timedelta(days=30)

        user = self.get_user()

        if user is None:
            raise DataTargetFacadeError("user is not saved", 400)

        try:
            gender = Gender(user.gender)
        except (ValueError, TypeError) as error:
            raise DataTargetFacadeError(
                "saved user gender is not supported", 400
            ) from error

        logs = self.get_logs()
        activities = self.get_activities()

        total = 0

        for item in logs:
            when = datetime.strptime(
                item.logged_at,
                "%Y-%m-%dT%H:%M:%S",
            )

            if when < start or when > now:
                continue

            for activity in activities:
                if activity.name == item.type:
                    total += burned_calories(
                        activity.calories_per_60_min,
                        float(item.minutes),
                    )
                    break

        if selected_period == Period.DAY:
            weekly_calories = total * 7
        elif selected_period == Period.WEEK:
            weekly_calories = total
        else:
            weekly_calories = int(round(total * 7 / 30))

        level = ActivityLevel.NOT_ACTIVE

        ordered_levels = (
            ActivityLevel.NOT_ACTIVE,
            ActivityLevel.LITTLE_ACTIVITY,
            ActivityLevel.MODERATE,
            ActivityLevel.ACTIVE,
            ActivityLevel.VERY_ACTIVE,
        )

        for activity_level in ordered_levels:
            band = LIFESTYLE_ACTIVITY[activity_level][gender]

            if weekly_calories >= band[MIN_CAL_PER_WEEK]:
                level = activity_level

        try:
            payload = self.get_targets(
                user.age,
                user.gender,
                user.weight_kg,
                user.height_cm,
                level,
                user.goal,
            )
        except Exception as error:
            raise DataTargetFacadeError(
                "could not load daily targets", 502
            ) from error

        api_activity = self.macros.get_api_activity(level)

        return create_targets_response(
            period_request.period,
            total,
            weekly_calories,
            level.value.replace("_", " "),
            api_activity,
            payload.get("daily_targets"),
            payload.get("bmr"),
            payload.get("tdee"),
        )
