import json
from datetime import datetime, timedelta

from flask import Flask, jsonify, request

from builders.calories_response import CaloriesResponseBuilder
from facades.targets_facade import TargetsFacade, TargetsFacadeError
from factories.records import (
    burned_calories,
    create_activity_logged,
    create_activity_record,
    create_activity_records,
    create_activity_request,
    create_activity_response,
    create_calories_log,
    create_error,
    create_log_records,
    create_log_request,
    create_log_response,
    create_log_row,
    create_notice_records,
    create_period_request,
    create_request_stats_response,
    create_user_profile_response,
    create_user_records,
    create_user_request,
    create_weekly_goal_reached,
    records_to_dict,
)
from models.const import WEEKLY_GOAL
from models.enums import Gender, Period

app = Flask(__name__)
targets_facade = TargetsFacade()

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

    log_request = create_log_request(
        {
            "type": activity_type,
            "minutes": minutes,
        }
    )

    with open("data/activities.json", "r") as file:
        activities = create_activity_records(json.load(file))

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

    try:
        with open("data/logs.json", "r") as file:
            logs = create_log_records(json.load(file))
    except Exception as err:
        print("could not read logs", err)
        logs = []

    logged_at = datetime.now().strftime("%Y-%m-%dT%H:%M:%S")

    entry = create_log_row(
        log_request.type,
        log_request.minutes,
        logged_at,
    )
    logs.append(entry)

    with open("data/logs.json", "w") as file:
        json.dump(records_to_dict(logs), file, indent=2)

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

    try:
        with open("data/notices.json", "r") as file:
            notices = create_notice_records(json.load(file))
    except Exception as err:
        print("could not read notices", err)
        notices = []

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

    with open("data/notices.json", "w") as file:
        json.dump(records_to_dict(notices), file, indent=2)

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
        REQUESTS["last_seconds"] = (datetime.now() - started).total_seconds()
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

        try:
            with open("data/logs.json", "r") as file:
                logs = json.load(file)
        except Exception as err:
            print("could not read logs", err)
            logs = []

        if len(logs) == 0:
            return error_response("nothing to undo", 400)

        removed = logs.pop()

        with open("data/logs.json", "w") as file:
            json.dump(logs, file, indent=2)

        print("undid", removed)
        return jsonify(removed), 200

    finally:
        REQUESTS["last_seconds"] = (datetime.now() - started).total_seconds()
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

        try:
            with open("data/notices.json", "r") as file:
                notices = create_notice_records(json.load(file))
        except Exception as err:
            print("could not read notices", err)
            notices = []

        return jsonify(records_to_dict(notices))

    finally:
        REQUESTS["last_seconds"] = (datetime.now() - started).total_seconds()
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
        REQUESTS["last_seconds"] = (datetime.now() - started).total_seconds()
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

        with open("data/activities.json", "r") as file:
            activities = create_activity_records(json.load(file))

        return jsonify(records_to_dict(activities))

    finally:
        REQUESTS["last_seconds"] = (datetime.now() - started).total_seconds()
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
        REQUESTS["last_seconds"] = (datetime.now() - started).total_seconds()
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

    activity_request = create_activity_request(
        {
            "name": name,
            "calories_per_60_min": calories_per_60_min,
        }
    )

    with open("data/activities.json", "r") as file:
        activities = create_activity_records(json.load(file))

    for activity in activities:
        if activity.name == activity_request.name:
            return error_response("activity already exists", 400)

    entry = create_activity_record(
        activity_request.name,
        activity_request.calories_per_60_min,
    )
    activities.append(entry)

    with open("data/activities.json", "w") as file:
        json.dump(records_to_dict(activities), file, indent=2)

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
        REQUESTS["last_seconds"] = (datetime.now() - started).total_seconds()
        print(
            "request",
            REQUESTS["count"],
            request.path,
            REQUESTS["last_seconds"],
        )


def _calories():
    print("got a calories request", request.args)

    period = request.args.get("period")

    try:
        period_request = create_period_request(period)
        selected_period = Period(period_request.period)
    except (ValueError, TypeError):
        return error_response(
            "period must be day, week or month",
            400,
        )

    now = datetime.now()

    if selected_period == Period.DAY:
        start = now - timedelta(days=1)
    elif selected_period == Period.WEEK:
        start = now - timedelta(days=7)
    else:
        start = now - timedelta(days=30)

    try:
        with open("data/logs.json", "r") as file:
            logs = create_log_records(json.load(file))
    except Exception as err:
        print("could not read logs", err)
        logs = []

    with open("data/activities.json", "r") as file:
        activities = create_activity_records(json.load(file))

    matched = []
    total = 0

    for item in logs:
        when = datetime.strptime(
            item.logged_at,
            "%Y-%m-%dT%H:%M:%S",
        )

        if when < start or when > now:
            continue

        per_hour = None

        for activity in activities:
            if activity.name == item.type:
                per_hour = activity.calories_per_60_min
                break

        if per_hour is None:
            print("skipping unknown activity", item.type)
            continue

        burned = burned_calories(per_hour, float(item.minutes))
        total += burned

        matched.append(
            create_calories_log(
                item.type,
                item.minutes,
                item.logged_at,
                burned,
            )
        )

    builder = CaloriesResponseBuilder(period_request.period)
    builder.set_window(start, now)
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
        REQUESTS["last_seconds"] = (datetime.now() - started).total_seconds()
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

    user_request = create_user_request(
        {
            "age": age,
            "gender": gender.value,
            "weight_kg": weight_kg,
            "height_cm": height_cm,
            "goal": goal,
        }
    )

    user_records = create_user_records(records_to_dict([user_request])[0])

    saved = records_to_dict(user_records)[0]

    with open("data/user.json", "w") as file:
        json.dump(saved, file, indent=2)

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

        response = targets_facade.get_daily_targets(request.args.get("period"))

        return jsonify(records_to_dict([response])[0])

    except TargetsFacadeError as error:
        return error_response(str(error), error.status_code)

    finally:
        REQUESTS["last_seconds"] = (datetime.now() - started).total_seconds()
        print(
            "request",
            REQUESTS["count"],
            request.path,
            REQUESTS["last_seconds"],
        )


if __name__ == "__main__":
    app.run(debug=True, port=5000)
