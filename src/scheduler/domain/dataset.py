from pydantic import Field

from scheduler.domain.models import (
    Department,
    Section,
    Student,
    Examination,
    Room,
    TimePeriod,
    Timeslot,
    DomainModel,
)


class Dataset(DomainModel):
    """Represents the complete examination scheduling input dataset."""

    departments: list[Department] = Field(default_factory=list)
    sections: list[Section] = Field(default_factory=list)
    students: list[Student] = Field(default_factory=list)
    examinations: list[Examination] = Field(default_factory=list)
    rooms: list[Room] = Field(default_factory=list)
    time_periods: list[TimePeriod] = Field(default_factory=list)
    timeslots: list[Timeslot] = Field(default_factory=list)