
from datetime import datetime, timedelta

from flask import Flask, jsonify, request

from models.data import *
from models.enums import ActivityLevel, Gender, Period
from models.const import WEEKLY_GOAL
from factories.records import *
from builders.calories_response import CaloriesResponseBuilder
from facades.data_target import (
    DataTargetFacade,
    DataTargetFacadeError,
)

from rules.business_rules import BusinessRulesService


app = Flask(__name__)

data_target_facade = DataTargetFacade()
business_rules = BusinessRulesService()

REQUESTS = {
    "count": 0,
    "last_path": None,
    "last_seconds": None,
}


def error_response(message, status):
    response = create_error(message)
    return jsonify(records_to_dict([response])[0]), status


def _log_activity():
    print("got a log request")
    body = request.get_json(silent=True)

    if not isinstance(body, dict):
        return error_response("body must be a json object", 400)

    activity_type = body.get("type")
    minutes = body.get("minutes")

    if activity_type is None or minutes is None:
        return error_response("type and minutes are required", 400)

    try:
        minutes = float(minutes)
    except (TypeError, ValueError):
        return error_response("minutes must be a number", 400)

    if minutes <= 0:
        return error_response("minutes must be greater than 0", 400)

    if minutes == int(minutes):
        minutes = int(minutes)

    log_request = create_log_request({
        "type": activity_type,
        "minutes": minutes,
    })

    activities = data_target_facade.get_activities()

    found = None
    for activity in activities:
        if activity.name == log_request.type:
            found = activity
            break

    if found is None:
        return error_response("unknown activity", 400)

    calories = burned_calories(
        found.calories_per_60_min,
        log_request.minutes,
    )

    logs = data_target_facade.get_logs()

    logged_at = datetime.now().strftime("%Y-%m-%dT%H:%M:%S")

    entry = create_log_row(
        log_request.type,
        log_request.minutes,
        logged_at,
    )
    logs.append(entry)

    data_target_facade.save_logs(logs)

    print("saved", entry, "burned", calories)

    now = datetime.now()
    week_start = now - timedelta(days=7)
    week_total = 0

    for item in logs:
        when = datetime.strptime(
            item.logged_at,
            "%Y-%m-%dT%H:%M:%S",
        )

        if when < week_start or when > now:
            continue

        per_hour = None
        for activity in activities:
            if activity.name == item.type:
                per_hour = activity.calories_per_60_min
                break

        if per_hour is None:
            continue

        week_total += burned_calories(
            per_hour,
            float(item.minutes),
        )

    notices = data_target_facade.get_notices()

    notices.append(
        create_activity_logged(
            entry.type,
            entry.minutes,
            calories,
            entry.logged_at,
        )
    )

    if week_total >= WEEKLY_GOAL:
        notices.append(
            create_weekly_goal_reached(
                week_total,
                entry.logged_at,
            )
        )
        print("weekly goal reached", week_total)

    data_target_facade.save_notices(notices)

    response = create_log_response(
        entry.type,
        entry.minutes,
        calories,
        entry.logged_at,
        week_total,
        WEEKLY_GOAL,
        week_total >= WEEKLY_GOAL,
    )

    return jsonify(records_to_dict([response])[0]), 201


@app.route("/log", methods=["POST"])
def log_activity():
    started = datetime.now()
    REQUESTS["count"] += 1
    REQUESTS["last_path"] = request.path

    try:
        return _log_activity()
    finally:
        REQUESTS["last_seconds"] = (
            datetime.now() - started
        ).total_seconds()
        print(
            "request",
            REQUESTS["count"],
            request.path,
            REQUESTS["last_seconds"],
        )


@app.route("/log/undo", methods=["POST"])
def undo_log():
    started = datetime.now()
    REQUESTS["count"] += 1
    REQUESTS["last_path"] = request.path

    try:
        print("undo last log")

        logs = data_target_facade.get_logs()

        result = business_rules.undo_last(logs)

        if result is None:
            return error_response("nothing to undo", 400)

        data_target_facade.save_logs(logs)

        print("undid", result.entry)
        return jsonify(records_to_dict([result.entry])[0]), 200

    finally:
        REQUESTS["last_seconds"] = (
            datetime.now() - started
        ).total_seconds()
        print(
            "request",
            REQUESTS["count"],
            request.path,
            REQUESTS["last_seconds"],
        )



