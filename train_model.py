from face_attendance.recognition import rebuild_model


if __name__ == "__main__":
    image_count = rebuild_model()
    if image_count == 0:
        raise SystemExit("No enrolled face samples found. Add members in the app first.")
    print(f"Face model rebuilt from {image_count} local samples.")
