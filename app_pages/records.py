from datetime import date, timedelta

import streamlit as st

from face_attendance.database import (
    add_leave_request,
    list_attendance,
    list_leave_requests,
    list_members,
    set_leave_status,
)


st.title("Records and leaves", icon=":material/event_note:")
record_type = st.segmented_control(
    "Record type",
    ["Attendance", "Leave requests"],
    default="Attendance",
    key="record_type",
)

if record_type == "Attendance":
    selected_date_range = st.date_input(
        "Attendance date range",
        value=(date.today() - timedelta(days=30), date.today()),
        key="attendance_date_range",
    )
    if selected_date_range is None:
        start_date = end_date = None
    elif isinstance(selected_date_range, date):
        start_date = end_date = selected_date_range
    elif len(selected_date_range) != 2:
        start_date = end_date = None
    else:
        start_date, end_date = selected_date_range
    if start_date is None or end_date is None:
        st.info("Select both dates to view attendance records.")
    else:
        records = list_attendance(start_date, end_date)
        if records:
            st.dataframe(
                records,
                hide_index=True,
                alt="Attendance records and check-in times",
            )
        else:
            st.info("No attendance records were found for this date range.")

elif record_type == "Leave requests":
    members = list_members()
    if members:
        members_by_id = {member["id"]: member for member in members}
        with st.form("leave_request_form"):
            member_id = st.selectbox(
                "Member",
                options=list(members_by_id),
                format_func=lambda selected_id: str(
                    members_by_id[selected_id]["full_name"]
                ),
            )
            start_date = st.date_input("First day of leave", key="leave_start_date")
            end_date = st.date_input("Last day of leave", key="leave_end_date")
            reason = st.text_input("Reason", max_chars=250)
            submitted = st.form_submit_button("Submit leave request")
        if submitted:
            try:
                add_leave_request(member_id, start_date, end_date, reason)
            except ValueError as error:
                st.error(str(error))
            else:
                st.success("Leave request submitted for approval.")
    else:
        st.info("Add a member before creating a leave request.")

    leave_requests = list_leave_requests()
    if leave_requests:
        display_requests = [
            {key: value for key, value in request.items() if key != "id"}
            for request in leave_requests
        ]
        st.dataframe(
            display_requests,
            hide_index=True,
            alt="Member leave requests and approval statuses",
        )

        pending_requests = [
            request for request in leave_requests if request["status"] == "Pending"
        ]
        if pending_requests:
            request_by_id = {
                request["id"]: request for request in pending_requests
            }
            selected_request = st.selectbox(
                "Pending request",
                options=list(request_by_id),
                format_func=lambda request_id: (
                    f"{request_by_id[request_id]['full_name']}: "
                    f"{request_by_id[request_id]['start_date']} to "
                    f"{request_by_id[request_id]['end_date']}"
                ),
            )
            approve_column, reject_column = st.columns(2)
            if approve_column.button("Approve", key="approve_leave"):
                set_leave_status(selected_request, "Approved")
                st.rerun()
            if reject_column.button("Reject", key="reject_leave"):
                set_leave_status(selected_request, "Rejected")
                st.rerun()
    elif not members:
        st.caption("Leave requests will appear here.")
