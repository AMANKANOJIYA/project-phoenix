from dataclasses import dataclass
from datetime import datetime
from typing import Literal
from uuid import UUID

from sqlalchemy import Connection, text

Status = Literal["RECEIVED", "NEEDS_REVIEW", "LINKED", "HELD"]
Source = Literal["EMAIL", "EINVOICE"]


@dataclass(frozen=True)
class NewSubmission:
    submission_id: UUID
    entity_id: str
    source: Source
    object_key: str
    file_sha256: str
    message_id: str | None
    message_time: datetime | None


def record_submission(conn: Connection, submission: NewSubmission) -> UUID | None:
    return conn.execute(
        text(
            """
            INSERT INTO intake.submission (submission_id, entity_id, source,
            object_key,file_sha256,message_id,message_time, status)
            VALUES (:submission_id, :entity_id, :source,
            :object_key,:file_sha256,:message_id,:message_time, 'RECEIVED')
            ON CONFLICT (submission_id)
            DO NOTHING
            RETURNING submission_id
"""
        ),
        vars(submission),
    ).scalar_one_or_none()


def link_submission(
    conn: Connection, submission_id: UUID, invoice_id: UUID, outcome: Status
) -> None:
    result = conn.execute(
        text("""
            UPDATE intake.submission
            SET invoice_id = :invoice_id, status = :outcome
            WHERE submission_id = :submission_id
        """),
        {"submission_id": submission_id, "invoice_id": invoice_id, "outcome": outcome},
    )
    if result.rowcount != 1:
        raise LookupError(f"Submission {submission_id} not found")
