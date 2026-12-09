import streamlit as st

from face_attendance.database import initialize_database


st.set_page_config(page_title="Face attendance", page_icon=":material/face:", layout="wide")
initialize_database()

st.sidebar.caption("Local-only attendance system")
st.sidebar.warning(
    "Member records and face samples are sensitive. Keep this app on this computer "
    "and never commit its local data."
)

page = st.navigation(
    [
        st.Page(
            "app_pages/home.py",
            title="Overview",
            icon=":material/dashboard:",
            help="See today's attendance, active leaves, and registered members.",
        ),
        st.Page(
            "app_pages/members.py",
            title="Members",
            icon=":material/group:",
            help="Enroll, verify, and remove members and their stored face samples.",
        ),
        st.Page(
            "app_pages/attendance.py",
            title="Mark attendance",
            icon=":material/how_to_reg:",
            help="Verify a face from the camera and explicitly confirm today's attendance.",
        ),
        st.Page(
            "app_pages/records.py",
            title="Records and leaves",
            icon=":material/event_note:",
            help="Review attendance timestamps and manage leave requests.",
        ),
    ],
    position="sidebar",
)

page.run()
