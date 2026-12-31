from __future__ import annotations

import csv
import io
from dataclasses import dataclass
from datetime import date, time

from pydantic import ValidationError

from scheduler.data.validator import validate_dataset
from scheduler.domain.dataset import Dataset
from scheduler.domain.models import (
    Department,
    Examination,
    Room,
    Section,
    Student,
    TimePeriod,
    Timeslot,
)


CSV_FIELDS: dict[str, tuple[str, ...]] = {
    "Departments": ("id", "name"),
    "Sections": ("id", "name", "department_id", "academic_year"),
    "Students": ("id", "name", "section_id", "exam_ids"),
    "Examinations": (
        "id",
        "name",
        "department_id",
        "academic_year",
        "duration_minutes",
        "eligible_timeslot_scope",
        "eligible_timeslot_ids",
    ),
    "Rooms": ("id", "name", "physical_capacity"),
    "Time periods": ("id", "name", "start_time", "end_time"),
    "Timeslots": ("id", "date", "period_id"),
}


@dataclass(frozen=True)
class CsvImportResult:
    dataset: Dataset | None
    imported_rows: int
    errors: tuple[str, ...] = ()

    @property
    def ok(self) -> bool:
        return self.dataset is not None and not self.errors


def build_csv_template(resource: str) -> bytes:
    fields = CSV_FIELDS[resource]
    output = io.StringIO(newline="")
    writer = csv.writer(output)
    writer.writerow(fields)
    return output.getvalue().encode("utf-8")


def _parse_id_list(value: str) -> list[str]:
    return [part.strip() for part in value.split(";") if part.strip()]


def _parse_record(resource: str, row: dict[str, str]):
    if resource == "Departments":
        return Department(id=row["id"], name=row["name"])
    if resource == "Sections":
        return Section(
            id=row["id"],
            name=row["name"],
            department_id=row["department_id"],
            academic_year=int(row["academic_year"]),
        )
    if resource == "Students":
        return Student(
            id=row["id"],
            name=row["name"],
            section_id=row["section_id"],
            exam_ids=_parse_id_list(row["exam_ids"]),
        )
    if resource == "Examinations":
        scope = row["eligible_timeslot_scope"].strip().lower() or "any"
        ids = _parse_id_list(row["eligible_timeslot_ids"])
        if scope not in {"any", "selected", "none"}:
            raise ValueError(
                "eligible_timeslot_scope must be any, selected, or none."
            )
        if scope == "any":
            eligible_ids = None
        elif scope == "none":
            eligible_ids = []
        else:
            if not ids:
                raise ValueError(
                    "Selected timeslot scope needs one or more eligible_timeslot_ids."
                )
            eligible_ids = ids
        return Examination(
            id=row["id"],
            name=row["name"],
            department_id=row["department_id"],
            academic_year=int(row["academic_year"]),
            duration_minutes=int(row["duration_minutes"]),
            eligible_timeslot_ids=eligible_ids,
        )
    if resource == "Rooms":
        return Room(
            id=row["id"],
            name=row["name"],
            physical_capacity=int(row["physical_capacity"]),
        )
    if resource == "Time periods":
        return TimePeriod(
            id=row["id"],
            name=row["name"],
            start_time=time.fromisoformat(row["start_time"]),
            end_time=time.fromisoformat(row["end_time"]),
        )
    if resource == "Timeslots":
        return Timeslot(
            id=row["id"],
            date=date.fromisoformat(row["date"]),
            period_id=row["period_id"],
        )
    raise ValueError(f"Unsupported resource: {resource}.")


def import_csv_records(
    dataset: Dataset,
    resource: str,
    content: bytes,
) -> CsvImportResult:
    fields = CSV_FIELDS.get(resource)
    if fields is None:
        return CsvImportResult(None, 0, (f"Unsupported resource: {resource}.",))
    try:
        text = content.decode("utf-8-sig")
    except UnicodeDecodeError:
        return CsvImportResult(None, 0, ("CSV file must use UTF-8 encoding.",))

    reader = csv.DictReader(io.StringIO(text))
    headers = tuple((header or "").strip() for header in (reader.fieldnames or ()))
    missing = [field for field in fields if field not in headers]
    extra = [header for header in headers if header and header not in fields]
    if missing or extra:
        messages = []
        if missing:
            messages.append("Missing columns: " + ", ".join(missing) + ".")
        if extra:
            messages.append("Unexpected columns: " + ", ".join(extra) + ".")
        return CsvImportResult(None, 0, tuple(messages))

    parsed_records = []
    errors: list[str] = []
    existing_ids = {
        item.id for item in getattr(
            dataset,
            {
                "Departments": "departments",
                "Sections": "sections",
                "Students": "students",
                "Examinations": "examinations",
                "Rooms": "rooms",
                "Time periods": "time_periods",
                "Timeslots": "timeslots",
            }[resource],
        )
    }
    imported_ids: set[str] = set()
    departments = {item.id for item in dataset.departments}
    sections = {item.id for item in dataset.sections}
    examinations = {item.id for item in dataset.examinations}
    timeslots = {item.id for item in dataset.timeslots}
    periods = {item.id for item in dataset.time_periods}
    for row_number, raw_row in enumerate(reader, start=2):
        row = {
            (key or "").strip(): (value or "").strip()
            for key, value in raw_row.items()
        }
        if not any(row.values()):
            continue
        try:
            record = _parse_record(resource, row)
            if record.id in existing_ids or record.id in imported_ids:
                raise ValueError(
                    f"ID '{record.id}' already exists. Bulk import only adds new records."
                )
            if resource == "Sections" and record.department_id not in departments:
                raise ValueError(
                    f"Department '{record.department_id}' does not exist in the active dataset."
                )
            if resource == "Students":
                if record.section_id not in sections:
                    raise ValueError(
                        f"Section '{record.section_id}' does not exist in the active dataset."
                    )
                missing_exams = sorted(set(record.exam_ids) - examinations)
                if missing_exams:
                    raise ValueError(
                        "Unknown examination ID(s): " + ", ".join(missing_exams) + "."
                    )
            if resource == "Examinations":
                if record.department_id not in departments:
                    raise ValueError(
                        f"Department '{record.department_id}' does not exist in the active dataset."
                    )
                missing_slots = sorted(
                    set(record.eligible_timeslot_ids or []) - timeslots
                )
                if missing_slots:
                    raise ValueError(
                        "Unknown timeslot ID(s): " + ", ".join(missing_slots) + "."
                    )
            if resource == "Timeslots" and record.period_id not in periods:
                raise ValueError(
                    f"Time period '{record.period_id}' does not exist in the active dataset."
                )
            imported_ids.add(record.id)
            parsed_records.append(record)
        except (KeyError, ValueError, ValidationError) as error:
            errors.append(f"Row {row_number}: {error}")

    if not parsed_records and not errors:
        errors.append("CSV has no data rows to import.")
    if errors:
        return CsvImportResult(None, len(parsed_records), tuple(errors))

    collection_fields = {
        "Departments": "departments",
        "Sections": "sections",
        "Students": "students",
        "Examinations": "examinations",
        "Rooms": "rooms",
        "Time periods": "time_periods",
        "Timeslots": "timeslots",
    }
    collection_field = collection_fields[resource]
    current_records = getattr(dataset, collection_field)
    candidate = dataset.model_copy(
        update={collection_field: [*current_records, *parsed_records]}
    )
    try:
        validate_dataset(candidate)
    except ValueError as error:
        return CsvImportResult(None, len(parsed_records), (str(error),))
    return CsvImportResult(candidate, len(parsed_records))