@app.route("/notices", methods=["GET"])
def list_notices():
    started = datetime.now()
    REQUESTS["count"] += 1
    REQUESTS["last_path"] = request.path

    try:
        print("got a notices request")

        notices = data_target_facade.get_notices()

        return jsonify(records_to_dict(notices))

    finally:
        REQUESTS["last_seconds"] = (
            datetime.now() - started
        ).total_seconds()
        print(
            "request",
            REQUESTS["count"],
            request.path,
            REQUESTS["last_seconds"],
        )


@app.route("/stats", methods=["GET"])
def stats():
    started = datetime.now()
    REQUESTS["count"] += 1
    REQUESTS["last_path"] = request.path

    try:
        print("got a stats request")

        response = create_request_stats_response(REQUESTS)
        return jsonify(records_to_dict([response])[0])

    finally:
        REQUESTS["last_seconds"] = (
            datetime.now() - started
        ).total_seconds()
        print(
            "request",
            REQUESTS["count"],
            request.path,
            REQUESTS["last_seconds"],
        )


@app.route("/activities", methods=["GET"])
def list_activities():
    started = datetime.now()
    REQUESTS["count"] += 1
    REQUESTS["last_path"] = request.path

    try:
        print("got an activities list request")

        activities = data_target_facade.get_activities()

        return jsonify(records_to_dict(activities))

    finally:
        REQUESTS["last_seconds"] = (
            datetime.now() - started
        ).total_seconds()
        print(
            "request",
            REQUESTS["count"],
            request.path,
            REQUESTS["last_seconds"],
        )


@app.route("/activities", methods=["POST"])
def add_activity():
    started = datetime.now()
    REQUESTS["count"] += 1
    REQUESTS["last_path"] = request.path

    try:
        return _add_activity()

    finally:
        REQUESTS["last_seconds"] = (
            datetime.now() - started
        ).total_seconds()
        print(
            "request",
            REQUESTS["count"],
            request.path,
            REQUESTS["last_seconds"],
        )


def _add_activity():
    print("got an add activity request")

    body = request.get_json(silent=True)

    if not isinstance(body, dict):
        return error_response("body must be a json object", 400)

    name = body.get("name")
    calories_per_60_min = body.get("calories_per_60_min")

    if name is None or calories_per_60_min is None:
        return error_response(
            "name and calories_per_60_min are required",
            400,
        )

    if not isinstance(name, str) or name.strip() == "":
        return error_response(
            "name must be a non-empty string",
            400,
        )

    name = name.strip()

    try:
        calories_per_60_min = float(calories_per_60_min)
    except (TypeError, ValueError):
        return error_response(
            "calories_per_60_min must be a number",
            400,
        )

    if calories_per_60_min <= 0:
        return error_response(
            "calories_per_60_min must be greater than 0",
            400,
        )

    if calories_per_60_min == int(calories_per_60_min):
        calories_per_60_min = int(calories_per_60_min)

    activity_request = create_activity_request({
        "name": name,
        "calories_per_60_min": calories_per_60_min,
    })

    activities = data_target_facade.get_activities()

    for activity in activities:
        if activity.name == activity_request.name:
            return error_response("activity already exists", 400)

    entry = create_activity_record(
        activity_request.name,
        activity_request.calories_per_60_min,
    )
    activities.append(entry)

    data_target_facade.save_activities(activities)

    response = create_activity_response(
        entry.name,
        entry.calories_per_60_min,
    )

    print("saved activity", entry)
    return jsonify(records_to_dict([response])[0]), 201


@app.route("/calories", methods=["GET"])
def calories():
    started = datetime.now()
    REQUESTS["count"] += 1
    REQUESTS["last_path"] = request.path

    try:
        return _calories()

    finally:
        REQUESTS["last_seconds"] = (
            datetime.now() - started
        ).total_seconds()
        print(
            "request",
            REQUESTS["count"],
            request.path,
            REQUESTS["last_seconds"],
        )


def _calories():
    print("got a calories request", request.args)

    period = request.args.get("period")
    period_window = business_rules.resolve_period_window(period)

    if period_window is None:
        return error_response(
            "period must be day, week or month",
            400,
        )

    logs = data_target_facade.get_logs()
    activities = data_target_facade.get_activities()

    total, matched = business_rules.sum_burned_calories(
        activities,
        logs,
        period_window.start,
        period_window.end,
        announce_unknown=True,
    )

    builder = CaloriesResponseBuilder(period_window.period)
    builder.set_window(period_window.start, period_window.end)
    builder.add_totals(total)
    builder.add_logs(matched)

    response = builder.get_result()
    return jsonify(response.to_dict())


