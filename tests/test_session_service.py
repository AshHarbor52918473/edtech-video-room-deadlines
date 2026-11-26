from datetime import datetime, timezone

from src.session_service import CourseSessionRequest, report_submission


def test_submission_after_deadline_is_reported_late() -> None:
    deadline = datetime(2026, 10, 28, 9, 0, tzinfo=timezone.utc)
    request = CourseSessionRequest("course", "room", "learner", "Learner", deadline, "report.json")
    result = report_submission(request, datetime(2026, 10, 28, 9, 1, tzinfo=timezone.utc))
    assert result.status == "late"
