
from models.data import CaloriesResponse


class CaloriesResponseBuilder:
    def __init__(self, period):
        self.period = period
        self.window_from = None
        self.window_to = None
        self.total_calories = 0
        self.logs = []

    def set_window(self, window_from, window_to):
        self.window_from = window_from.strftime("%Y-%m-%dT%H:%M:%S")
        self.window_to = window_to.strftime("%Y-%m-%dT%H:%M:%S")
        return self

    def add_totals(self, total_calories):
        self.total_calories = total_calories
        return self

    def add_logs(self, logs):
        self.logs.extend(logs)
        return self

    def get_result(self):
        return CaloriesResponse(
            period=self.period,
            window_from=self.window_from,
            window_to=self.window_to,
            total_calories=self.total_calories,
            count=len(self.logs),
            logs=self.logs,
        )
