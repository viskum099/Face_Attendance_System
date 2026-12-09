import os
import sqlite3
from contextlib import contextmanager
from datetime import date, datetime
from pathlib import Path
from typing import Generator, TypedDict


PROJECT_ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = Path(os.environ.get("FACE_ATTENDANCE_DATA_DIR", PROJECT_ROOT / "data")).resolve()
DATABASE_PATH = DATA_DIR / "attendance.sqlite3"


class Member(TypedDict):
    id: int
    full_name: str
    created_at: str


class AttendanceRecord(TypedDict):
    full_name: str
    attendance_date: str
    marked_at: str


class LeaveRequest(TypedDict):
    id: int
    full_name: str
    start_date: str
    end_date: str
    reason: str
    status: str
    created_at: str


@contextmanager
def _connection(database_path: Path = DATABASE_PATH) -> Generator[sqlite3.Connection, None, None]:
    database_path.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(database_path)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    try:
        yield connection
        connection.commit()
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()


def initialize_database(database_path: Path = DATABASE_PATH) -> None:
    with _connection(database_path) as connection:
        connection.executescript(
            """
            CREATE TABLE IF NOT EXISTS members (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                full_name TEXT NOT NULL COLLATE NOCASE UNIQUE,
                created_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS attendance (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                member_id INTEGER NOT NULL REFERENCES members(id) ON DELETE CASCADE,
                attendance_date TEXT NOT NULL,
                marked_at TEXT NOT NULL,
                UNIQUE(member_id, attendance_date)
            );

            CREATE TABLE IF NOT EXISTS leave_requests (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                member_id INTEGER NOT NULL REFERENCES members(id) ON DELETE CASCADE,
                start_date TEXT NOT NULL,
                end_date TEXT NOT NULL,
                reason TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'Pending'
                    CHECK(status IN ('Pending', 'Approved', 'Rejected')),
                created_at TEXT NOT NULL,
                CHECK(start_date <= end_date)
            );
            """
        )


def create_member(full_name: str, database_path: Path = DATABASE_PATH) -> int:
    name = full_name.strip()
    if not name:
        raise ValueError("Enter a member name.")

    with _connection(database_path) as connection:
        cursor = connection.execute(
            "INSERT INTO members (full_name, created_at) VALUES (?, ?)",
            (name, datetime.now().isoformat(timespec="seconds")),
        )
        if cursor.lastrowid is None:
            raise RuntimeError("The member record was not created.")
        return cursor.lastrowid


def list_members(database_path: Path = DATABASE_PATH) -> list[Member]:
    with _connection(database_path) as connection:
        rows = connection.execute(
            "SELECT id, full_name, created_at FROM members ORDER BY full_name COLLATE NOCASE"
        ).fetchall()
    return [
        {
            "id": int(row["id"]),
            "full_name": str(row["full_name"]),
            "created_at": str(row["created_at"]),
        }
        for row in rows
    ]


def get_member(member_id: int, database_path: Path = DATABASE_PATH) -> Member | None:
    with _connection(database_path) as connection:
        row = connection.execute(
            "SELECT id, full_name, created_at FROM members WHERE id = ?",
            (member_id,),
        ).fetchone()
    if row is None:
        return None
    return {
        "id": int(row["id"]),
        "full_name": str(row["full_name"]),
        "created_at": str(row["created_at"]),
    }


def mark_attendance(
    member_id: int,
    marked_at: datetime | None = None,
    database_path: Path = DATABASE_PATH,
) -> bool:
    timestamp = marked_at or datetime.now()
    with _connection(database_path) as connection:
        cursor = connection.execute(
            """
            INSERT INTO attendance (member_id, attendance_date, marked_at)
            VALUES (?, ?, ?)
            ON CONFLICT(member_id, attendance_date) DO NOTHING
            """,
            (
                member_id,
                timestamp.date().isoformat(),
                timestamp.isoformat(timespec="seconds"),
            ),
        )
        return cursor.rowcount == 1


