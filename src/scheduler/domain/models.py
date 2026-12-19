from datetime import date, time
from typing import Annotated

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    StringConstraints,
    field_validator,
    model_validator
)

# Shared Types

Identifier = Annotated[
    str,
    StringConstraints(strip_whitespace=True, min_length=1)
]

NonEmptyName = Annotated[
    str,
    StringConstraints(strip_whitespace=True, min_length=1)
]


# Base Model

class DomainModel(BaseModel):
    """Base configuration shared by domain entities"""

    model_config = ConfigDict(
        extra="forbid",
        validate_assignment=True
    )


# --- Core Domain Entities ---

class Student(DomainModel):
    """ Represents a student and their examination enrollment"""

    id : Identifier
    name : NonEmptyName
    exam_ids : list[Identifier] = Field(default_factory=list)

    @field_validator("exam_ids")
    @classmethod
    def validate_unique_exam_ids(cls, exam_ids : list[str]) -> list[str]:
        """
        Ensure that a student cannot be enrolled in the same
        examination more than once.

        Time Complexity: O(n) average
        Space Complexity: O(n) auxiliary
        """
        if len(exam_ids) != len(set(exam_ids)):
            raise ValueError("A student cannot have duplicate exam IDs.")

        return exam_ids


class Exam(DomainModel):
    """Represents an examination that must be scheduled"""

    id : Identifier
    name : NonEmptyName

    duration_minutes : int = Field(gt=0)

    # None : every timeslot is eligible
    # [] : no timeslot is eligible
    # [TS001, TS002]: Only the specified timeslots are eligible.
    eligible_slot_ids : list[Identifier] | None = None
    
    @field_validator("eligible_slot_ids")
    @classmethod
    def validate_unique_slot_ids(cls, slot_ids : list[str] | None) -> list[str] | None:
        """
        Ensure that an examination has no duplicate eligible
        timeslot IDs.

        Time Complexity: O(n) average
        Space Complexity: O(n) auxiliary
        """
        if slot_ids is not None and len(slot_ids) != len(set(slot_ids)):
            raise ValueError("Eligible timeslot IDs must be unique")

        return slot_ids



class Room(DomainModel):
    """Represents a physical room available for examination """ 

    id : Identifier 
    name : NonEmptyName
    capacity : int = Field(gt=0)

    # None: available in every timeslot 
    # [] : unavailable in every timeslot 
    # [TS001, TS002]: Available only in specified timeslots.
    available_slot_ids : list[Identifier] | None = None

    @field_validator("available_slot_ids")
    @classmethod
    def validate_unique_slot_ids(cls, slot_ids : list[str] | None) -> list[str] | None:
        """
        Ensure that a room has no duplicate available 
        timeslot IDs.

        Time Complexity: O(n) average
        Space Complexity: O(n) auxiliary
        """
        if slot_ids is not None and len(slot_ids) != len(set(slot_ids)):
            raise ValueError("Available timeslot IDs must be unique")

        return slot_ids


class Timeslot(DomainModel):
    """Represents fixed examination scheduling window."""

    id : Identifier
    date : date
    start_time : time
    end_time : time
    
    @model_validator(mode="after")
    def validate_time_window(self) -> "Timeslot":
        """
        Ensure that a timeslot ends after it starts.

        Time Complexity: O(1)
        Space Complexity: O(1)
        """
        if self.end_time <= self.start_time:
            raise ValueError("Timeslot end time must be later than start time")

        return self
