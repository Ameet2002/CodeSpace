"""Utilities for face encoding/recognition.

This module attempts to import ``face_recognition`` and ``numpy`` and provides
wrapper functions that fall back to stubs if the libraries are unavailable.  In
production you should install ``face-recognition`` (which itself depends on
dlib) and optionally ``opencv-python`` for image handling.
"""

import io
import logging

try:
    import face_recognition
    import numpy as np
except BaseException as e:  # catch ImportError, SystemExit, etc.
    face_recognition = None
    np = None
    logging.warning(f'face_recognition import failed ({e}); face scan will be disabled')


def encode_face(image_bytes: bytes):
    """Return a face encoding vector for the given image data (bytes).

    If ``face_recognition`` is not installed or no face is detected, returns
    ``None``.
    """
    if face_recognition is None:
        return None
    image = face_recognition.load_image_file(io.BytesIO(image_bytes))
    encodings = face_recognition.face_encodings(image)
    return encodings[0] if encodings else None


def compare_encodings(known_encoding, unknown_encoding, tolerance=0.6):
    """Compare two face encodings and return ``True`` if they match.

    Uses ``face_recognition.compare_faces`` when available; otherwise always
    returns ``False``.
    """
    if face_recognition is None or known_encoding is None or unknown_encoding is None:
        return False
    results = face_recognition.compare_faces([known_encoding], unknown_encoding, tolerance)
    return bool(results and results[0])
