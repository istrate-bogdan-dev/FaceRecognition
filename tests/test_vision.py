from pathlib import Path

import numpy as np

from face_recognition_app.schemas import KnownFace, KnownFacesStore
from face_recognition_app.vision import (
    is_supported_image,
    load_known_faces,
    recognize_face_encodings,
)


def test_supported_image_extensions_are_case_insensitive():
    assert is_supported_image("person.jpg")
    assert is_supported_image("person.JPEG")
    assert is_supported_image("person.PNG")
    assert not is_supported_image("notes.txt")


def test_load_known_faces_warns_when_directory_is_missing(tmp_path):
    store = load_known_faces(tmp_path / "missing")

    assert store.faces == []
    assert [warning.message for warning in store.warnings] == [
        "Known faces directory does not exist.",
        "No valid known faces were loaded.",
    ]


def test_load_known_faces_warns_when_image_has_no_face(tmp_path, monkeypatch):
    image_path = tmp_path / "empty.jpg"
    image_path.write_bytes(b"placeholder")

    monkeypatch.setattr(
        "face_recognition_app.vision.face_recognition.load_image_file",
        lambda path: np.zeros((2, 2, 3)),
    )
    monkeypatch.setattr(
        "face_recognition_app.vision.face_recognition.face_encodings",
        lambda image: [],
    )

    store = load_known_faces(tmp_path)

    assert store.faces == []
    assert [warning.message for warning in store.warnings] == [
        "No face was detected in this image.",
        "No valid known faces were loaded.",
    ]


def test_load_known_faces_warns_when_image_cannot_be_processed(tmp_path, monkeypatch):
    image_path = tmp_path / "broken.jpg"
    image_path.write_bytes(b"not an image")

    def raise_decode_error(path):
        raise RuntimeError("decode failed")

    monkeypatch.setattr(
        "face_recognition_app.vision.face_recognition.load_image_file",
        raise_decode_error,
    )

    store = load_known_faces(tmp_path)

    assert store.faces == []
    assert [warning.message for warning in store.warnings] == [
        "Could not process this image: decode failed",
        "No valid known faces were loaded.",
    ]


def test_load_known_faces_warns_and_uses_first_encoding_when_image_has_multiple_faces(
    tmp_path,
    monkeypatch,
):
    image_path = tmp_path / "Alice.PNG"
    image_path.write_bytes(b"placeholder")
    first_encoding = np.zeros(128)
    second_encoding = np.ones(128)

    monkeypatch.setattr(
        "face_recognition_app.vision.face_recognition.load_image_file",
        lambda path: np.zeros((2, 2, 3)),
    )
    monkeypatch.setattr(
        "face_recognition_app.vision.face_recognition.face_encodings",
        lambda image: [first_encoding, second_encoding],
    )

    store = load_known_faces(tmp_path)

    assert store.names == ["Alice"]
    assert np.array_equal(store.encodings[0], first_encoding)
    assert [warning.message for warning in store.warnings] == [
        "Multiple faces were detected; the first face was used.",
    ]


def test_recognition_without_known_faces_returns_unknown():
    live_encoding = np.zeros(128)
    result = recognize_face_encodings(
        face_encodings=[live_encoding],
        face_locations=[(10, 20, 30, 5)],
        known_faces=KnownFacesStore(),
        tolerance=0.6,
    )

    assert result.has_known_faces is False
    assert len(result.faces) == 1
    assert result.faces[0].name == "Unknown"
    assert result.faces[0].distance is None


def test_recognition_returns_best_known_match():
    known_encoding = np.zeros(128)
    live_encoding = np.zeros(128)
    store = KnownFacesStore(
        faces=[
            KnownFace(
                name="Alice",
                encoding=known_encoding,
                source_path=Path("known_faces/alice.jpg"),
            )
        ]
    )

    result = recognize_face_encodings(
        face_encodings=[live_encoding],
        face_locations=[(10, 20, 30, 5)],
        known_faces=store,
        tolerance=0.6,
    )

    assert result.has_known_faces is True
    assert result.faces[0].name == "Alice"
    assert result.faces[0].distance == 0.0
