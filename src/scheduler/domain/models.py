from datetime import date, datetime, time
from typing import Annotated

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    StringConstraints,
    field_validator,
    model_validator,
)


# Shared Types

Identifier = Annotated[
    str,
    StringConstraints(strip_whitespace=True, min_length=1),
]

NonEmptyName = Annotated[
    str,
    StringConstraints(strip_whitespace=True, min_length=1),
]


# Base Model

class DomainModel(BaseModel):
    """Base configuration shared by domain entities."""

    model_config = ConfigDict(
        extra="forbid",
        validate_assignment=True,
    )


# Core Domain Entities

class Department(DomainModel):
    """Represents an academic department."""

    id: Identifier
    name: NonEmptyName


class Section(DomainModel):
    """Represents a student section within an academic cohort."""

    id: Identifier
    name: NonEmptyName
    department_id: Identifier
    academic_year: int = Field(gt=0)


class Student(DomainModel):
    """Represents a student and their examination enrollment."""

    id: Identifier
    name: NonEmptyName
    section_id: Identifier
    exam_ids: list[Identifier] = Field(default_factory=list)

    @field_validator("exam_ids")
    @classmethod
    def validate_unique_exam_ids(
        cls,
        exam_ids: list[str],
    ) -> list[str]:
        """
        Ensure that a student cannot be enrolled in the same
        examination more than once.

        Time Complexity: O(n) average
        Space Complexity: O(n) auxiliary
        """
        if len(exam_ids) != len(set(exam_ids)):
            raise ValueError("A student cannot have duplicate exam IDs.")

        return exam_ids


class Examination(DomainModel):
    """Represents a logical examination that must be scheduled."""

    id: Identifier
    name: NonEmptyName

    department_id: Identifier
    academic_year: int = Field(gt=0)

    duration_minutes: int = Field(gt=0)

    # None: every timeslot is potentially eligible.
    # []: no timeslot is eligible.
    # [TS001, TS002]: only the specified timeslots are eligible.
    eligible_timeslot_ids: list[Identifier] | None = None

    @field_validator("eligible_timeslot_ids")
    @classmethod
    def validate_unique_timeslot_ids(
        cls,
        timeslot_ids: list[str] | None,
    ) -> list[str] | None:
        """
        Ensure that an examination has no duplicate eligible
        timeslot IDs.

        Time Complexity: O(n) average
        Space Complexity: O(n) auxiliary
        """
        if (
            timeslot_ids is not None
            and len(timeslot_ids) != len(set(timeslot_ids))
        ):
            raise ValueError("Eligible timeslot IDs must be unique.")

        return timeslot_ids


class TimePeriod(DomainModel):
    """Represents a reusable time-of-day examination window."""

    model_config = ConfigDict(
        extra="forbid",
        frozen=True,
    )

    id: Identifier
    name: NonEmptyName
    start_time: time
    end_time: time

    @model_validator(mode="after")
    def validate_time_window(self) -> "TimePeriod":
        """
        Ensure that a time period ends after it starts and uses
        timezone-naive local times.

        Time Complexity: O(1)
        Space Complexity: O(1)
        """
        if (
            self.start_time.tzinfo is not None
            or self.end_time.tzinfo is not None
        ):
            raise ValueError("TimePeriod must use timezone-naive local times.")

        if self.end_time <= self.start_time:
            raise ValueError("TimePeriod end time must be later than start time.")

        return self


class Timeslot(DomainModel):
    """Represents a dated occurrence of a reusable TimePeriod."""

    id: Identifier
    date: date
    period_id: Identifier


class DateTimeInterval(DomainModel):
    """Represents a time interval during which a room is available."""

    start_at: datetime
    end_at: datetime

    @model_validator(mode="after")
    def validate_interval(self) -> "DateTimeInterval":
        """
        Ensure that the interval is valid and both datetimes
        have consistent timezone awareness.

        Time Complexity: O(1)
        Space Complexity: O(1)
        """
        start_is_aware = self.start_at.utcoffset() is not None
        end_is_aware = self.end_at.utcoffset() is not None

        if start_is_aware != end_is_aware:
            raise ValueError(
                "Interval start and end must have consistent timezone awareness."
            )

        if self.end_at <= self.start_at:
            raise ValueError("Interval end must be later than its start.")

        return self


class Room(DomainModel):
    """Represents a physical room available for examinations."""

    id: Identifier
    name: NonEmptyName
    physical_capacity: int = Field(gt=0)

    # None: no availability restrictions.
    # []: unavailable throughout the scheduling horizon.
    # [intervals]: available only during the specified intervals.
    available_intervals: list[DateTimeInterval] | None = None

    @field_validator("available_intervals")
    @classmethod
    def validate_unique_availability_intervals(
        cls,
        intervals: list[DateTimeInterval] | None,
    ) -> list[DateTimeInterval] | None:
        if intervals is None:
            return None
        keys = [(interval.start_at, interval.end_at) for interval in intervals]
        if len(keys) != len(set(keys)):
            raise ValueError("Room availability intervals must be unique.")
        return intervals