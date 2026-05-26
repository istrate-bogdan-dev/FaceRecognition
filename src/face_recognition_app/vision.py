from pathlib import Path

import numpy as np

try:
    import cv2
except ModuleNotFoundError:
    cv2 = None

from face_recognition_app import face_api as face_recognition
from face_recognition_app.config import AppSettings
from face_recognition_app.schemas import (
    FaceResult,
    KnownFace,
    KnownFacesStore,
    LoadWarning,
    RecognitionResult,
)


SUPPORTED_IMAGE_EXTENSIONS = {".png", ".jpg", ".jpeg"}


def is_supported_image(file_name: str) -> bool:
    """Return whether a file can be considered as a known-face image."""
    return Path(file_name).suffix.lower() in SUPPORTED_IMAGE_EXTENSIONS


def load_known_faces(known_faces_dir: Path) -> KnownFacesStore:
    """Load local reference images and convert them into face embeddings.

    Invalid files become warnings instead of crashing the app, which keeps the
    browser UI usable even when one known-face image is poor or corrupt.
    """
    faces: list[KnownFace] = []
    warnings: list[LoadWarning] = []

    if not known_faces_dir.exists():
        warnings.append(
            LoadWarning(
                file_name=str(known_faces_dir),
                message="Known faces directory does not exist.",
            )
        )
        warnings.append(
            LoadWarning(
                file_name=str(known_faces_dir),
                message="No valid known faces were loaded.",
            )
        )
        return KnownFacesStore(faces=faces, warnings=warnings)

    for path in sorted(known_faces_dir.iterdir()):
        if not path.is_file() or not is_supported_image(path.name):
            continue

        try:
            image = face_recognition.load_image_file(path)
            encodings = face_recognition.face_encodings(image)
        except Exception as error:
            warnings.append(
                LoadWarning(
                    file_name=path.name,
                    message=f"Could not process this image: {error}",
                )
            )
            continue

        if len(encodings) == 0:
            warnings.append(
                LoadWarning(
                    file_name=path.name,
                    message="No face was detected in this image.",
                )
            )
            continue

        if len(encodings) > 1:
            warnings.append(
                LoadWarning(
                    file_name=path.name,
                    message="Multiple faces were detected; the first face was used.",
                )
            )

        faces.append(
            KnownFace(
                name=path.stem,
                encoding=encodings[0],
                source_path=path,
            )
        )

    if not faces:
        warnings.append(
            LoadWarning(
                file_name=str(known_faces_dir),
                message="No valid known faces were loaded.",
            )
        )

    return KnownFacesStore(faces=faces, warnings=warnings)


def recognize_face_encodings(
    face_encodings: list[np.ndarray],
    face_locations: list[tuple[int, int, int, int]],
    known_faces: KnownFacesStore,
    tolerance: float,
) -> RecognitionResult:
    """Match live face embeddings against the loaded known-face store."""
    faces: list[FaceResult] = []
    known_encodings = known_faces.encodings

    for face_encoding, face_location in zip(face_encodings, face_locations):
        top, right, bottom, left = face_location

        if not known_encodings:
            # No reference data exists yet; detection still works, but identity
            # recognition must stay safely in the Unknown state.
            faces.append(
                FaceResult(
                    name="Unknown",
                    distance=None,
                    top=top,
                    right=right,
                    bottom=bottom,
                    left=left,
                )
            )
            continue

        distances = face_recognition.face_distance(known_encodings, face_encoding)
        best_match_index = int(np.argmin(distances))
        best_distance = float(distances[best_match_index])
        name = "Unknown"

        if best_distance <= tolerance:
            name = known_faces.faces[best_match_index].name

        faces.append(
            FaceResult(
                name=name,
                distance=best_distance,
                top=top,
                right=right,
                bottom=bottom,
                left=left,
            )
        )

    return RecognitionResult(
        faces=faces,
        has_known_faces=bool(known_encodings),
    )


def recognize_frame(
    frame: np.ndarray,
    known_faces: KnownFacesStore,
    settings: AppSettings,
) -> RecognitionResult:
    """Detect and recognize faces in one OpenCV BGR webcam frame."""
    if cv2 is None:
        raise ModuleNotFoundError("The 'opencv-python' package is required for frame recognition.")

    # OpenCV returns BGR frames, while dlib expects RGB image arrays.
    rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
    face_locations = face_recognition.face_locations(
        rgb_frame,
        model=settings.detection_model,
    )
    face_encodings = face_recognition.face_encodings(rgb_frame, face_locations)

    return recognize_face_encodings(
        face_encodings=face_encodings,
        face_locations=face_locations,
        known_faces=known_faces,
        tolerance=settings.tolerance,
    )


def draw_recognition_result(
    frame: np.ndarray,
    result: RecognitionResult,
    settings: AppSettings,
) -> np.ndarray:
    """Draw face boxes and labels onto a copy of the processed frame."""
    if cv2 is None:
        raise ModuleNotFoundError("The 'opencv-python' package is required for drawing results.")

    output = frame.copy()

    for face in result.faces:
        color = (0, 255, 0) if face.name != "Unknown" else (0, 0, 255)
        cv2.rectangle(
            output,
            (face.left, face.top),
            (face.right, face.bottom),
            color,
            settings.frame_thickness,
        )
        cv2.putText(
            output,
            face.name,
            (face.left, max(face.top - 10, 20)),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.75,
            color,
            settings.font_thickness,
        )

    return output