def list_attendance(
    start_date: date | None = None,
    end_date: date | None = None,
    database_path: Path = DATABASE_PATH,
) -> list[AttendanceRecord]:
    clauses: list[str] = []
    parameters: list[object] = []
    if start_date is not None:
        clauses.append("attendance.attendance_date >= ?")
        parameters.append(start_date.isoformat())
    if end_date is not None:
        clauses.append("attendance.attendance_date <= ?")
        parameters.append(end_date.isoformat())
    where_clause = f"WHERE {' AND '.join(clauses)}" if clauses else ""

    with _connection(database_path) as connection:
        rows = connection.execute(
            f"""
            SELECT members.full_name, attendance.attendance_date, attendance.marked_at
            FROM attendance
            JOIN members ON members.id = attendance.member_id
            {where_clause}
            ORDER BY attendance.marked_at DESC
            """,
            parameters,
        ).fetchall()
    return [
        {
            "full_name": str(row["full_name"]),
            "attendance_date": str(row["attendance_date"]),
            "marked_at": str(row["marked_at"]),
        }
        for row in rows
    ]


def add_leave_request(
    member_id: int,
    start_date: date,
    end_date: date,
    reason: str,
    database_path: Path = DATABASE_PATH,
) -> int:
    if end_date < start_date:
        raise ValueError("The leave end date cannot be before its start date.")
    if not reason.strip():
        raise ValueError("Enter a reason for the leave request.")

    with _connection(database_path) as connection:
        cursor = connection.execute(
            """
            INSERT INTO leave_requests
                (member_id, start_date, end_date, reason, created_at)
            VALUES (?, ?, ?, ?, ?)
            """,
            (
                member_id,
                start_date.isoformat(),
                end_date.isoformat(),
                reason.strip(),
                datetime.now().isoformat(timespec="seconds"),
            ),
        )
        if cursor.lastrowid is None:
            raise RuntimeError("The leave request was not created.")
        return cursor.lastrowid


def list_leave_requests(
    database_path: Path = DATABASE_PATH,
) -> list[LeaveRequest]:
    with _connection(database_path) as connection:
        rows = connection.execute(
            """
            SELECT leave_requests.id, members.full_name, leave_requests.start_date,
                   leave_requests.end_date, leave_requests.reason, leave_requests.status,
                   leave_requests.created_at
            FROM leave_requests
            JOIN members ON members.id = leave_requests.member_id
            ORDER BY leave_requests.created_at DESC
            """
        ).fetchall()
    return [
        {
            "id": int(row["id"]),
            "full_name": str(row["full_name"]),
            "start_date": str(row["start_date"]),
            "end_date": str(row["end_date"]),
            "reason": str(row["reason"]),
            "status": str(row["status"]),
            "created_at": str(row["created_at"]),
        }
        for row in rows
    ]


def set_leave_status(
    leave_id: int,
    status: str,
    database_path: Path = DATABASE_PATH,
) -> None:
    if status not in {"Pending", "Approved", "Rejected"}:
        raise ValueError("Unsupported leave status.")
    with _connection(database_path) as connection:
        cursor = connection.execute(
            "UPDATE leave_requests SET status = ? WHERE id = ?",
            (status, leave_id),
        )
        if cursor.rowcount != 1:
            raise ValueError("Leave request was not found.")


def delete_member(member_id: int, database_path: Path = DATABASE_PATH) -> bool:
    with _connection(database_path) as connection:
        cursor = connection.execute("DELETE FROM members WHERE id = ?", (member_id,))
        return cursor.rowcount == 1


def get_dashboard_counts(
    today: date,
    database_path: Path = DATABASE_PATH,
) -> dict[str, int]:
    with _connection(database_path) as connection:
        member_count = connection.execute("SELECT COUNT(*) FROM members").fetchone()[0]
        attendance_count = connection.execute(
            "SELECT COUNT(*) FROM attendance WHERE attendance_date = ?",
            (today.isoformat(),),
        ).fetchone()[0]
        active_leave_count = connection.execute(
            """
            SELECT COUNT(DISTINCT member_id)
            FROM leave_requests
            WHERE status = 'Approved' AND start_date <= ? AND end_date >= ?
            """,
            (today.isoformat(), today.isoformat()),
        ).fetchone()[0]
    return {
        "members": int(member_count),
        "present_today": int(attendance_count),
        "on_leave_today": int(active_leave_count),
    }
