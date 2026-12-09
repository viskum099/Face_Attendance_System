from datetime import date

import streamlit as st

from face_attendance.database import get_dashboard_counts, list_attendance


today = date.today()
st.title("Face attendance overview", icon=":material/dashboard:")
st.caption(f"Attendance summary for {today.strftime('%A, %d %B %Y')}")

counts = get_dashboard_counts(today)
members_column, present_column, leave_column = st.columns(3)
members_column.metric("Registered members", counts["members"])
present_column.metric("Present today", counts["present_today"])
leave_column.metric("On approved leave", counts["on_leave_today"])

st.subheader("Today's check-ins")
today_records = list_attendance(today, today)
if today_records:
    st.dataframe(today_records, hide_index=True, alt="Today's attendance check-ins")
else:
    st.info("No attendance has been marked today.")

st.info(
    "Face matching is a convenience, not proof of identity. Confirm the person's "
    "identity before marking attendance; this app does not perform liveness checks."
)
