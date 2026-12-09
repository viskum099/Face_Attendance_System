import unittest

import cv2
import numpy as np

from face_attendance.recognition import MAX_IMAGE_BYTES, extract_face


class FaceInputValidationTests(unittest.TestCase):
    def test_empty_image_is_rejected(self) -> None:
        with self.assertRaisesRegex(ValueError, "empty"):
            extract_face(b"")

    def test_oversized_upload_is_rejected_before_decode(self) -> None:
        with self.assertRaisesRegex(ValueError, "10 MB"):
            extract_face(b"x" * (MAX_IMAGE_BYTES + 1))

    def test_non_image_upload_is_rejected(self) -> None:
        with self.assertRaisesRegex(ValueError, "supported image"):
            extract_face(b"not an image")

    def test_image_without_a_face_is_rejected(self) -> None:
        success, encoded = cv2.imencode(".png", np.zeros((320, 320), dtype=np.uint8))
        self.assertTrue(success)
        with self.assertRaisesRegex(ValueError, "exactly one"):
            extract_face(encoded.tobytes())


if __name__ == "__main__":
    unittest.main()
