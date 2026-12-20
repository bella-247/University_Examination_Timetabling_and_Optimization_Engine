from pydantic import Field, field_validator

from scheduler.domain.enums import SchedulingStatus
from scheduler.domain.models import DomainModel, Identifier


class RoomAllocation(DomainModel):
    model_config = {
        "extra": "forbid",
        "validate_assignment": True,
        "frozen": True,
    }

    room_id: Identifier
    student_ids: tuple[Identifier, ...] = Field(min_length=1)

    @field_validator("student_ids")
    @classmethod
    def validate_unique_student_ids(
        cls,
        student_ids: tuple[str, ...],
    ) -> tuple[str, ...]:
        if len(student_ids) != len(set(student_ids)):
            raise ValueError("A room allocation cannot contain duplicate student IDs.")
        return student_ids

    @property
    def student_count(self) -> int:
        return len(self.student_ids)


class Timetable(DomainModel):
    model_config = {
        "extra": "forbid",
        "validate_assignment": True,
        "frozen": True,
    }

    status: SchedulingStatus = SchedulingStatus.SCHEDULED
    assignments: dict[Identifier, Identifier] = Field(default_factory=dict)
    allocations: dict[Identifier, tuple[RoomAllocation, ...]] = Field(default_factory=dict)

    def allocations_for(self, exam_id: str) -> tuple[RoomAllocation, ...]:
        return self.allocations.get(exam_id, ())

    def assigned_timeslot(self, exam_id: str) -> str | None:
        return self.assignments.get(exam_id)

    def is_complete(self, examination_ids: list[str] | tuple[str, ...]) -> bool:
        return all(exam_id in self.assignments for exam_id in examination_ids)
