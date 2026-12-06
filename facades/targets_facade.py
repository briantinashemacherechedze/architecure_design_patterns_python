import json
from datetime import datetime, timedelta

from adapters.macros_adapter import MacrosAdapter
from factories.records import (
    burned_calories,
    create_log_records,
    create_period_request,
    create_targets_response,
    create_user_records,
)
from models.const import LIFESTYLE_ACTIVITY, MIN_CAL_PER_WEEK
from models.enums import ActivityLevel, Gender, Period


class TargetsFacadeError(Exception):
    def __init__(self, message, status_code):
        super().__init__(message)
        self.status_code = status_code


class TargetsFacade:
    def __init__(self, macros_adapter=None):
        self.macros_adapter = macros_adapter or MacrosAdapter()

    def get_daily_targets(self, period):
        try:
            period_request = create_period_request(period)
            selected_period = Period(period_request.period)
        except (ValueError, TypeError) as error:
            raise TargetsFacadeError(
                "period must be day, week or month", 400
            ) from error

        now = datetime.now()

        if selected_period == Period.DAY:
            start = now - timedelta(days=1)
        elif selected_period == Period.WEEK:
            start = now - timedelta(days=7)
        else:
            start = now - timedelta(days=30)

        try:
            with open("data/user.json", "r") as file:
                user_data = json.load(file)
        except Exception as error:
            raise TargetsFacadeError("user is not saved", 400) from error

        required_fields = (
            "age",
            "gender",
            "weight_kg",
            "height_cm",
            "goal",
        )

        if not isinstance(user_data, dict) or any(
            key not in user_data for key in required_fields
        ):
            raise TargetsFacadeError("saved user is missing details", 400)

        try:
            user = create_user_records(user_data)[0]
        except (TypeError, ValueError) as error:
            raise TargetsFacadeError("saved user is missing details", 400) from error

        try:
            gender = Gender(user.gender)
        except ValueError as error:
            raise TargetsFacadeError(
                "saved user gender is not supported", 400
            ) from error

        try:
            with open("data/logs.json", "r") as file:
                logs = create_log_records(json.load(file))
        except Exception:
            logs = []

        with open("data/activities.json", "r") as file:
            activities = json.load(file)

        total = 0

        for item in logs:
            when = datetime.strptime(
                item.logged_at,
                "%Y-%m-%dT%H:%M:%S",
            )

            if when < start or when > now:
                continue

            for activity in activities:
                if activity["name"] == item.type:
                    total += burned_calories(
                        activity["calories_per_60_min"],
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

        api_activity = self.macros_adapter.get_api_activity(level)

        try:
            payload = self.macros_adapter.get_daily_targets(user, level)
        except Exception as error:
            raise TargetsFacadeError("could not load daily targets", 502) from error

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
