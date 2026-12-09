import tempfile
import unittest
from datetime import date, datetime
from pathlib import Path

from face_attendance.database import (
    add_leave_request,
    create_member,
    delete_member,
    get_dashboard_counts,
    initialize_database,
    list_attendance,
    list_leave_requests,
    mark_attendance,
    set_leave_status,
)


class AttendanceDatabaseTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.database_path = Path(self.temp_dir.name) / "test.sqlite3"
        initialize_database(self.database_path)
        self.member_id = create_member("Test Member", self.database_path)

    def tearDown(self) -> None:
        self.temp_dir.cleanup()

    def test_attendance_is_marked_once_per_day_and_records_time(self) -> None:
        marked_at = datetime(2026, 12, 9, 8, 15, 30)

        self.assertTrue(mark_attendance(self.member_id, marked_at, self.database_path))
        self.assertFalse(mark_attendance(self.member_id, marked_at, self.database_path))
        self.assertEqual(
            list_attendance(date(2026, 12, 9), date(2026, 12, 9), self.database_path),
            [
                {
                    "full_name": "Test Member",
                    "attendance_date": "2026-12-09",
                    "marked_at": "2026-12-09T08:15:30",
                }
            ],
        )

    def test_leave_requests_can_be_approved_and_counted(self) -> None:
        leave_id = add_leave_request(
            self.member_id,
            date(2026, 12, 9),
            date(2026, 12, 10),
            "Personal leave",
            self.database_path,
        )

        self.assertEqual(list_leave_requests(self.database_path)[0]["status"], "Pending")
        set_leave_status(leave_id, "Approved", self.database_path)
        self.assertEqual(
            get_dashboard_counts(date(2026, 12, 9), self.database_path)["on_leave_today"],
            1,
        )

    def test_member_removal_cascades_through_attendance_and_leave(self) -> None:
        mark_attendance(
            self.member_id,
            datetime(2026, 12, 9, 9, 0),
            self.database_path,
        )
        add_leave_request(
            self.member_id,
            date(2026, 12, 10),
            date(2026, 12, 10),
            "Personal leave",
            self.database_path,
        )

        self.assertTrue(delete_member(self.member_id, self.database_path))
        self.assertEqual(list_attendance(database_path=self.database_path), [])
        self.assertEqual(list_leave_requests(self.database_path), [])

    def test_invalid_leave_dates_and_status_are_rejected(self) -> None:
        with self.assertRaises(ValueError):
            add_leave_request(
                self.member_id,
                date(2026, 12, 11),
                date(2026, 12, 10),
                "Invalid range",
                self.database_path,
            )

        with self.assertRaises(ValueError):
            set_leave_status(1, "Unknown", self.database_path)


if __name__ == "__main__":
    unittest.main()
