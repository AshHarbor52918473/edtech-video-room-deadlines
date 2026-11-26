from __future__ import annotations

import json
import os
from dataclasses import asdict, dataclass
from datetime import datetime
from typing import Any

from .infrai_client import InfraiClient


@dataclass(frozen=True)
class CourseSessionRequest:
    course_id: str
    room_name: str
    learner_id: str
    learner_name: str
    deadline: datetime
    artefact_key: str


@dataclass(frozen=True)
class SubmissionReport:
    learner_id: str
    status: str
    submitted_at: datetime
    deadline: datetime


def report_submission(request: CourseSessionRequest, submitted_at: datetime) -> SubmissionReport:
    status = "on_time" if submitted_at <= request.deadline else "late"
    return SubmissionReport(request.learner_id, status, submitted_at, request.deadline)


def start_session(request: CourseSessionRequest, client: InfraiClient, bucket: str) -> dict[str, Any]:
    client.create_bucket(bucket)
    room = client.create_room({
        "name": request.room_name,
        "max_participants": 30,
        "empty_timeout_s": 900,
        "region": "auto",
    })
    client.issue_rtc_token({
        "room": request.room_name,
        "identity": request.learner_id,
        "display_name": request.learner_name,
        "ttl_s": 3600,
        "can_publish": True,
        "can_subscribe": True,
    })
    artefact = client.presign_object(bucket, request.artefact_key, {
        "op": "put",
        "expires_seconds": 900,
        "content_type": "application/json",
        "max_bytes": 1_000_000,
        "response_disposition": "inline",
        "idempotency_key": f"{request.course_id}:{request.artefact_key}",
    })
    return {"room": room.get("data"), "artefact": artefact.get("data"), "request": asdict(request)}


def main() -> None:
    now = datetime.now().astimezone()
    request = CourseSessionRequest("biology-101", "biology-101-week-1", "learner-7", "Mina", now, "week-1.json")
    client = InfraiClient()
    try:
        result = start_session(request, client, os.environ["INFRAI_BUCKET"])
        print(json.dumps(result, default=str, indent=2))
    finally:
        client.delete_room(request.room_name)
        client.delete_bucket(os.environ["INFRAI_BUCKET"])


if __name__ == "__main__":
    main()
