
import json
import urllib.parse
import urllib.request

from factories.records import create_macros_query, records_to_dict
from models.enums import ActivityLevel


ACTIVITY_FOR_API = {
    ActivityLevel.NOT_ACTIVE: "sedentary",
    ActivityLevel.LITTLE_ACTIVITY: "lightly_active",
    ActivityLevel.MODERATE: "moderately_active",
    ActivityLevel.ACTIVE: "very_active",
    ActivityLevel.VERY_ACTIVE: "extra_active",
}


class MacrosAdapterError(Exception):
    pass


class MacrosAdapter:
    _instance = None

    @classmethod
    def get_instance(cls):
        if cls._instance is None:
            cls._instance = cls()
        return cls._instance

    def get_api_activity(self, level):
        if isinstance(level, str):
            level = ActivityLevel(level)

        return ACTIVITY_FOR_API[level]

    def get_targets(
        self,
        age,
        gender,
        weight_kg,
        height_cm,
        level,
        goal,
    ):
        try:
            api_activity = self.get_api_activity(level)

            query_record = create_macros_query(
                age,
                gender,
                weight_kg,
                height_cm,
                api_activity,
                goal,
            )

            query = urllib.parse.urlencode(
                records_to_dict([query_record])[0]
            )

            url = (
                "https://calorieapiadmin.com/api/v1/public/calc/macros?"
                + query
            )

            outgoing = urllib.request.Request(
                url,
                headers={"User-Agent": "calorie-lab/1.0"},
            )

            with urllib.request.urlopen(outgoing, timeout=10) as response:
                return json.loads(response.read().decode("utf-8"))

        except Exception as error:
            raise MacrosAdapterError(
                "could not load daily targets"
            ) from error
