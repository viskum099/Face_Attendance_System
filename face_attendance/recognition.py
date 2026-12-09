import os
import shutil
from io import BytesIO
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, UnidentifiedImageError

from face_attendance.database import (
    DATA_DIR,
    Member,
    create_member,
    delete_member as delete_member_record,
    get_member,
    initialize_database,
    list_members,
)


PROJECT_ROOT = Path(__file__).resolve().parent.parent
FACE_SAMPLES_DIR = DATA_DIR / "faces"
MODEL_PATH = DATA_DIR / "face_model.yml"
CASCADE_PATH = PROJECT_ROOT / "haarcascade" / "haarcascade_frontalface_default.xml"
MAX_IMAGE_BYTES = 10 * 1024 * 1024
MAX_IMAGE_PIXELS = 20_000_000
FACE_SIZE = (200, 200)
MAX_LBPH_DISTANCE = 70.0


def _face_detector() -> cv2.CascadeClassifier:
    detector = cv2.CascadeClassifier(str(CASCADE_PATH))
    if detector.empty():
        raise RuntimeError(f"Unable to load face detector: {CASCADE_PATH}")
    return detector


def extract_face(image_bytes: bytes) -> np.ndarray:
    if not image_bytes:
        raise ValueError("The selected image is empty.")
    if len(image_bytes) > MAX_IMAGE_BYTES:
        raise ValueError("Each image must be 10 MB or smaller.")

    try:
        with Image.open(BytesIO(image_bytes)) as image:
            width, height = image.size
            if width * height > MAX_IMAGE_PIXELS:
                raise ValueError("The image dimensions are too large.")
            image.verify()
    except (OSError, UnidentifiedImageError, Image.DecompressionBombError) as error:
        raise ValueError("The file is not a supported image.") from error

    encoded = np.frombuffer(image_bytes, dtype=np.uint8)
    image = cv2.imdecode(encoded, cv2.IMREAD_GRAYSCALE)
    if image is None:
        raise ValueError("The file is not a supported image.")

    faces = _face_detector().detectMultiScale(
        image,
        scaleFactor=1.1,
        minNeighbors=5,
        minSize=(80, 80),
    )
    if len(faces) != 1:
        raise ValueError("Each sample must contain exactly one clearly visible face.")

    x, y, face_width, face_height = faces[0]
    face = image[y : y + face_height, x : x + face_width]
    return cv2.resize(face, FACE_SIZE, interpolation=cv2.INTER_CUBIC)


def _new_recognizer() -> cv2.face.LBPHFaceRecognizer:
    face_module = getattr(cv2, "face", None)
    if face_module is None:
        raise RuntimeError(
            "OpenCV's face recognizer is missing. Install opencv-contrib-python "
            "and remove the conflicting opencv-python package."
        )
    create_recognizer = getattr(face_module, "LBPHFaceRecognizer_create", None)
    if not callable(create_recognizer):
        raise RuntimeError(
            "OpenCV's LBPH face recognizer is missing. Install opencv-contrib-python."
        )
    return create_recognizer()


def rebuild_model() -> int:
    images: list[np.ndarray] = []
    labels: list[int] = []
    for member in list_members():
        member_id = member["id"]
        member_dir = FACE_SAMPLES_DIR / f"member_{member_id}"
        for image_path in sorted(member_dir.glob("*.png")):
            image = cv2.imread(str(image_path), cv2.IMREAD_GRAYSCALE)
            if image is None:
                raise RuntimeError(f"Unable to read stored face sample: {image_path}")
            images.append(cv2.resize(image, FACE_SIZE, interpolation=cv2.INTER_CUBIC))
            labels.append(member_id)

    if not images:
        if MODEL_PATH.exists():
            MODEL_PATH.unlink()
        return 0

    DATA_DIR.mkdir(parents=True, exist_ok=True)
    recognizer = _new_recognizer()
    recognizer.train(images, np.asarray(labels, dtype=np.int32))
    temporary_model = MODEL_PATH.with_name(f".{MODEL_PATH.stem}.tmp.yml")
    try:
        recognizer.write(str(temporary_model))
        os.replace(temporary_model, MODEL_PATH)
    finally:
        if temporary_model.exists():
            temporary_model.unlink()
    return len(images)


def enroll_member(full_name: str, image_samples: list[bytes]) -> int:
    if not 3 <= len(image_samples) <= 10:
        raise ValueError("Provide 3 to 10 face samples for each member.")

    processed_samples = [extract_face(image) for image in image_samples]
    initialize_database()
    member_id = create_member(full_name)
    member_dir = FACE_SAMPLES_DIR / f"member_{member_id}"

    try:
        member_dir.mkdir(parents=True, exist_ok=False)
        for sample_number, face in enumerate(processed_samples, start=1):
            image_path = member_dir / f"{sample_number:02d}.png"
            if not cv2.imwrite(str(image_path), face):
                raise RuntimeError(f"Unable to save face sample: {image_path.name}")
        rebuild_model()
    except Exception:
        delete_member_record(member_id)
        if member_dir.exists():
            shutil.rmtree(member_dir)
        raise
    return member_id


def verify_member(image_bytes: bytes) -> tuple[Member | None, float]:
    face = extract_face(image_bytes)
    if not MODEL_PATH.is_file():
        raise RuntimeError("No face model is available. Enroll a member first.")

    recognizer = _new_recognizer()
    recognizer.read(str(MODEL_PATH))
    label, distance = recognizer.predict(face)
    score = float(distance)
    member = get_member(int(label)) if score <= MAX_LBPH_DISTANCE else None
    return member, score


def remove_member(member_id: int) -> bool:
    member_dir = FACE_SAMPLES_DIR / f"member_{member_id}"
    if get_member(member_id) is None:
        return False
    if member_dir.exists():
        shutil.rmtree(member_dir)
    if not delete_member_record(member_id):
        raise RuntimeError("The member record could not be removed.")
    rebuild_model()
    return True