@app.route("/user", methods=["POST"])
def save_user():
    started = datetime.now()
    REQUESTS["count"] += 1
    REQUESTS["last_path"] = request.path

    try:
        return _save_user()

    finally:
        REQUESTS["last_seconds"] = (
            datetime.now() - started
        ).total_seconds()
        print(
            "request",
            REQUESTS["count"],
            request.path,
            REQUESTS["last_seconds"],
        )


def _save_user():
    print("got a save user request", request.args)

    age = request.args.get("age")
    gender = request.args.get("gender")
    weight_kg = request.args.get("weight_kg")
    height_cm = request.args.get("height_cm")
    goal = request.args.get("goal")

    if (
        age is None
        or gender is None
        or weight_kg is None
        or height_cm is None
        or goal is None
    ):
        return error_response(
            "age, gender, weight_kg, height_cm and goal are required",
            400,
        )

    try:
        age = float(age)
        weight_kg = float(weight_kg)
        height_cm = float(height_cm)
    except (TypeError, ValueError):
        return error_response(
            "age, weight_kg and height_cm must be numbers",
            400,
        )

    if age <= 0 or weight_kg <= 0 or height_cm <= 0:
        return error_response(
            "age, weight_kg and height_cm must be greater than 0",
            400,
        )

    if age == int(age):
        age = int(age)
    if weight_kg == int(weight_kg):
        weight_kg = int(weight_kg)
    if height_cm == int(height_cm):
        height_cm = int(height_cm)

    gender = gender.strip().lower()

    try:
        gender = Gender(gender)
    except ValueError:
        return error_response("gender must be male or female", 400)

    goal = goal.strip().lower()

    if goal not in ("lose", "maintain", "gain"):
        return error_response(
            "goal must be lose, maintain or gain",
            400,
        )

    user_request = create_user_request({
        "age": age,
        "gender": gender.value,
        "weight_kg": weight_kg,
        "height_cm": height_cm,
        "goal": goal,
    })

    user_records = create_user_records(
        records_to_dict([user_request])[0]
    )

    data_target_facade.save_user(user_records[0])

    saved = records_to_dict(user_records)[0]
    print("saved user", saved)

    response = create_user_profile_response(
        user_request.age,
        user_request.gender,
        user_request.weight_kg,
        user_request.height_cm,
        user_request.goal,
    )

    return jsonify(records_to_dict([response])[0]), 200


@app.route("/targets", methods=["GET"])
def daily_targets():
    started = datetime.now()
    REQUESTS["count"] += 1
    REQUESTS["last_path"] = request.path

    try:
        print("got a targets request", request.args)

        period_window = business_rules.resolve_period_window(
            request.args.get("period")
        )

        if period_window is None:
            return error_response(
                "period must be day, week or month",
                400,
            )

        user = data_target_facade.get_user()

        if user is None:
            return error_response("user is not saved", 400)

        try:
            gender = Gender(user.gender)
        except (ValueError, TypeError):
            return error_response(
                "saved user gender is not supported",
                400,
            )

        logs = data_target_facade.get_logs()
        activities = data_target_facade.get_activities()

        total, _ = business_rules.sum_burned_calories(
            activities,
            logs,
            period_window.start,
            period_window.end,
            announce_unknown=True,
        )

        weekly_calories = business_rules.scale_weekly_calories(
            period_window.period,
            total,
        )

        level = business_rules.choose_lifestyle(
            weekly_calories,
            gender,
        )

        try:
            payload = data_target_facade.get_targets(
                user.age,
                user.gender,
                user.weight_kg,
                user.height_cm,
                level,
                user.goal,
            )
        except Exception:
            return error_response(
                "could not load daily targets",
                502,
            )

        activity = {
            ActivityLevel.NOT_ACTIVE: "sedentary",
            ActivityLevel.LITTLE_ACTIVITY: "lightly_active",
            ActivityLevel.MODERATE: "moderately_active",
            ActivityLevel.ACTIVE: "very_active",
            ActivityLevel.VERY_ACTIVE: "extra_active",
        }[level]

        response = create_targets_response(
            period_window.period,
            total,
            weekly_calories,
            level.value.replace("_", " "),
            activity,
            payload.get("daily_targets"),
            payload.get("bmr"),
            payload.get("tdee"),
        )

        return jsonify(records_to_dict([response])[0])

    finally:
        REQUESTS["last_seconds"] = (
            datetime.now() - started
        ).total_seconds()
        print(
            "request",
            REQUESTS["count"],
            request.path,
            REQUESTS["last_seconds"],
        )


if __name__ == "__main__":
    app.run(debug=True, port=5000)
