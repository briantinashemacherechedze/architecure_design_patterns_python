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


class MacrosAdapter:
    def get_api_activity(self, lifestyle):
        if isinstance(lifestyle, str):
            lifestyle = lifestyle.strip().lower().replace(" ", "_")
            lifestyle = ActivityLevel(lifestyle)

        return ACTIVITY_FOR_API[lifestyle]

    def get_daily_targets(self, profile, lifestyle):
        api_activity = self.get_api_activity(lifestyle)

        macros_query = create_macros_query(
            profile.age,
            profile.gender,
            profile.weight_kg,
            profile.height_cm,
            api_activity,
            profile.goal,
        )

        query = urllib.parse.urlencode(records_to_dict([macros_query])[0])

        url = "https://calorieapiadmin.com/api/v1/public/calc/macros?" + query

        request = urllib.request.Request(
            url,
            headers={"User-Agent": "calorie-lab/1.0"},
        )

        try:
            with urllib.request.urlopen(request, timeout=10) as response:
                return json.loads(response.read().decode("utf-8"))
        except Exception as error:
            raise RuntimeError("could not load daily targets") from error
