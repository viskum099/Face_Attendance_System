import sqlite3

import streamlit as st

from face_attendance.database import list_members
from face_attendance.recognition import enroll_member, remove_member, verify_member


st.title("Members", icon=":material/group:")
st.caption("Face samples are stored locally and are used only by this application.")

action = st.segmented_control(
    "Member action",
    ["Add member", "Verify member", "Remove member"],
    default="Add member",
    key="member_action",
)

if action == "Add member":
    st.subheader("Add a member")
    st.warning(
        "Only enroll people who have agreed to this use of their face data. "
        "Capture 3–10 clear, varied images; each image must show one face."
    )
    with st.form("add_member_form"):
        full_name = st.text_input("Full name", max_chars=100)
        uploaded_samples = st.file_uploader(
            "Upload face samples",
            type=["jpg", "jpeg", "png"],
            accept_multiple_files=True,
            key="enrollment_samples",
            help="The app keeps only cropped face samples in its local data folder.",
        )
        consent_confirmed = st.checkbox(
            "I confirm this member has consented to face-data processing."
        )
        submitted = st.form_submit_button("Add member", type="primary")

    camera_sample = st.camera_input(
        "Or capture an enrollment sample",
        key="enrollment_camera",
        help="Combine this with uploaded images to provide at least 3 samples.",
    )

    if submitted:
        if not consent_confirmed:
            st.error("Confirm the member's consent before enrolling.")
        else:
            image_samples = [
                uploaded.getvalue() for uploaded in (uploaded_samples or [])
            ]
            if camera_sample is not None:
                image_samples.append(camera_sample.getvalue())
            try:
                member_id = enroll_member(full_name, image_samples)
            except sqlite3.IntegrityError:
                st.error("A member with that name already exists.")
            except (ValueError, RuntimeError) as error:
                st.error(str(error))
            else:
                st.success(f"Member added (ID {member_id}); face model updated.")

elif action == "Verify member":
    st.subheader("Verify a member")
    st.caption(
        "Capture a face to check whether it matches an enrolled member. "
        "The verification image is not saved."
    )
    verification_photo = st.camera_input("Capture a face to verify", key="verify_camera")
    if verification_photo is not None:
        try:
            matched_member, distance = verify_member(verification_photo.getvalue())
        except (ValueError, RuntimeError) as error:
            st.error(str(error))
        else:
            if matched_member is None:
                st.warning(f"No confident match. Face distance: {distance:.1f}")
            else:
                st.success(
                    f"Possible match: {matched_member['full_name']} "
                    f"(face distance {distance:.1f}). Confirm identity in person."
                )

elif action == "Remove member":
    st.subheader("Remove a member")
    members = list_members()
    if not members:
        st.info("There are no members to remove.")
    else:
        members_by_id = {member["id"]: member for member in members}
        selected_id = st.selectbox(
            "Member",
            options=list(members_by_id),
            format_func=lambda member_id: str(members_by_id[member_id]["full_name"]),
            key="remove_member_id",
        )
        st.warning(
            "Removing a member permanently deletes their face samples, attendance "
            "history, and leave requests."
        )
        confirm_removal = st.checkbox(
            "I understand this permanently deletes the selected member's data."
        )
        if st.button("Remove member and data", type="primary"):
            if not confirm_removal:
                st.error("Confirm the permanent deletion before continuing.")
            else:
                try:
                    removed = remove_member(selected_id)
                except (OSError, RuntimeError) as error:
                    st.error(f"Could not remove all member data: {error}")
                else:
                    if removed:
                        st.success("Member and associated data removed.")
                        st.rerun()
                    else:
                        st.error("The selected member no longer exists.")

st.subheader("Registered members")
members = list_members()
if members:
    st.dataframe(
        [
            {"Name": member["full_name"], "Added": member["created_at"]}
            for member in members
        ],
        hide_index=True,
        alt="Registered members",
    )
else:
    st.info("No members have been enrolled yet.")
