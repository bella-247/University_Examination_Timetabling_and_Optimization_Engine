from dataclasses import dataclass, field
from datetime import datetime, timedelta
from types import MappingProxyType
from typing import Mapping

from scheduler.domain.dataset import Dataset
from scheduler.domain.models import DateTimeInterval


@dataclass(frozen=True)
class TimeIndex:
    timeslot_intervals: Mapping[str, DateTimeInterval]
    ordered_timeslot_ids: tuple[str, ...]
    period_starts: Mapping[str, datetime]
    period_ends: Mapping[str, datetime]
    _examination_interval_cache: dict[
        tuple[str, int], DateTimeInterval
    ] = field(default_factory=dict, compare=False, repr=False)

    def __post_init__(self) -> None:
        object.__setattr__(
            self,
            "timeslot_intervals",
            MappingProxyType(dict(self.timeslot_intervals)),
        )
        object.__setattr__(
            self,
            "period_starts",
            MappingProxyType(dict(self.period_starts)),
        )
        object.__setattr__(
            self,
            "period_ends",
            MappingProxyType(dict(self.period_ends)),
        )

    def interval_for_timeslot(self, timeslot_id: str) -> DateTimeInterval | None:
        return self.timeslot_intervals.get(timeslot_id)

    def examination_interval(
        self,
        timeslot_id: str,
        duration_minutes: int,
    ) -> DateTimeInterval | None:
        key = (timeslot_id, duration_minutes)
        cached = self._examination_interval_cache.get(key)
        if cached is not None:
            return cached
        interval = self.timeslot_intervals.get(timeslot_id)
        if interval is None:
            return None
        result = DateTimeInterval(
            start_at=interval.start_at,
            end_at=interval.start_at + timedelta(minutes=duration_minutes),
        )
        self._examination_interval_cache[key] = result
        return result

    def sorted_timeslot_ids(self) -> tuple[str, ...]:
        return self.ordered_timeslot_ids

    def period_duration_minutes(self, timeslot_id: str) -> int | None:
        interval = self.timeslot_intervals.get(timeslot_id)
        if interval is None:
            return None
        return int((interval.end_at - interval.start_at).total_seconds() // 60)


def build_time_index(dataset: Dataset) -> TimeIndex:
    periods = {period.id: period for period in dataset.time_periods}
    timeslot_intervals: dict[str, DateTimeInterval] = {}
    period_starts: dict[str, datetime] = {}
    period_ends: dict[str, datetime] = {}

    for timeslot in dataset.timeslots:
        period = periods.get(timeslot.period_id)
        if period is None:
            raise ValueError(
                f"Timeslot '{timeslot.id}' references unknown period '{timeslot.period_id}'."
            )
        start_at = datetime.combine(timeslot.date, period.start_time)
        end_at = datetime.combine(timeslot.date, period.end_time)
        timeslot_intervals[timeslot.id] = DateTimeInterval(
            start_at=start_at,
            end_at=end_at,
        )
        period_starts[timeslot.id] = start_at
        period_ends[timeslot.id] = end_at

    ordered = tuple(
        sorted(
            timeslot_intervals,
            key=lambda timeslot_id: (
                timeslot_intervals[timeslot_id].start_at,
                timeslot_intervals[timeslot_id].end_at,
                timeslot_id,
            ),
        )
    )

    return TimeIndex(
        timeslot_intervals=timeslot_intervals,
        ordered_timeslot_ids=ordered,
        period_starts=period_starts,
        period_ends=period_ends,
    )
