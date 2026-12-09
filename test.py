from pathlib import Path

import cv2
import numpy as np
import streamlit

from face_attendance.recognition import _new_recognizer


project_root = Path(__file__).resolve().parent
cascade_path = project_root / "haarcascade" / "haarcascade_frontalface_default.xml"
face_detector = cv2.CascadeClassifier(str(cascade_path))

if face_detector.empty():
    raise RuntimeError(f"Unable to load face detector: {cascade_path}")
_new_recognizer()

print("Streamlit version:", streamlit.__version__)
print("OpenCV version:", cv2.__version__)
print("NumPy version:", np.__version__)
print("Environment ready.")
