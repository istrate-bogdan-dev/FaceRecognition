from pathlib import Path

import dlib
import face_recognition_models
import numpy as np
from PIL import Image


FaceLocation = tuple[int, int, int, int]

# dlib ships the detection/embedding algorithms; face_recognition_models
# provides the pretrained model files used by the original face_recognition API.
_pose_predictor_5_point = dlib.shape_predictor(
    face_recognition_models.pose_predictor_five_point_model_location()
)
_pose_predictor_68_point = dlib.shape_predictor(
    face_recognition_models.pose_predictor_model_location()
)
_face_encoder = dlib.face_recognition_model_v1(
    face_recognition_models.face_recognition_model_location()
)
_hog_face_detector = dlib.get_frontal_face_detector()
_cnn_face_detector = dlib.cnn_face_detection_model_v1(
    face_recognition_models.cnn_face_detector_model_location()
)


def load_image_file(file: str | Path, mode: str = "RGB") -> np.ndarray:
    """Load an image into the RGB NumPy format expected by dlib."""
    image = Image.open(file)
    if mode:
        image = image.convert(mode)
    return np.array(image)


def face_locations(
    image: np.ndarray,
    number_of_times_to_upsample: int = 1,
    model: str = "hog",
) -> list[FaceLocation]:
    """Return face boxes as (top, right, bottom, left) tuples.

    This mirrors the public shape of the original face_recognition package so
    the rest of the app can stay focused on the recognition workflow.
    """
    return [
        _trim_css_to_bounds(_rect_to_css(face.rect if model == "cnn" else face), image.shape)
        for face in _raw_face_locations(image, number_of_times_to_upsample, model)
    ]


def face_encodings(
    face_image: np.ndarray,
    known_face_locations: list[FaceLocation] | None = None,
    num_jitters: int = 1,
    model: str = "small",
) -> list[np.ndarray]:
    """Convert each detected face into a 128-dimensional embedding vector."""
    raw_landmarks = _raw_face_landmarks(face_image, known_face_locations, model)
    return [
        np.array(_face_encoder.compute_face_descriptor(face_image, landmark, num_jitters))
        for landmark in raw_landmarks
    ]


def face_distance(
    face_encodings: list[np.ndarray],
    face_to_compare: np.ndarray,
) -> np.ndarray:
    """Compute Euclidean distances between known and live face embeddings."""
    if len(face_encodings) == 0:
        return np.empty((0))
    return np.linalg.norm(face_encodings - face_to_compare, axis=1)


def compare_faces(
    known_face_encodings: list[np.ndarray],
    face_encoding_to_check: np.ndarray,
    tolerance: float = 0.6,
) -> list[bool]:
    """Return whether each known encoding is within the selected tolerance."""
    return list(face_distance(known_face_encodings, face_encoding_to_check) <= tolerance)


def _raw_face_locations(
    image: np.ndarray,
    number_of_times_to_upsample: int = 1,
    model: str = "hog",
):
    """Run either the fast CPU detector or the heavier CNN detector."""
    if model == "cnn":
        return _cnn_face_detector(image, number_of_times_to_upsample)
    return _hog_face_detector(image, number_of_times_to_upsample)


def _raw_face_landmarks(
    face_image: np.ndarray,
    face_locations: list[FaceLocation] | None = None,
    model: str = "small",
):
    """Predict facial landmarks needed by dlib's face encoder."""
    if face_locations is None:
        face_locations = globals()["face_locations"](face_image)

    pose_predictor = _pose_predictor_68_point if model == "large" else _pose_predictor_5_point
    return [pose_predictor(face_image, _css_to_rect(face_location)) for face_location in face_locations]


def _rect_to_css(rect) -> FaceLocation:
    return rect.top(), rect.right(), rect.bottom(), rect.left()


def _css_to_rect(css: FaceLocation):
    top, right, bottom, left = css
    return dlib.rectangle(left, top, right, bottom)


def _trim_css_to_bounds(css: FaceLocation, image_shape: tuple[int, ...]) -> FaceLocation:
    top, right, bottom, left = css
    return (
        max(top, 0),
        min(right, image_shape[1]),
        min(bottom, image_shape[0]),
        max(left, 0),
    )
