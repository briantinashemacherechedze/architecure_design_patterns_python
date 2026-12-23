from datetime import timedelta


class DayPeriodStrategy:
    def window(self, now):
        return now - timedelta(days=1), now

    def weekly(self, total):
        return total * 7


class WeekPeriodStrategy:
    def window(self, now):
        return now - timedelta(days=7), now

    def weekly(self, total):
        return total


class MonthPeriodStrategy:
    def window(self, now):
        return now - timedelta(days=30), now

    def weekly(self, total):
        return int(round(total * 7 / 30))