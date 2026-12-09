from datetime import datetime

import streamlit as st

from face_attendance.database import mark_attendance
from face_attendance.recognition import verify_member


st.title("Mark attendance", icon=":material/how_to_reg:")
st.caption(
    "Capture a face, confirm the possible match in person, then explicitly mark "
    "attendance. Each member can be marked once per day."
)

photo = st.camera_input("Capture a face to check in", key="attendance_camera")
if photo is not None:
    try:
        member, distance = verify_member(photo.getvalue())
    except (ValueError, RuntimeError) as error:
        st.error(str(error))
    else:
        if member is None:
            st.error(f"No confident match. Attendance was not recorded. Distance: {distance:.1f}")
        else:
            st.info(
                f"Possible match: **{member['full_name']}** "
                f"(face distance {distance:.1f}). Verify the person is present."
            )
            if st.button("Confirm and mark present", type="primary", key="confirm_attendance"):
                if mark_attendance(member["id"], datetime.now()):
                    st.success(
                        f"Attendance marked at {datetime.now().strftime('%H:%M:%S')}."
                    )
                else:
                    st.warning("Attendance has already been marked for this member today.")

st.warning(
    "This prototype has no liveness detection and may misidentify people. "
    "Do not use a face match alone to make consequential decisions."
)
