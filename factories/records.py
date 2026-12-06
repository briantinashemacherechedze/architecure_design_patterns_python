from dataclasses import asdict

from models.const import WEEKLY_GOAL
from models.data import (
    ActivityLogged,
    ActivityRecord,
    ActivityRequest,
    ActivityResponse,
    CaloriesLog,
    ErrorResponse,
    LogRequest,
    LogResponse,
    LogRow,
    MacrosQuery,
    PeriodRequest,
    RequestStatsResponse,
    TargetsResponse,
    UserProfileResponse,
    UserRecord,
    UserRequest,
    WeeklyGoalReached,
)

# Request factories


def create_log_request(data):
    return LogRequest(**data)


def create_activity_request(data):
    return ActivityRequest(**data)


def create_period_request(period):
    return PeriodRequest(period=period)


def create_user_request(data):
    return UserRequest(**data)


# Record factories


def create_log_row(activity_type, minutes, logged_at):
    return LogRow(
        type=activity_type,
        minutes=minutes,
        logged_at=logged_at,
    )


def create_log_records(data):
    return [LogRow(**item) for item in data]


def create_activity_record(name, calories_per_60_min):
    return ActivityRecord(
        name=name,
        calories_per_60_min=calories_per_60_min,
    )


def create_activity_records(data):
    return [ActivityRecord(**item) for item in data]


def create_notice_records(data):
    notice_records = []

    for item in data:
        if item["event"] == "weekly_goal_reached":
            notice_records.append(WeeklyGoalReached(**item))
        else:
            notice_records.append(ActivityLogged(**item))

    return notice_records


def create_user_records(data):
    return [UserRecord(**data)]


# Notice factories


def create_activity_logged(activity_type, minutes, calories, at):
    return ActivityLogged(
        event="activity_logged",
        type=activity_type,
        minutes=minutes,
        calories=calories,
        at=at,
    )


def create_weekly_goal_reached(calories, at):
    return WeeklyGoalReached(
        event="weekly_goal_reached",
        calories=calories,
        goal=WEEKLY_GOAL,
        at=at,
    )


# Response factories


def create_log_response(
    activity_type,
    minutes,
    calories,
    logged_at,
    weekly_calories,
    weekly_goal,
    goal_reached,
):
    return LogResponse(
        type=activity_type,
        minutes=minutes,
        calories=calories,
        logged_at=logged_at,
        weekly_calories=weekly_calories,
        weekly_goal=weekly_goal,
        goal_reached=goal_reached,
    )


def create_activity_response(name, calories_per_60_min):
    return ActivityResponse(
        name=name,
        calories_per_60_min=calories_per_60_min,
    )


def create_calories_log(activity_type, minutes, logged_at, calories):
    return CaloriesLog(
        type=activity_type,
        minutes=minutes,
        logged_at=logged_at,
        calories=calories,
    )


def create_user_profile_response(
    age,
    gender,
    weight_kg,
    height_cm,
    goal,
):
    return UserProfileResponse(
        age=age,
        gender=gender,
        weight_kg=weight_kg,
        height_cm=height_cm,
        goal=goal,
    )


def create_targets_response(
    period,
    calories_burned,
    weekly_calories,
    activity_level,
    activity,
    daily_targets,
    bmr,
    tdee,
):
    return TargetsResponse(
        period=period,
        calories_burned=calories_burned,
        weekly_calories=weekly_calories,
        activity_level=activity_level,
        activity=activity,
        daily_targets=daily_targets,
        bmr=bmr,
        tdee=tdee,
    )


def create_request_stats_response(requests):
    return RequestStatsResponse(
        count=requests["count"],
        last_path=requests["last_path"],
        last_seconds=requests["last_seconds"],
    )


def create_error(error):
    return ErrorResponse(error=error)


# Macros API query factory


def create_macros_query(
    age,
    gender,
    weight_kg,
    height_cm,
    activity,
    goal,
):
    return MacrosQuery(
        age=age,
        gender=gender,
        weight_kg=weight_kg,
        height_cm=height_cm,
        activity=activity,
        goal=goal,
    )


# Calories calculation


def burned_calories(calories_per_60_min, minutes):
    return int(round(calories_per_60_min * minutes / 60))


# Convert records to dictionaries when saving JSON


def records_to_dict(records):
    return [asdict(record) for record in records]
